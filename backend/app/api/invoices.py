"""Invoices API Router — T-120 / T-202."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.purchase_order import Invoice

router = APIRouter()


@router.get("")
@router.get("/")
async def list_invoices(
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
