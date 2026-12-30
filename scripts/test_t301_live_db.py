"""
T-301 — Live Database Verification
======================================
scripts/test_negotiation_engine.py explicitly fed check_contradiction() a
hardcoded, exact clause (no DB) because there was no Postgres to search --
so the actual T-114 step (search_similar_clauses: embed the claim, cosine-
search pgvector) was never exercised for this ticket. That step is the
whole reason a similarity search exists at all -- a vendor's spoken claim
never names a section number.

This script runs run_negotiation_sim() -- the real, complete pipeline --
against the seeded BuildCorp contract (CONTRACT_HIGH_ID), whose clause 5.1
is a real Net-60 payment term. It relies on scripts/seed_database.py having
already embedded that clause (fixed in this same session -- seed data had
no embeddings at all before, a separate real gap from this one).

Also runs cache_negotiation_sim_result() to verify the demo_cache write.

Usage:
    python scripts/test_t301_live_db.py
"""

import asyncio
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from seed_database import CONTRACT_HIGH_ID  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.database import async_session_maker  # noqa: E402
from app.engines.negotiation_engine import cache_negotiation_sim_result, run_negotiation_sim  # noqa: E402
from app.models.demo_cache import DemoCache  # noqa: E402

# BuildCorp clause 5.1 (real seeded text): "Payment terms shall be Net-60
# from date of invoice submission..." -- ticket's own scripted claim ("we
# agreed to 30 days") should be found via similarity search (no section
# number named) and flagged as a contradiction against this Net-60 term.
SCRIPTED_TRANSCRIPT = "Just to confirm our arrangement -- we agreed to 30 days for payment, correct?"


async def main():
    print("=" * 78)
    print(f"run_negotiation_sim() -- real similarity search, real DB, contract={CONTRACT_HIGH_ID}")
    print("=" * 78)

    async with async_session_maker() as db:
        result = await run_negotiation_sim(db, SCRIPTED_TRANSCRIPT, CONTRACT_HIGH_ID)
        await db.commit()

        print(f"Transcript: \"{result.transcript}\"")
        print(f"contradiction_detected: {result.contradiction_detected}")
        for c in result.contradictions:
            print(f"  - claim={c.claim!r} type={c.claim_type} clause={c.section_number} "
                  f"(id={c.clause_id}) severity={c.severity}")
            print(f"    clause_text: {c.clause_text}")
            print(f"    explanation: {c.explanation}")
        print(f"alert_text: {result.alert_text}")
        print(f"audio_url: {result.audio_url}")

        ac_pass = result.contradiction_detected and any(
            c.section_number == "5.1" for c in result.contradictions
        )
        print(f"\n[{'PASS' if ac_pass else 'FAIL'}] T-301 AC via REAL similarity search "
              f"(no hardcoded clause_id): scripted '30 days' claim found clause 5.1 "
              f"(Net-60 payment) and flagged a contradiction")

        print("\n" + "=" * 78)
        print("cache_negotiation_sim_result() -- demo_cache write")
        print("=" * 78)
        await cache_negotiation_sim_result(db, result)
        await db.commit()

        row = (
            await db.execute(select(DemoCache).where(DemoCache.cache_key == "negotiation_sim_default"))
        ).scalar_one_or_none()
        if row is None:
            print("[FAIL] no demo_cache row found after write")
        else:
            print(f"[OK] demo_cache row present: cache_type={row.cache_type} "
                  f"generated_at={row.generated_at}")
            print(f"     response_data.alert_text: {row.response_data.get('alert_text')}")
            print(f"     response_data.contradictions: {len(row.response_data.get('contradictions', []))}")


if __name__ == "__main__":
    asyncio.run(main())
