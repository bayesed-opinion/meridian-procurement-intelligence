"""
T-212 — Live Database Verification
======================================
Every previous test of intent_router.py (scripts/test_intent_router.py)
explicitly could NOT touch the database -- no Postgres was available in
this dev environment, so the read paths (_read_summarize, _read_find_risk,
_read_explain_clause, _read_compare_vendors, _read_what_needs_attention)
were only verified by code inspection against the model schemas.

Now that a live pgvector/pg16 container is up (docker-compose.yml) and
migrated, this script runs route_voice_query() -- the actual T-212 entry
point -- end to end against real rows, for all 5 intents. This is the
first live-DB execution of this code.

Setup performed here (writes, using the real engines -- not hand-inserted
fixtures) before the voice queries:
  1. seed_database.py -- vendors, contracts, clauses, POs, invoices
  2. ghostpo_engine.compute_ghost_po_scores() -- real Ghost PO scores
     (heuristic, no LLM calls)
  3. vendor_engine.compare_vendors() for 2 vendors (BuildCorp, SteelPro)
     on the seeded tender -- real LLM-graded VendorScore rows (4 criteria
     x 2 vendors = 8 calls)
  4. counterfactual_engine.compute_and_store_counterfactual() -- real
     Counterfactual row (pure math, no LLM)

Then 5 route_voice_query() calls, one per intent (2 LLM calls each:
classify_intent + generate_response) = 10 more calls. ~18 Gemini calls
total for this whole script -- a deliberate one-time cost to verify a
previously code-inspection-only path, not a routine rerun.

Usage:
    python scripts/test_t212_live_db.py
"""

import asyncio
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from seed_database import (  # noqa: E402
    BUILDCORP_ID,
    CONTRACT_HIGH_ID,
    PROJECT_ID,
    STEELPRO_ID,
    TENDER_ID,
    seed_database,
)

from app.database import async_session_maker  # noqa: E402
from app.engines.counterfactual_engine import compute_and_store_counterfactual  # noqa: E402
from app.engines.ghostpo_engine import compute_ghost_po_scores  # noqa: E402
from app.engines.vendor_engine import compare_vendors as run_compare_vendors  # noqa: E402
from app.voice.intent_router import route_voice_query  # noqa: E402


async def setup_real_data():
    print("=" * 78)
    print("SETUP: seeding + running real engines to populate scored data")
    print("=" * 78)

    await seed_database()

    async with async_session_maker() as db:
        watchlist = await compute_ghost_po_scores(db, project_id=PROJECT_ID, reconcile_first=True)
        await db.commit()
        print(f"Ghost PO scores computed for {len(watchlist)} POs "
              f"(top: {watchlist[0]['vendor_name']} score {watchlist[0]['risk_score']})")

    async with async_session_maker() as db:
        results = await run_compare_vendors(TENDER_ID, [BUILDCORP_ID, STEELPRO_ID], db)
        for r in results:
            print(f"Vendor scored: {r.vendor_name} -> overall {r.overall_score_100}/100")

        # results are already VendorScoreResult with .vendor_id/.vendor_name/.scores_dict()
        # -- exactly what compute_and_store_counterfactual's hasattr(..., "scores_dict")
        # branch expects, same as api/vendors.py's own real call shape.
        cf = await compute_and_store_counterfactual(db=db, tender_id=TENDER_ID, ranked_vendors=results)
        await db.commit()
        print(f"Counterfactual computed: {cf}")

    print()


async def run_voice_queries():
    print("=" * 78)
    print("LIVE route_voice_query() CALLS AGAINST REAL DB ROWS")
    print("=" * 78)

    cases = [
        ("summarize", "contract", CONTRACT_HIGH_ID, "Can you summarize this contract for me?"),
        ("find_risk", "contract", CONTRACT_HIGH_ID, "Any risky clauses in here?"),
        ("explain_clause", "contract", CONTRACT_HIGH_ID, "Explain clause 1.1 to me"),
        ("compare_vendors", "vendor", TENDER_ID, "Why did SteelPro score lower than BuildCorp?"),
        ("what_needs_attention", "ghostpo", None, "Which POs are risky?"),
    ]

    async with async_session_maker() as db:
        for expected_intent, context_type, context_id, transcript in cases:
            result = await route_voice_query(db, transcript, context_type, context_id)
            ok = result.intent == expected_intent
            status = "OK" if ok else "REVIEW"
            print(f"\n[{status}] ({context_type}) \"{transcript}\"")
            print(f"       expected_intent={expected_intent}  got={result.intent}")
            print(f"       response: {result.response_text}")
            print(f"       cited_entity_ids: {result.cited_entity_ids}")


async def main():
    await setup_real_data()
    await run_voice_queries()


if __name__ == "__main__":
    asyncio.run(main())
