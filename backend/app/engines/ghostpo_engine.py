"""Ghost PO Engine — T-201.

Rule-weighted purchase order risk scoring combining 6 components:
1. late_delivery_rate (0.30)
2. dispute_count (0.15)
3. price_volatility (0.15)
4. order_size_deviation (0.10)
5. contract_risk_boost (0.20 from risk_signals source_type='clause')
6. invoice_mismatch_boost (0.10 from risk_signals source_type='invoice')

Writes scores to ghost_po_scores and logs audit trail.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.purchase_order import PurchaseOrder, Invoice
from app.models.vendor import Vendor, VendorHistory
from app.models.risk_signal import RiskSignal, RiskSourceType, SeverityLevel
from app.models.ghost_po import GhostPOScore
from app.engines.invoice_reconciler import reconcile_invoices
from app.utils.audit_logger import log_action


def calculate_component_scores(
    late_delivery_rate: float,
    dispute_count: int,
    price_volatility_index: float,
    po_value: float,
    avg_order_value: float,
    clause_signals: List[Dict[str, Any]],
    invoice_signals: List[Dict[str, Any]],
) -> Tuple[float, List[Dict[str, Any]]]:
    """Pure calculation of Ghost PO risk score and driving signals."""
    driving_signals: List[Dict[str, Any]] = []

    # 1. Late Delivery Rate (weight: 0.30)
    late_score = min(max(late_delivery_rate * 100.0, 0.0), 100.0)
    contrib_late = late_score * 0.30
    if late_score > 10.0:
        driving_signals.append({
            "type": "late_delivery",
            "signal_type": "late_delivery",
            "description": f"Vendor historical late delivery rate is {late_delivery_rate * 100:.1f}%",
            "weight": 0.30,
            "value": round(late_score, 1),
            "score_contribution": round(contrib_late, 2),
        })

    # 2. Dispute Count (weight: 0.15)
    dispute_score = min(max(dispute_count * 25.0, 0.0), 100.0)
    contrib_dispute = dispute_score * 0.15
    if dispute_count > 0:
        driving_signals.append({
            "type": "dispute_history",
            "signal_type": "dispute_history",
            "description": f"Vendor has {dispute_count} recorded commercial disputes",
            "weight": 0.15,
            "value": dispute_count,
            "score_contribution": round(contrib_dispute, 2),
        })

    # 3. Price Volatility (weight: 0.15)
    volatility_score = min(max(price_volatility_index * 100.0, 0.0), 100.0)
    contrib_volatility = volatility_score * 0.15
    if volatility_score > 15.0:
        driving_signals.append({
            "type": "price_volatility",
            "signal_type": "price_volatility",
            "description": f"Material price volatility index is {price_volatility_index:.2f}",
            "weight": 0.15,
            "value": round(price_volatility_index, 2),
            "score_contribution": round(contrib_volatility, 2),
        })

    # 4. Order Size Deviation (weight: 0.10)
    if avg_order_value > 0:
        dev_ratio = abs(po_value - avg_order_value) / avg_order_value
        dev_score = min(max(dev_ratio * 100.0, 0.0), 100.0)
    else:
        dev_score = 0.0
    contrib_dev = dev_score * 0.10
    if dev_score > 25.0:
        driving_signals.append({
            "type": "order_size_deviation",
            "signal_type": "order_size_deviation",
            "description": f"PO value (₹{po_value:,.0f}) deviates by {dev_score:.1f}% from vendor average order size (₹{avg_order_value:,.0f})",
            "weight": 0.10,
            "value": round(dev_score, 1),
            "score_contribution": round(contrib_dev, 2),
        })

    # 5. Contract Risk Boost (weight: 0.20)
    contract_score = 0.0
    top_clause_signal = None
    if clause_signals:
        has_critical = any(s.get("severity") in ("critical", "high") for s in clause_signals)
        has_medium = any(s.get("severity") == "medium" for s in clause_signals)
        if has_critical:
            contract_score = 100.0
        elif has_medium:
            contract_score = 50.0
        else:
            contract_score = 20.0

        top_clause_signal = clause_signals[0]
        contrib_contract = contract_score * 0.20
        driving_signals.append({
            "type": "contract_risk",
            "signal_type": "contract_risk",
            "description": top_clause_signal.get("description", "Contract contains elevated risk clauses"),
            "clause_id": top_clause_signal.get("clause_id"),
            "category": top_clause_signal.get("signal_type", "").replace("_risk", ""),
            "weight": 0.20,
            "value": round(contract_score, 1),
            "score_contribution": round(contrib_contract, 2),
        })
    else:
        contrib_contract = 0.0

    # 6. Invoice Mismatch Boost (weight: 0.10)
    invoice_score = 0.0
    if invoice_signals:
        has_high_inv = any(s.get("severity") in ("critical", "high") for s in invoice_signals)
        has_med_inv = any(s.get("severity") == "medium" for s in invoice_signals)
        if has_high_inv:
            invoice_score = 100.0
        elif has_med_inv:
            invoice_score = 60.0
        else:
            invoice_score = 30.0

        top_inv_sig = invoice_signals[0]
        contrib_invoice = invoice_score * 0.10
        driving_signals.append({
            "type": "invoice_mismatch",
            "signal_type": "invoice_mismatch",
            "description": top_inv_sig.get("description", "Invoice reconciliation mismatch detected"),
            "invoice_id": top_inv_sig.get("invoice_id"),
            "delta": top_inv_sig.get("delta"),
            "weight": 0.10,
            "value": round(invoice_score, 1),
            "score_contribution": round(contrib_invoice, 2),
        })
    else:
        contrib_invoice = 0.0

    total_score = contrib_late + contrib_dispute + contrib_volatility + contrib_dev + contrib_contract + contrib_invoice
    final_score = min(max(round(total_score, 1), 0.0), 100.0)

    # Sort driving signals by score contribution descending
    driving_signals.sort(key=lambda s: s.get("score_contribution", 0.0), reverse=True)

    return final_score, driving_signals


async def compute_ghost_po_scores(
    db: AsyncSession,
    project_id: Optional[uuid.UUID] = None,
    reconcile_first: bool = True,
) -> List[Dict[str, Any]]:
    """Compute and store Ghost PO scores for all purchase orders in a project (or all POs)."""
    # 1. Ensure invoices are reconciled first so signals are fresh
    if reconcile_first:
        await reconcile_invoices(db)

    # 2. Fetch purchase orders
    po_query = select(PurchaseOrder)
    if project_id:
        po_query = po_query.where(PurchaseOrder.project_id == project_id)

    po_res = await db.execute(po_query)
    purchase_orders = po_res.scalars().all()

    watchlist_results = []

    for po in purchase_orders:
        # Load vendor and history
        vendor_res = await db.execute(select(Vendor).where(Vendor.id == po.vendor_id))
        vendor = vendor_res.scalar_one_or_none()
        vendor_name = vendor.name if vendor else "Unknown Vendor"

        vh_res = await db.execute(
            select(VendorHistory).where(VendorHistory.vendor_id == po.vendor_id)
        )
        vh = vh_res.scalar_one_or_none()

        late_rate = float(vh.late_delivery_rate) if vh else 0.0
        disputes = int(vh.dispute_count) if vh else 0
        volatility = float(vh.price_volatility_index) if vh else 0.0
        avg_order_val = float(vh.avg_order_value) if vh else float(po.value)
        po_val = float(po.value)

        # Fetch contract risk signals for this vendor
        clause_sig_res = await db.execute(
            select(RiskSignal).where(
                and_(
                    RiskSignal.vendor_id == po.vendor_id,
                    RiskSignal.source_type == RiskSourceType.clause,
                )
            ).order_by(desc(RiskSignal.created_at))
        )
        raw_clause_sigs = clause_sig_res.scalars().all()
        clause_signals = [
            {
                "id": str(s.id),
                "clause_id": str(s.clause_id) if s.clause_id else None,
                "signal_type": s.signal_type,
                "severity": s.severity.value if hasattr(s.severity, "value") else str(s.severity),
                "description": s.description,
            }
            for s in raw_clause_sigs
        ]

        # Fetch invoice risk signals for this PO
        inv_sig_res = await db.execute(
            select(RiskSignal).where(
                and_(
                    RiskSignal.po_id == po.id,
                    RiskSignal.source_type == RiskSourceType.invoice,
                )
            ).order_by(desc(RiskSignal.created_at))
        )
        raw_inv_sigs = inv_sig_res.scalars().all()
        invoice_signals = [
            {
                "id": str(s.id),
                "invoice_id": str(s.invoice_id) if s.invoice_id else None,
                "signal_type": s.signal_type,
                "severity": s.severity.value if hasattr(s.severity, "value") else str(s.severity),
                "description": s.description,
            }
            for s in raw_inv_sigs
        ]

        # Calculate final risk score
        risk_score, driving_signals = calculate_component_scores(
            late_delivery_rate=late_rate,
            dispute_count=disputes,
            price_volatility_index=volatility,
            po_value=po_val,
            avg_order_value=avg_order_val,
            clause_signals=clause_signals,
            invoice_signals=invoice_signals,
        )

        # Upsert GhostPOScore record
        score_res = await db.execute(select(GhostPOScore).where(GhostPOScore.po_id == po.id))
        existing_score = score_res.scalar_one_or_none()

        if existing_score:
            existing_score.risk_score = risk_score
            existing_score.driving_signals = driving_signals
            existing_score.computed_at = datetime.now(timezone.utc)
            db_score = existing_score
        else:
            db_score = GhostPOScore(
                po_id=po.id,
                risk_score=risk_score,
                driving_signals=driving_signals,
                computed_at=datetime.now(timezone.utc),
            )
            db.add(db_score)

        # Log audit entry
        citations = []
        for sig in driving_signals:
            if sig.get("clause_id"):
                citations.append({"type": "clause", "id": str(sig["clause_id"])})
            if sig.get("invoice_id"):
                citations.append({"type": "invoice", "id": str(sig["invoice_id"])})

        await log_action(
            db=db,
            entity_type="purchase_order",
            entity_id=po.id,
            action="ghostpo_computed",
            actor="ai",
            reasoning=f"Computed Ghost PO risk score {risk_score}/100 for PO from {vendor_name} with {len(driving_signals)} driving signals",
            citations=citations,
        )

        watchlist_results.append({
            "po_id": str(po.id),
            "vendor_name": vendor_name,
            "po_value": po_val,
            "risk_score": risk_score,
            "signals": driving_signals,
            "driving_signals": driving_signals,
            "status": po.status,
            # Same fields api/ghostpo.py's cached-read path returns -- a
            # vendor legitimately has multiple real POs, so category/date
            # is what makes each row distinguishable rather than looking
            # like duplicates of the same PO.
            "category": po.category,
            "order_date": po.order_date.isoformat() if po.order_date else None,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        })

    # Sort watchlist by risk score descending
    watchlist_results.sort(key=lambda item: item["risk_score"], reverse=True)
    await db.flush()

    return watchlist_results
