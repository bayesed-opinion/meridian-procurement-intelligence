"""Invoice Reconciliation Engine — T-120.

Performs automated 3-way check on unreconciled invoices:
1. Amount vs PO Value (overage/underage > 5%)
2. Submission date vs PO expected delivery date (late > 30 days)
3. Payment terms vs contract payment clause text (terms mismatch citing clause_id)
Writes resulting risk_signals and audit_logs.
"""

import uuid
import re
from datetime import datetime, timezone, date
from decimal import Decimal
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    PurchaseOrder,
    Invoice,
    Contract,
    Clause,
    RiskSignal,
    RiskSourceType,
    SeverityLevel,
    Vendor,
)
from app.utils.audit_logger import log_action


def check_amount_mismatch(
    invoice_amount: float,
    po_value: float,
    threshold: float = 0.05,
) -> Tuple[bool, Optional[str], float]:
    """Check if invoice amount deviates from PO value by more than threshold percentage."""
    if po_value <= 0:
        return False, None, 0.0

    delta = invoice_amount - po_value
    pct_diff = abs(delta) / po_value

    if pct_diff > threshold:
        mismatch_type = "amount_overage" if delta > 0 else "amount_underage"
        return True, mismatch_type, round(abs(delta), 2)

    return False, None, 0.0


def check_late_submission(
    submitted_at: datetime,
    expected_delivery_date: date,
    threshold_days: int = 30,
) -> Tuple[bool, Optional[str], int]:
    """Check if invoice submission is more than threshold_days after expected delivery date."""
    if not submitted_at or not expected_delivery_date:
        return False, None, 0

    sub_date = submitted_at.date() if isinstance(submitted_at, datetime) else submitted_at
    if sub_date > expected_delivery_date:
        days_late = (sub_date - expected_delivery_date).days
        if days_late > threshold_days:
            return True, "late_submission", days_late

    return False, None, 0


def check_terms_mismatch(
    invoice_terms: str,
    clause_text: Optional[str],
) -> Tuple[bool, Optional[str]]:
    """Check if invoice payment terms conflict with contract payment terms clause."""
    if not invoice_terms or not clause_text:
        return False, None

    inv_terms_lower = invoice_terms.lower()
    clause_lower = clause_text.lower()

    # Extract days from invoice terms e.g., "net-60" -> 60, "net 30" -> 30, "60 days" -> 60
    inv_days_match = re.search(r"(\d+)\s*(?:days?|day|net)", inv_terms_lower) or re.search(r"net[\s-]*(\d+)", inv_terms_lower)
    # Extract days from contract clause e.g., "within 15 calendar days" -> 15, "net 30" -> 30
    clause_days_match = re.search(r"(?:within|in|net)[\s-]*(\d+)\s*(?:calendar\s*)?days?", clause_lower)

    if inv_days_match and clause_days_match:
        inv_days = int(inv_days_match.group(1))
        clause_days = int(clause_days_match.group(1))
        if inv_days != clause_days:
            return True, f"Invoice terms '{invoice_terms}' conflict with contract requirement of {clause_days} days."

    # Direct substring divergence check if terms named specifically
    if "net-60" in inv_terms_lower and ("15 days" in clause_lower or "net-15" in clause_lower or "net-30" in clause_lower):
        return True, f"Invoice terms '{invoice_terms}' conflict with contract payment terms."

    return False, None


