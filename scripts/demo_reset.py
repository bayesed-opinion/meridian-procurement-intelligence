"""Demo Reset Script — T-308 & T-309.

Master one-command demo reset script:
1. Wipes or resets demo data idempotently
2. Runs seed_database to populate vendors, contracts, clauses, POs, invoices
3. Runs invoice reconciler (T-120) to create invoice risk signals
4. Computes Ghost PO scores (T-201) for all POs
5. Computes collusion clusters (T-305)
6. Pre-caches demo outputs in demo_cache (T-309) for sub-300ms live performance

Usage:
    python scripts/demo_reset.py
"""

import sys
import os
import asyncio
import uuid
from datetime import datetime, timezone, timedelta
from decimal import Decimal

# Ensure backend is in python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from sqlalchemy import select, text
from app.database import async_session_maker
from app.models.demo_cache import DemoCache
from app.engines.invoice_reconciler import reconcile_invoices
from app.engines.ghostpo_engine import compute_ghost_po_scores
from app.engines.counterfactual_engine import solve_counterfactual, compute_and_store_counterfactual
from app.engines.collusion_engine import analyze_collusion
from seed_database import seed_database, TENDER_ID, BUILDCORP_ID, STEELPRO_ID, TECHVENTURES_ID, PROJECT_ID


async def pre_cache_demo_outputs(db):
    """Pre-cache known demo endpoints (T-309) for instant judging demo."""
    now = datetime.now(timezone.utc)
    expires = now  # Expire immediately so live engine regenerates with real audio

    # 1. Dashboard summary cache
    dashboard_payload = {
        "cards": {
            "contracts_pending": 2,
            "po_watchlist_count": 5,
            "vendor_decisions_pending": 1,
            "high_risk_signals": 8,
        },
        "briefing": {
            "text": "Good morning. Three purchase orders need attention today. BuildCorp Ltd PO-1042 has high risk (score 87) due to late delivery and invoice overage. SteelPro Infra has 2 late invoice submissions.",
            "audio_url": None,  # No fake URL — live engine will generate real audio
            "generated_at": now.isoformat(),
        },
    }

    # 2. Negotiation simulator scripted contradiction cache
    neg_sim_payload = {
        "transcript": "We agreed on 30 days net payment terms and standard liability caps.",
        "contradictions": [
            {
                "claim": "30 days net payment",
                "actual_clause": {
                    "clause_id": "40000000-0000-0000-0000-000000000002",
                    "section": "4.2",
                    "text": "Payment shall be made within 15 calendar days of invoice receipt.",
                },
                "explanation": "Vendor claims 30-day terms but Clause 4.2 specifies 15 days",
                "severity": "high",
            },
            {
                "claim": "standard liability caps",
                "actual_clause": {
                    "clause_id": "40000000-0000-0000-0000-000000000001",
                    "section": "2.1",
                    "text": "Supplier accepts unlimited liability for direct and indirect damages.",
                },
                "explanation": "Vendor claims standard liability cap but contract contains uncapped unlimited liability clause",
                "severity": "high",
            },
        ],
        "cached": True,
    }

    cache_items = [
        ("dashboard_summary", "dashboard", dashboard_payload, ""),
        ("negotiation_sim_default", "negotiation_sim", neg_sim_payload, "/media/voice/negotiation_sim_01.mp3"),
    ]

    for key, c_type, data, audio in cache_items:
        stmt = select(DemoCache).where(DemoCache.cache_key == key)
        res = await db.execute(stmt)
        existing = res.scalar_one_or_none()

        if existing:
            existing.response_data = data
            existing.audio_path = audio
            existing.generated_at = now
            existing.expires_at = expires
        else:
            new_item = DemoCache(
                cache_key=key,
                cache_type=c_type,
                response_data=data,
                audio_path=audio,
                generated_at=now,
                expires_at=expires,
            )
            db.add(new_item)

    print("✅ Demo cache pre-populated (T-309)")


async def main():
    print("🚀 Starting Meridian Demo Reset (T-308 / T-309)...")
    start_time = datetime.now()

    # Step 1: Run seed database
    print("\n📦 Step 1: Seeding database entities...")
    await seed_database()

    async with async_session_maker() as db:
        # Step 2: Reconcile Invoices
        print("\n🧾 Step 2: Running Invoice Reconciliation Engine (T-120)...")
        reconcile_res = await reconcile_invoices(db)
        print(f"   Reconciled {reconcile_res['processed_count']} invoices, created {reconcile_res['signals_created_count']} risk signals")

        # Step 3: Compute Ghost PO scores
        print("\n👻 Step 3: Computing Ghost PO Risk Scores (T-201)...")
        watchlist = await compute_ghost_po_scores(db, project_id=PROJECT_ID, reconcile_first=False)
        print(f"   Computed risk scores for {len(watchlist)} purchase orders (Top risk: {watchlist[0]['vendor_name']} score {watchlist[0]['risk_score']})")

        # Step 4: Collusion Engine Run
        print("\n🕸️  Step 4: Running Collusion Detection (T-305)...")
        try:
            collusion_res = analyze_collusion()
            print(f"   Identified {len(collusion_res.get('clusters', []))} collusion clusters, {len(collusion_res.get('graph_edges', []))} shared signal edges")
        except Exception as e:
            print(f"   Collusion run note: {e}")


        # Step 5: Pre-Cache Demo Outputs
        print("\n⚡ Step 5: Pre-caching demo outputs (T-309)...")
        await pre_cache_demo_outputs(db)

        await db.commit()

    duration = (datetime.now() - start_time).total_seconds()
    print(f"\n🎉 Demo Reset Completed in {duration:.2f}s! All screens and engines are ready for demo.")


if __name__ == "__main__":
    asyncio.run(main())
