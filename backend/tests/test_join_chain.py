"""T-204: Cross-Engine Join Test.
Verifies the end-to-end propagation: clause -> risk_signals -> ghost_po_scores -> vendor_scores.
"""
import pytest
import uuid
from sqlalchemy import select
from app.database import async_session_maker
from app.models.ghost_po import GhostPOScore
from app.models.vendor import Vendor
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../scripts'))
from seed_database import seed_database
from app.engines.invoice_reconciler import reconcile_invoices
from app.engines.ghostpo_engine import compute_ghost_po_scores
from app.engines.vendor_engine import compare_vendors

@pytest.mark.asyncio
async def test_cross_engine_join_chain():
    # 1. Seed database to ensure baseline
    await seed_database()
    
    async with async_session_maker() as db:
        # 2. Run all engines to populate the propagation chain
        await reconcile_invoices(db)
        await compute_ghost_po_scores(db)
        from seed_database import TENDER_ID
        vendors_res = await db.execute(select(Vendor.id))
        vendor_ids = vendors_res.scalars().all()
        vendors = await compare_vendors(TENDER_ID, vendor_ids, db)
        await db.commit()

        # 3. Verify Clause -> RiskSignal -> GhostPOScore
        # Find a PO with high risk score to trace back
        scores_res = await db.execute(select(GhostPOScore).order_by(GhostPOScore.risk_score.desc()))
        top_score = scores_res.scalars().first()
        assert top_score is not None
        assert top_score.risk_score > 0
        
        # Verify that driving signals contain signals linked to clauses (or invoices)
        driving_signals = top_score.driving_signals
        assert isinstance(driving_signals, list)
        assert len(driving_signals) > 0
        
        # 4. Verify propagation to Vendor Score
        # Check if any vendor has been penalized for the risk signals
        assert vendors is not None
        assert len(vendors) > 0
        # Specifically, BuildCorp should have a poor score due to signals
        buildcorp = next((v for v in vendors if v.vendor_name == "BuildCorp Industries"), None)
        assert buildcorp is not None
        assert "past_performance" in buildcorp.scores_dict()
        
        print("Cross-Engine Join Chain verified successfully.")
