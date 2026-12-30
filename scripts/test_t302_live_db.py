"""
T-302 — Live Database Verification
======================================
scripts/test_briefing.py (existing) tests briefing.py's prompt/validator in
isolation, without a database. This script runs generate_and_cache_briefing()
-- the actual T-302 entry point -- against the live seeded DB: real card
counts (contracts/tenders/risk_signals), real top-N GhostPOScore rows, a
real LLM-generated briefing citing them, real TTS audio, and a real
demo_cache overwrite of the same row demo_reset.py's hardcoded fallback
uses.

Usage:
    python scripts/test_t302_live_db.py
"""

import asyncio
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.database import async_session_maker  # noqa: E402
from app.engines.briefing_engine import CACHE_KEY, generate_and_cache_briefing  # noqa: E402
from app.models.demo_cache import DemoCache  # noqa: E402


async def main():
    print("=" * 78)
    print("generate_and_cache_briefing() -- real cards, real GhostPOScore top-N, real TTS")
    print("=" * 78)

    async with async_session_maker() as db:
        payload = await generate_and_cache_briefing(db)
        await db.commit()

        print(f"cards: {payload['cards']}")
        print(f"briefing.text: {payload['briefing']['text']}")
        print(f"briefing.audio_url: {payload['briefing']['audio_url']}")

        cards = payload["cards"]
        sensible = all(isinstance(v, int) and v >= 0 for v in cards.values())
        print(f"\n[{'PASS' if sensible else 'FAIL'}] card counts are non-negative integers")

    print("\n" + "=" * 78)
    print("demo_cache row + cached-read latency (AC: <300ms when cached)")
    print("=" * 78)

    async with async_session_maker() as db:
        t0 = time.perf_counter()
        row = (
            await db.execute(select(DemoCache).where(DemoCache.cache_key == CACHE_KEY))
        ).scalar_one_or_none()
        elapsed_ms = (time.perf_counter() - t0) * 1000

        if row is None:
            print("[FAIL] no demo_cache row found")
        else:
            print(f"[OK] demo_cache row present: cache_type={row.cache_type} "
                  f"generated_at={row.generated_at}")
            print(f"     read latency: {elapsed_ms:.1f}ms")
            print(f"[{'PASS' if elapsed_ms < 300 else 'FAIL'}] cached read under 300ms")


if __name__ == "__main__":
    asyncio.run(main())
