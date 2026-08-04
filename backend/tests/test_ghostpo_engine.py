"""Tests for Invoice Reconciliation Engine (T-120) and Ghost PO Engine (T-201)."""

import pytest
import uuid
from datetime import datetime, date, timezone, timedelta
from app.engines.invoice_reconciler import (
    check_amount_mismatch,
    check_late_submission,
    check_terms_mismatch,
    reconcile_invoices,
)
from app.engines.ghostpo_engine import (
    calculate_component_scores,
    compute_ghost_po_scores,
)
from app.database import async_session_maker


def test_check_amount_mismatch():
    # Exactly matching
    mismatch, m_type, delta = check_amount_mismatch(1000.0, 1000.0)
    assert not mismatch
    assert delta == 0.0

    # Within 5% threshold (3% over)
    mismatch, m_type, delta = check_amount_mismatch(1030.0, 1000.0)
    assert not mismatch

    # Overage beyond 5% (15% over)
    mismatch, m_type, delta = check_amount_mismatch(1150.0, 1000.0)
    assert mismatch
    assert m_type == "amount_overage"
    assert delta == 150.0

    # Underage beyond 5% (20% under)
    mismatch, m_type, delta = check_amount_mismatch(800.0, 1000.0)
    assert mismatch
    assert m_type == "amount_underage"
    assert delta == 200.0


def test_check_late_submission():
    exp_date = date(2026, 6, 1)

    # Submitted on time
    sub_date = datetime(2026, 5, 25, tzinfo=timezone.utc)
    is_late, late_type, days = check_late_submission(sub_date, exp_date)
    assert not is_late
    assert days == 0

    # Submitted 10 days late (under 30-day threshold)
    sub_date = datetime(2026, 6, 11, tzinfo=timezone.utc)
    is_late, late_type, days = check_late_submission(sub_date, exp_date)
    assert not is_late

    # Submitted 45 days late (over 30-day threshold)
    sub_date = datetime(2026, 7, 16, tzinfo=timezone.utc)
    is_late, late_type, days = check_late_submission(sub_date, exp_date)
    assert is_late
    assert late_type == "late_submission"
    assert days == 45


def test_check_terms_mismatch():
    clause = "Payment shall be made within 15 calendar days of receipt of proper invoice."

    # Mismatch: Net-60 vs 15 days
    is_mismatch, reason = check_terms_mismatch("Net-60", clause)
    assert is_mismatch
    assert "15" in reason

    # Match: Net-15 vs 15 days
    is_mismatch, reason = check_terms_mismatch("Net-15", clause)
    assert not is_mismatch


def test_calculate_component_scores():
    score, driving_signals = calculate_component_scores(
        late_delivery_rate=0.40,  # 40 * 0.30 = 12 pts
        dispute_count=2,          # 50 * 0.15 = 7.5 pts
        price_volatility_index=0.25, # 25 * 0.15 = 3.75 pts
        po_value=1500000.0,
        avg_order_value=1000000.0,   # 50% dev * 0.10 = 5.0 pts
        clause_signals=[{"severity": "high", "description": "Unlimited liability clause", "clause_id": str(uuid.uuid4())}], # 100 * 0.20 = 20 pts
        invoice_signals=[{"severity": "high", "description": "15% invoice overage", "invoice_id": str(uuid.uuid4())}],    # 100 * 0.10 = 10 pts
    )

    # Total = 12 + 7.5 + 3.75 + 5.0 + 20 + 10 = 58.25 -> 58.3
    assert 55 <= score <= 65
    assert len(driving_signals) >= 4
    # Signals are sorted descending by contribution
    assert driving_signals[0]["score_contribution"] >= driving_signals[1]["score_contribution"]


@pytest.mark.asyncio
async def test_ghost_po_full_db_run():
    async with async_session_maker() as db:
        # Reconcile invoices
        reconcile_res = await reconcile_invoices(db)
        assert "processed_count" in reconcile_res

        # Compute Ghost PO scores
        watchlist = await compute_ghost_po_scores(db, reconcile_first=False)
        assert len(watchlist) > 0
        top = watchlist[0]
        assert "po_id" in top
        assert "risk_score" in top
        assert "driving_signals" in top
        assert 0 <= top["risk_score"] <= 100
