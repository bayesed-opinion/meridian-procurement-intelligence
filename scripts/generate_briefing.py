"""
T-302 — Dashboard Briefing Generation CLI
=============================================
Thin CLI wrapper around app.engines.briefing_engine.generate_and_cache_briefing
-- the real logic lives there (same directionality as demo_reset.py, which
imports engines FROM app.engines.*, not the reverse). Run this standalone to
refresh the dashboard_summary cache with real data at any time, independent
of a full demo_reset.py run.

Usage:
    python scripts/generate_briefing.py
"""

import asyncio
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.database import async_session  # noqa: E402
from app.engines.briefing_engine import generate_and_cache_briefing  # noqa: E402


async def main():
    async with async_session() as db:
        payload = await generate_and_cache_briefing(db)
        await db.commit()
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