async def reconcile_invoices(
    db: AsyncSession,
    po_id: Optional[uuid.UUID] = None,
    vendor_id: Optional[uuid.UUID] = None,
) -> Dict[str, Any]:
    """Reconcile unreconciled invoices and generate risk_signals and audit_logs."""
    query = select(Invoice).where(Invoice.reconciled == False)
    if po_id:
        query = query.where(Invoice.po_id == po_id)
    if vendor_id:
        query = query.where(Invoice.vendor_id == vendor_id)

    result = await db.execute(query)
    invoices = result.scalars().all()

    processed_count = 0
    signals_created: List[RiskSignal] = []

    for invoice in invoices:
        # Load linked PurchaseOrder
        po_res = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == invoice.po_id))
        po = po_res.scalar_one_or_none()
        if not po:
            continue

        # Load vendor name for human-readable audit log
        vendor_res = await db.execute(select(Vendor).where(Vendor.id == invoice.vendor_id))
        vendor = vendor_res.scalar_one_or_none()
        vendor_label = vendor.name if vendor else str(invoice.vendor_id)[:8]

        # Load linked Vendor contract payment terms clause if available
        clause_query = (
            select(Clause)
            .join(Contract, Clause.contract_id == Contract.id)
            .where(
                and_(
                    Contract.vendor_id == invoice.vendor_id,
                    Clause.category.in_(["payment_terms", "payment"]),
                )
            )
        )
        clause_res = await db.execute(clause_query)
        payment_clauses = clause_res.scalars().all()
        primary_payment_clause = payment_clauses[0] if payment_clauses else None

        inv_amount = float(invoice.amount)
        po_val = float(invoice.po_value if invoice.po_value else po.value)

        # 1. Amount Check
        is_amount_mismatch, amount_type, delta_amount = check_amount_mismatch(inv_amount, po_val)

        # 2. Late Submission Check
        is_late, late_type, days_late = check_late_submission(invoice.submitted_at, po.expected_delivery_date)

        # 3. Terms Mismatch Check
        is_terms_mismatch = False
        terms_reason = None
        cited_clause_id = None
        if primary_payment_clause:
            is_terms_mismatch, terms_reason = check_terms_mismatch(
                invoice.payment_terms, primary_payment_clause.text_content
            )
            if is_terms_mismatch:
                cited_clause_id = primary_payment_clause.id

        # Determine overall match status
        has_mismatch = is_amount_mismatch or is_late or is_terms_mismatch
        mismatch_types = []
        if is_amount_mismatch and amount_type:
            mismatch_types.append(amount_type)
        if is_late and late_type:
            mismatch_types.append(late_type)
        if is_terms_mismatch:
            mismatch_types.append("terms_mismatch")

        primary_mismatch = mismatch_types[0] if mismatch_types else None
        max_delta = Decimal(str(delta_amount)) if is_amount_mismatch else Decimal("0")

        # Update Invoice record
        invoice.matched = not has_mismatch
        invoice.mismatch_type = primary_mismatch
        invoice.mismatch_delta = max_delta
        invoice.reconciled = True
        invoice.reconciled_at = datetime.now(timezone.utc)

        # Generate Risk Signals for mismatches
        if is_amount_mismatch:
            pct = (delta_amount / po_val) * 100 if po_val > 0 else 0
            severity = SeverityLevel.high if pct > 15 else SeverityLevel.medium
            desc = f"Invoice from {vendor_label} has {amount_type} of ₹{delta_amount:,.2f} ({pct:.1f}% over PO value of ₹{po_val:,.2f})"
            sig = RiskSignal(
                source_type=RiskSourceType.invoice,
                invoice_id=invoice.id,
                po_id=invoice.po_id,
                vendor_id=invoice.vendor_id,
                signal_type="invoice_amount_mismatch",
                severity=severity,
                description=desc,
            )
            db.add(sig)
            signals_created.append(sig)

        if is_late:
            severity = SeverityLevel.high if days_late > 45 else SeverityLevel.medium
            desc = f"Invoice from {vendor_label} submitted {days_late} days after PO expected delivery date"
            sig = RiskSignal(
                source_type=RiskSourceType.invoice,
                invoice_id=invoice.id,
                po_id=invoice.po_id,
                vendor_id=invoice.vendor_id,
                signal_type="invoice_late_submission",
                severity=severity,
                description=desc,
            )
            db.add(sig)
            signals_created.append(sig)

        if is_terms_mismatch:
            desc = terms_reason or f"Invoice payment terms '{invoice.payment_terms}' mismatch with contract clause"
            sig = RiskSignal(
                source_type=RiskSourceType.invoice,
                invoice_id=invoice.id,
                po_id=invoice.po_id,
                vendor_id=invoice.vendor_id,
                clause_id=cited_clause_id,
                signal_type="invoice_terms_mismatch",
                severity=SeverityLevel.medium,
                description=desc,
            )
            db.add(sig)
            signals_created.append(sig)

        # Write audit log — use vendor name + PO reference instead of raw UUIDs.
        # PurchaseOrder has no human-readable po_number/reference field (no such
        # column exists), so this falls back to a short id. Last 8 hex chars, not
        # first 8 -- this repo's seed data (scripts/seed_database.py) gives every
        # PO the same literal "50000000" prefix, so a prefix truncation displays
        # as the identical, meaningless "PO 50000000" for every single PO.
        po_ref = getattr(po, 'po_number', None) or getattr(po, 'reference', None) or str(po.id)[-8:]
        status_str = 'MATCHED' if not has_mismatch else f'MISMATCH ({', '.join(mismatch_types)})'
        reasoning = f"Invoice from {vendor_label} (PO {po_ref}): {status_str}"
        citations = []
        if is_amount_mismatch:
            citations.append({"type": "purchase_order", "id": str(invoice.po_id), "expected_value": po_val})
        if cited_clause_id:
            citations.append({"type": "clause", "id": str(cited_clause_id), "section": primary_payment_clause.section_number})

        await log_action(
            db=db,
            entity_type="invoice",
            entity_id=invoice.id,
            action="invoice_reconciled",
            actor="ai",
            reasoning=reasoning,
            citations=citations,
        )

        processed_count += 1

    await db.flush()
    return {
        "processed_count": processed_count,
        "signals_created_count": len(signals_created),
        "signals": [
            {
                "id": str(s.id),
                "signal_type": s.signal_type,
                "severity": s.severity.value if hasattr(s.severity, "value") else str(s.severity),
                "description": s.description,
            }
            for s in signals_created
        ],
    }
