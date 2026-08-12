import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, Body
from pydantic import BaseModel
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.ghost_po import GhostPOScore
from app.models.purchase_order import PurchaseOrder, Invoice
from app.models.vendor import Vendor
from app.engines.ghostpo_engine import compute_ghost_po_scores

router = APIRouter()


class AnalyzeRequest(BaseModel):
    project_id: Optional[uuid.UUID] = None


@router.post("/analyze")
async def analyze_ghostpo(
    payload: Optional[AnalyzeRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Recompute Ghost PO risk scores and return ranked watchlist."""
    project_id = payload.project_id if payload else None
    watchlist = await compute_ghost_po_scores(db=db, project_id=project_id, reconcile_first=True)
    await db.commit()

    return {
        "watchlist": watchlist,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/watchlist")
async def get_watchlist(
    db: AsyncSession = Depends(get_db),
):
    """Fetch cached Ghost PO watchlist ordered by risk score descending."""
    # Query cached scores joined with purchase order and vendor
    from app.models.contract import Contract
    query = (
        select(GhostPOScore, PurchaseOrder, Vendor, Contract.id)
        .join(PurchaseOrder, GhostPOScore.po_id == PurchaseOrder.id)
        .join(Vendor, PurchaseOrder.vendor_id == Vendor.id)
        .outerjoin(Contract, Vendor.id == Contract.vendor_id)
        .order_by(desc(GhostPOScore.risk_score))
    )
    result = await db.execute(query)
    rows = result.all()

    # If no cached scores exist yet, compute them on-the-fly
    if not rows:
        watchlist = await compute_ghost_po_scores(db=db, reconcile_first=True)
        await db.commit()
        return {
            "watchlist": watchlist,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }

    watchlist = []
    for score_row, po_row, vendor_row, contract_id in rows:
        watchlist.append({
            "po_id": str(po_row.id),
            "contract_id": str(contract_id) if contract_id else None,
            "vendor_name": vendor_row.name,
            "po_value": float(po_row.value),
            "risk_score": float(score_row.risk_score),
            "signals": score_row.driving_signals if isinstance(score_row.driving_signals, list) else [],
            "driving_signals": score_row.driving_signals if isinstance(score_row.driving_signals, list) else [],
            "status": po_row.status,
            # A vendor legitimately has many real POs (BuildCorp alone has 5
            # in the seed data), which reads as "duplicate-looking" rows when
            # only vendor name + value + score are shown -- category/order_date
            # give each row a real, distinguishing identity.
            "category": po_row.category,
            "order_date": po_row.order_date.isoformat() if po_row.order_date else None,
            "computed_at": score_row.computed_at.isoformat() if score_row.computed_at else None,
        })

    return {
        "watchlist": watchlist,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/invoices")
async def get_invoices(
    po_id: Optional[str] = Query(None),
    vendor_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Fetch invoices optionally filtered by po_id or vendor_id."""
    query = select(Invoice)

    if po_id:
        try:
            parsed_po = uuid.UUID(po_id)
            query = query.where(Invoice.po_id == parsed_po)
        except ValueError:
            return []

    if vendor_id:
        try:
            parsed_vendor = uuid.UUID(vendor_id)
            query = query.where(Invoice.vendor_id == parsed_vendor)
        except ValueError:
            return []

    query = query.order_by(desc(Invoice.submitted_at))
    result = await db.execute(query)
    invoices = result.scalars().all()

    return [
        {
            "id": str(inv.id),
            "invoice_id": str(inv.id),
            "po_id": str(inv.po_id),
            "vendor_id": str(inv.vendor_id),
            "amount": float(inv.amount),
            "po_value": float(inv.po_value) if inv.po_value else float(inv.amount),
            "payment_terms": inv.payment_terms,
            "line_item_summary": inv.line_item_summary,
            "submitted_at": inv.submitted_at.isoformat() if inv.submitted_at else None,
            "due_date": inv.due_date.isoformat() if inv.due_date else None,
            "matched": inv.matched,
            "mismatch_type": inv.mismatch_type,
            "mismatch_delta": float(inv.mismatch_delta) if inv.mismatch_delta is not None else None,
            "reconciled": inv.reconciled,
            "reconciled_at": inv.reconciled_at.isoformat() if inv.reconciled_at else None,
        }
        for inv in invoices
    ]

