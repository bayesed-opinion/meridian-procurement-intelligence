"""
Meridian Seed Script (T-116)
============================
Populates the database with demo data for development and testing.
Idempotent: uses UPSERT (ON CONFLICT DO NOTHING) patterns.

Data seeded:
- 1 project
- 1 user
- 5 vendors (BuildCorp=high-risk, SteelPro=medium, TechVentures=low, ConcreteWorks, ElectraPower)
- 5 vendor histories
- 3 contracts (pre-segmented, pre-scored)
- ~15 clauses across contracts
- 20+ purchase orders
- 1 tender
- 5 invoices with mismatch data (T-121)
- Risk signals from clauses and invoices

Usage:
    cd backend/
    source .venv/bin/activate
    python -m scripts.seed_database
    # or: python ../scripts/seed_database.py
"""

import asyncio
import uuid
import sys
import os
from datetime import datetime, date, timedelta, timezone
from decimal import Decimal
from pathlib import Path

# Add backend to path so we can import app modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.utils.embedding_client import embed_text
from app.utils.llm_client import LLMCallFailed


# ─── Fixed UUIDs for deterministic seeding ───
PROJECT_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000010")
TENDER_ID = uuid.UUID("00000000-0000-0000-0000-000000000020")

# Vendor IDs
BUILDCORP_ID = uuid.UUID("10000000-0000-0000-0000-000000000001")
STEELPRO_ID = uuid.UUID("10000000-0000-0000-0000-000000000002")
TECHVENTURES_ID = uuid.UUID("10000000-0000-0000-0000-000000000003")
CONCRETEWORKS_ID = uuid.UUID("10000000-0000-0000-0000-000000000004")
ELECTRAPOWER_ID = uuid.UUID("10000000-0000-0000-0000-000000000005")

# Contract IDs
CONTRACT_HIGH_ID = uuid.UUID("20000000-0000-0000-0000-000000000001")
CONTRACT_MED_ID = uuid.UUID("20000000-0000-0000-0000-000000000002")
CONTRACT_LOW_ID = uuid.UUID("20000000-0000-0000-0000-000000000003")

# Vendor History IDs
VH_BUILDCORP_ID = uuid.UUID("30000000-0000-0000-0000-000000000001")
VH_STEELPRO_ID = uuid.UUID("30000000-0000-0000-0000-000000000002")
VH_TECHVENTURES_ID = uuid.UUID("30000000-0000-0000-0000-000000000003")
VH_CONCRETEWORKS_ID = uuid.UUID("30000000-0000-0000-0000-000000000004")
VH_ELECTRAPOWER_ID = uuid.UUID("30000000-0000-0000-0000-000000000005")

NOW = datetime.now(timezone.utc)


async def seed_database():
    """Main seeding function."""
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://meridian:password@localhost:5432/meridian")
    engine = create_async_engine(db_url, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        async with session.begin():
            # Enable pgvector extension
            await session.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

            # ─── Users ───
            await session.execute(text("""
                INSERT INTO users (id, name, email, role, created_at)
                VALUES (:id, :name, :email, :role, :created_at)
                ON CONFLICT (id) DO NOTHING
            """), {
                "id": USER_ID, "name": "Demo User", "email": "demo@meridian.ai",
                "role": "procurement_manager", "created_at": NOW
            })
            print("✅ Users seeded")

            # ─── Projects ───
            await session.execute(text("""
                INSERT INTO projects (id, name, org_id, created_at)
                VALUES (:id, :name, :org_id, :created_at)
                ON CONFLICT (id) DO NOTHING
            """), {
                "id": PROJECT_ID, "name": "Metro Line Phase-2 Expansion",
                "org_id": uuid.UUID("00000000-0000-0000-0000-000000000099"),
                "created_at": NOW
            })
            print("✅ Projects seeded")

            # ─── Vendors ───
            vendors = [
                {
                    "id": BUILDCORP_ID, "name": "BuildCorp Industries",
                    "registration_address": "45 Industrial Estate, Sector 12, Gurgaon, Haryana 122001",
                    "bank_account_ref": "HDFC-9912XX4501",
                    "contact_info": '{"phone": "+91-9876543210", "email": "contracts@buildcorp.in", "gst": "06AABCB1234A1Z5"}'
                },
                {
                    "id": STEELPRO_ID, "name": "SteelPro Solutions",
                    "registration_address": "Plot 78, MIDC Ranjangaon, Pune, Maharashtra 412220",
                    "bank_account_ref": "SBI-5567XX8821",
                    "contact_info": '{"phone": "+91-9988776655", "email": "bids@steelpro.in", "gst": "27AADCS5678B1Z3"}'
                },
                {
                    "id": TECHVENTURES_ID, "name": "TechVentures Engineering",
                    "registration_address": "12/A Knowledge Park, Noida, UP 201309",
                    "bank_account_ref": "ICICI-3344XX7712",
                    "contact_info": '{"phone": "+91-8877665544", "email": "procurement@techventures.in", "gst": "09AABCT9012C1Z1"}'
                },
                {
                    "id": CONCRETEWORKS_ID, "name": "ConcreteWorks Ltd",
                    "registration_address": "Survey No 234, Hosur Road, Bangalore, Karnataka 560100",
                    "bank_account_ref": "AXIS-7788XX3345",
                    "contact_info": '{"phone": "+91-7766554433", "email": "sales@concreteworks.in", "gst": "29AABCC3456D1Z7"}'
                },
                {
                    "id": ELECTRAPOWER_ID, "name": "ElectraPower Systems",
                    "registration_address": "B-52 Okhla Industrial Area Phase-2, New Delhi 110020",
                    "bank_account_ref": "PNB-1122XX5567",
                    "contact_info": '{"phone": "+91-6655443322", "email": "tenders@electrapower.in", "gst": "07AABCE7890E1Z2"}'
                },
            ]
            for v in vendors:
                await session.execute(text("""
                    INSERT INTO vendors (id, name, registration_address, bank_account_ref, contact_info)
                    VALUES (:id, :name, :registration_address, :bank_account_ref, CAST(:contact_info AS jsonb))
                    ON CONFLICT (id) DO NOTHING
                """), v)
            print("✅ Vendors seeded (5)")

            # ─── Vendor History ───
            histories = [
                {"id": VH_BUILDCORP_ID, "vendor_id": BUILDCORP_ID, "category": "structural",
                 "late_delivery_rate": 0.32, "dispute_count": 7, "avg_order_value": Decimal("4500000"),
                 "price_volatility_index": 0.18},
                {"id": VH_STEELPRO_ID, "vendor_id": STEELPRO_ID, "category": "steel_supply",
                 "late_delivery_rate": 0.12, "dispute_count": 2, "avg_order_value": Decimal("2800000"),
                 "price_volatility_index": 0.09},
                {"id": VH_TECHVENTURES_ID, "vendor_id": TECHVENTURES_ID, "category": "electrical",
                 "late_delivery_rate": 0.05, "dispute_count": 0, "avg_order_value": Decimal("1500000"),
                 "price_volatility_index": 0.04},
                {"id": VH_CONCRETEWORKS_ID, "vendor_id": CONCRETEWORKS_ID, "category": "concrete",
                 "late_delivery_rate": 0.08, "dispute_count": 1, "avg_order_value": Decimal("3200000"),
                 "price_volatility_index": 0.07},
                {"id": VH_ELECTRAPOWER_ID, "vendor_id": ELECTRAPOWER_ID, "category": "electrical",
                 "late_delivery_rate": 0.15, "dispute_count": 3, "avg_order_value": Decimal("2100000"),
                 "price_volatility_index": 0.11},
            ]
            for h in histories:
                await session.execute(text("""
                    INSERT INTO vendor_history (id, vendor_id, category, late_delivery_rate,
                        dispute_count, avg_order_value, price_volatility_index)
                    VALUES (:id, :vendor_id, :category, :late_delivery_rate,
                        :dispute_count, :avg_order_value, :price_volatility_index)
                    ON CONFLICT (id) DO NOTHING
                """), h)
            print("✅ Vendor history seeded (5)")

            # ─── Tenders ───
            await session.execute(text("""
                INSERT INTO tenders (id, project_id, name, status, created_at)
                VALUES (:id, :project_id, :name, :status, :created_at)
                ON CONFLICT (id) DO NOTHING
            """), {
                "id": TENDER_ID, "project_id": PROJECT_ID,
                "name": "Metro Phase-2 Structural & MEP Works",
                "status": "evaluation", "created_at": NOW
            })
            print("✅ Tenders seeded (1)")

            # ─── Contracts ───
            contracts = [
                {
                    "id": CONTRACT_HIGH_ID, "project_id": PROJECT_ID, "vendor_id": BUILDCORP_ID,
                    "filename": "BuildCorp_Structural_Contract_2026.pdf",
                    "file_path": "uploads/BuildCorp_Structural_Contract_2026.pdf",
                    "status": "scored", "overall_risk_score": 78.5,
                    # Shape must match TopDriver (app/schemas/contracts.py) / get_top_drivers()
                    # (app/engines/risk_engine.py) exactly -- {clause_id, category, risk_tier,
                    # summary} -- a plain string array here 500s GET /contracts/{id}. clause_ids
                    # below are this same file's own high_risk_clauses rows 1/2/4
                    # (40000000-0000-0000-0001-00000000000{1,2,4}), ranked by tier_points*weight
                    # the same way get_top_drivers() would (liability 1.5, termination 1.3,
                    # force_majeure 1.0 -- all "high" tier, so highest-weight-first).
                    "top_drivers": '''[
                        {"clause_id": "40000000-0000-0000-0001-000000000001", "category": "liability", "risk_tier": "high", "summary": "Uncapped liability clause -- no monetary ceiling on contractor's exposure. Industry standard is typically capped at 2x contract value."},
                        {"clause_id": "40000000-0000-0000-0001-000000000002", "category": "termination", "risk_tier": "high", "summary": "One-sided auto-renewal with 180-day notice locks the client in. Contractor cannot exit. Highly unfavorable."},
                        {"clause_id": "40000000-0000-0000-0001-000000000004", "category": "force_majeure", "risk_tier": "high", "summary": "No force majeure relief -- contractor bears all risk from uncontrollable events. Extremely unusual."}
                    ]''',
                    "uploaded_at": NOW, "raw_text_ref": None
                },
                {
                    "id": CONTRACT_MED_ID, "project_id": PROJECT_ID, "vendor_id": STEELPRO_ID,
                    "filename": "SteelPro_Supply_Agreement_2026.pdf",
                    "file_path": "uploads/SteelPro_Supply_Agreement_2026.pdf",
                    "status": "scored", "overall_risk_score": 42.0,
                    # clause_ids are this file's own medium_risk_clauses rows 1/3/2
                    # (40000000-0000-0000-0002-00000000000{1,3,2}), ranked liability(1.5) >
                    # termination(1.3) > payment(1.2) by tier_points*weight (all "medium" tier).
                    "top_drivers": '''[
                        {"clause_id": "40000000-0000-0000-0002-000000000001", "category": "liability", "risk_tier": "medium", "summary": "Liability capped at 2x -- industry standard. Consequential exclusion is reasonable."},
                        {"clause_id": "40000000-0000-0000-0002-000000000003", "category": "termination", "risk_tier": "medium", "summary": "Balanced termination -- mutual convenience exit with cure period."},
                        {"clause_id": "40000000-0000-0000-0002-000000000002", "category": "payment", "risk_tier": "medium", "summary": "30-day terms with interest -- balanced and fair."}
                    ]''',
                    "uploaded_at": NOW, "raw_text_ref": None
                },
                {
                    "id": CONTRACT_LOW_ID, "project_id": PROJECT_ID, "vendor_id": TECHVENTURES_ID,
                    "filename": "TechVentures_Electrical_Contract_2026.pdf",
                    "file_path": "uploads/TechVentures_Electrical_Contract_2026.pdf",
                    "status": "scored", "overall_risk_score": 15.0,
                    # All clauses are "low" tier (0 tier_points) -- genuinely no risk driver
                    # exists to report, so [] is the honest value, not 3 arbitrary zero-weight
                    # picks.
                    "top_drivers": '[]',
                    "uploaded_at": NOW, "raw_text_ref": None
                },
            ]
            for c in contracts:
                await session.execute(text("""
                    INSERT INTO contracts (id, project_id, vendor_id, filename, file_path,
                        status, overall_risk_score, top_drivers, uploaded_at, raw_text_ref)
                    VALUES (:id, :project_id, :vendor_id, :filename, :file_path,
                        :status, :overall_risk_score, CAST(:top_drivers AS jsonb), :uploaded_at, :raw_text_ref)
                    ON CONFLICT (id) DO NOTHING
                """), c)
            print("✅ Contracts seeded (3)")

            # ─── Clauses (pre-segmented, pre-scored) ───
            clause_id_counter = 0
            clauses = []

            # BuildCorp HIGH RISK clauses
            high_risk_clauses = [
                ("1.1", 1, "liability", "high", "The Contractor shall bear unlimited liability for all damages, losses, and claims arising from the performance of this contract, including consequential and indirect damages without any cap or limitation.", "Uncapped liability clause — no monetary ceiling on contractor's exposure. Industry standard is typically capped at 2x contract value.", "high"),
                ("3.2", 2, "termination", "high", "This agreement shall automatically renew for successive 12-month periods unless terminated by the Client with 180 days written notice. The Contractor may not terminate this agreement under any circumstances.", "One-sided auto-renewal with 180-day notice locks the client in. Contractor cannot exit. Highly unfavorable.", "high"),
                ("5.1", 3, "payment", "medium", "Payment terms shall be Net-60 from date of invoice submission. Late payment shall not accrue interest. The Client reserves the right to withhold up to 20% of any invoice amount pending final quality verification.", "Extended 60-day payment with 20% retention and no late payment interest — cash flow risk for contractor.", "high"),
                ("7.3", 4, "force_majeure", "high", "Force majeure events shall not excuse the Contractor from performance. The Contractor shall maintain full performance obligations regardless of pandemic, natural disaster, or government action.", "No force majeure relief — contractor bears all risk from uncontrollable events. Extremely unusual.", "high"),
                ("9.1", 5, "delivery", "medium", "Liquidated damages for late delivery shall be calculated at 2% of total contract value per week of delay, with no cap on total liquidated damages.", "Uncapped LDs at 2%/week — could exceed contract value within 50 weeks.", "medium"),
            ]
            for section, page, category, risk_tier, text_content, explanation, confidence in high_risk_clauses:
                clause_id_counter += 1
                cid = uuid.UUID(f"40000000-0000-0000-0001-{clause_id_counter:012d}")
                clauses.append({
                    "id": cid, "contract_id": CONTRACT_HIGH_ID,
                    "section_number": section, "page": page, "text_content": text_content,
                    "category": category, "risk_tier": risk_tier,
                    "explanation": explanation, "confidence": confidence,
                    "llm_model_version": "gemini-2.5-flash"
                })

            # SteelPro MEDIUM RISK clauses
            medium_risk_clauses = [
                ("2.1", 1, "liability", "medium", "The Supplier's total aggregate liability under this agreement shall not exceed two (2) times the total contract value. Consequential damages are excluded.", "Liability capped at 2x — industry standard. Consequential exclusion is reasonable.", "high"),
                ("4.1", 2, "payment", "medium", "Payment shall be made within 30 days of invoice receipt. Late payments shall accrue interest at 1.5% per month.", "30-day terms with interest — balanced and fair.", "high"),
                ("6.2", 3, "termination", "medium", "Either party may terminate this agreement with 60 days written notice for convenience, or immediately for material breach with 30 days cure period.", "Balanced termination — mutual convenience exit with cure period.", "high"),
                ("8.1", 4, "delivery", "medium", "Liquidated damages for late delivery shall be 0.5% of the delayed shipment value per week, capped at 10% of total contract value.", "Reasonable LD structure with cap at 10%.", "medium"),
                ("10.1", 5, "force_majeure", "low", "In the event of force majeure, both parties shall be excused from performance for the duration of the event. Either party may terminate if force majeure extends beyond 90 days.", "Standard balanced force majeure clause.", "high"),
            ]
            for section, page, category, risk_tier, text_content, explanation, confidence in medium_risk_clauses:
                clause_id_counter += 1
                cid = uuid.UUID(f"40000000-0000-0000-0002-{clause_id_counter:012d}")
                clauses.append({
                    "id": cid, "contract_id": CONTRACT_MED_ID,
                    "section_number": section, "page": page, "text_content": text_content,
                    "category": category, "risk_tier": risk_tier,
                    "explanation": explanation, "confidence": confidence,
                    "llm_model_version": "gemini-2.5-flash"
                })

            # TechVentures LOW RISK clauses
            low_risk_clauses = [
                ("1.1", 1, "liability", "low", "The Provider's total liability shall not exceed the fees paid by Client in the twelve months preceding the claim. Neither party shall be liable for indirect or consequential damages.", "Liability capped at 12-month fees — conservative and protective.", "high"),
                ("2.1", 1, "payment", "low", "Payment shall be due within 15 business days of invoice submission via electronic transfer. Late payment interest at RBI base rate + 2%.", "Prompt 15-day payment with fair interest rate.", "high"),
                ("3.1", 2, "termination", "low", "Either party may terminate with 30 days written notice. Upon termination, Provider shall deliver all work product completed to date.", "Clean, mutual, short-notice termination with work product transfer.", "high"),
                ("4.1", 2, "force_majeure", "low", "Force majeure excuses both parties. If event exceeds 60 days, either party may terminate with prorated refund of prepaid fees.", "Best-practice force majeure with prorated refund.", "high"),
                ("5.1", 3, "delivery", "low", "Service level agreement targets 99% on-time delivery. Liquidated damages of 0.25% per week, capped at 5% of the applicable order value.", "Low LD rate with conservative cap — vendor-friendly.", "high"),
            ]
            for section, page, category, risk_tier, text_content, explanation, confidence in low_risk_clauses:
                clause_id_counter += 1
                cid = uuid.UUID(f"40000000-0000-0000-0003-{clause_id_counter:012d}")
                clauses.append({
                    "id": cid, "contract_id": CONTRACT_LOW_ID,
                    "section_number": section, "page": page, "text_content": text_content,
                    "category": category, "risk_tier": risk_tier,
                    "explanation": explanation, "confidence": confidence,
                    "llm_model_version": "gemini-2.5-flash"
                })

            for cl in clauses:
                await session.execute(text("""
                    INSERT INTO clauses (id, contract_id, section_number, page, text_content,
                        category, risk_tier, explanation, confidence, llm_model_version)
                    VALUES (:id, :contract_id, :section_number, :page, :text_content,
                        :category, :risk_tier, :explanation, :confidence, :llm_model_version)
                    ON CONFLICT (id) DO NOTHING
                """), cl)
            print(f"✅ Clauses seeded ({len(clauses)})")

            # ─── Embed Clauses (T-114) ───
            # Without this, Clause.embedding_vector stays NULL for every seeded
            # clause -- search_similar_clauses() (negotiation sim's contradiction
            # check, voice's non-exact-match explain_clause fallback) filters on
            # `embedding_vector IS NOT NULL`, so both would silently return
            # nothing for any seed-data contract. Real contract uploads get this
            # from contract_pipeline.py's own embed_text() call; seed data needs
            # its own, same call/task_type, since it bypasses that pipeline.
            embedded_count, skipped_count, failed_count = 0, 0, 0
            for cl in clauses:
                existing = (await session.execute(
                    text("SELECT embedding_vector FROM clauses WHERE id = :id"), {"id": cl["id"]}
                )).first()
                if existing and existing[0] is not None:
                    skipped_count += 1
                    continue
                try:
                    vector = await embed_text(cl["text_content"], task_type="RETRIEVAL_DOCUMENT")
                    vec_literal = "[" + ",".join(str(x) for x in vector) + "]"
                    await session.execute(
                        text("UPDATE clauses SET embedding_vector = CAST(:vec AS vector) WHERE id = :id"),
                        {"vec": vec_literal, "id": cl["id"]},
                    )
                    embedded_count += 1
                except LLMCallFailed as exc:
                    failed_count += 1
                    print(f"   ⚠️  embedding failed for clause {cl['id']}: {exc}")
            print(f"✅ Clauses embedded ({embedded_count} new, {skipped_count} already embedded, "
                  f"{failed_count} failed)")

            # ─── Purchase Orders ───
            po_data = []
            po_counter = 0
            vendor_po_map = [
                (BUILDCORP_ID, "structural", [
                    (4500000, "2026-01-15", "2026-04-15", "delivered_late"),
                    (3200000, "2026-02-20", "2026-05-20", "in_transit"),
                    (5100000, "2026-03-10", "2026-06-10", "open"),
                    (2800000, "2026-04-01", "2026-07-01", "open"),
                    (6700000, "2026-05-15", "2026-08-15", "open"),
                ]),
                (STEELPRO_ID, "steel_supply", [
                    (2800000, "2026-01-20", "2026-03-20", "delivered"),
                    (3100000, "2026-02-15", "2026-04-15", "delivered"),
                    (2500000, "2026-03-25", "2026-05-25", "in_transit"),
                    (4200000, "2026-04-10", "2026-07-10", "open"),
                ]),
                (TECHVENTURES_ID, "electrical", [
                    (1500000, "2026-02-01", "2026-04-01", "delivered"),
                    (1800000, "2026-03-15", "2026-05-15", "delivered"),
                    (2200000, "2026-04-20", "2026-06-20", "open"),
                    (1300000, "2026-05-10", "2026-07-10", "open"),
                ]),
                (CONCRETEWORKS_ID, "concrete", [
                    (3200000, "2026-01-25", "2026-03-25", "delivered"),
                    (2900000, "2026-03-01", "2026-05-01", "delivered_late"),
                    (3500000, "2026-04-15", "2026-06-15", "in_transit"),
                    (4100000, "2026-05-20", "2026-08-20", "open"),
                ]),
                (ELECTRAPOWER_ID, "electrical", [
                    (2100000, "2026-02-10", "2026-04-10", "delivered"),
                    (2400000, "2026-03-20", "2026-05-20", "delivered_late"),
                    (1900000, "2026-04-25", "2026-06-25", "open"),
                    (2700000, "2026-05-30", "2026-08-30", "open"),
                ]),
            ]
            for vendor_id, category, orders in vendor_po_map:
                for value, order_dt, delivery_dt, status in orders:
                    po_counter += 1
                    po_id = uuid.UUID(f"50000000-0000-0000-0000-{po_counter:012d}")
                    po_data.append({
                        "id": po_id, "project_id": PROJECT_ID, "vendor_id": vendor_id,
                        "category": category, "value": Decimal(str(value)),
                        "order_date": date.fromisoformat(order_dt),
                        "expected_delivery_date": date.fromisoformat(delivery_dt),
                        "status": status
                    })

            for po in po_data:
                await session.execute(text("""
                    INSERT INTO purchase_orders (id, project_id, vendor_id, category, value,
                        order_date, expected_delivery_date, status)
                    VALUES (:id, :project_id, :vendor_id, :category, :value,
                        :order_date, :expected_delivery_date, :status)
                    ON CONFLICT (id) DO NOTHING
                """), po)
            print(f"✅ Purchase orders seeded ({len(po_data)})")

            # ─── Invoices (T-121: Invoice Seed Data) ───
            invoices = [
                # BuildCorp overages > 15%
                {
                    "id": uuid.UUID("60000000-0000-0000-0000-000000000001"),
                    "po_id": po_data[0]["id"], "vendor_id": BUILDCORP_ID,
                    "amount": Decimal("5175000"), "po_value": Decimal("4500000"),
                    "payment_terms": "Net-60", "line_item_summary": "Structural steel beams, foundation anchors, welding services",
                    "submitted_at": NOW - timedelta(days=30), "due_date": NOW + timedelta(days=30),
                    "matched": False, "mismatch_type": "amount_overage",
                    "mismatch_delta": Decimal("675000"), "reconciled": False, "reconciled_at": None
                },
                {
                    "id": uuid.UUID("60000000-0000-0000-0000-000000000002"),
                    "po_id": po_data[1]["id"], "vendor_id": BUILDCORP_ID,
                    "amount": Decimal("3840000"), "po_value": Decimal("3200000"),
                    "payment_terms": "Net-60", "line_item_summary": "Reinforcement bars, column formwork, concrete pumping",
                    "submitted_at": NOW - timedelta(days=15), "due_date": NOW + timedelta(days=45),
                    "matched": False, "mismatch_type": "amount_overage",
                    "mismatch_delta": Decimal("640000"), "reconciled": False, "reconciled_at": None
                },
                {
                    "id": uuid.UUID("60000000-0000-0000-0000-000000000003"),
                    "po_id": po_data[2]["id"], "vendor_id": BUILDCORP_ID,
                    "amount": Decimal("5865000"), "po_value": Decimal("5100000"),
                    "payment_terms": "Net-60", "line_item_summary": "Pre-stressed concrete panels, installation labor",
                    "submitted_at": NOW - timedelta(days=5), "due_date": NOW + timedelta(days=55),
                    "matched": False, "mismatch_type": "amount_overage",
                    "mismatch_delta": Decimal("765000"), "reconciled": False, "reconciled_at": None
                },
                # SteelPro late submissions
                {
                    "id": uuid.UUID("60000000-0000-0000-0000-000000000004"),
                    "po_id": po_data[5]["id"], "vendor_id": STEELPRO_ID,
                    "amount": Decimal("2800000"), "po_value": Decimal("2800000"),
                    "payment_terms": "Net-30", "line_item_summary": "Hot-rolled steel coils, cutting & bending",
                    "submitted_at": NOW - timedelta(days=60), "due_date": NOW - timedelta(days=30),
                    "matched": True, "mismatch_type": "late_submission",
                    "mismatch_delta": Decimal("0"), "reconciled": False, "reconciled_at": None
                },
                {
                    "id": uuid.UUID("60000000-0000-0000-0000-000000000005"),
                    "po_id": po_data[6]["id"], "vendor_id": STEELPRO_ID,
                    "amount": Decimal("3100000"), "po_value": Decimal("3100000"),
                    "payment_terms": "Net-30", "line_item_summary": "TMT bars, structural channels, angle iron",
                    "submitted_at": NOW - timedelta(days=45), "due_date": NOW - timedelta(days=15),
                    "matched": True, "mismatch_type": "late_submission",
                    "mismatch_delta": Decimal("0"), "reconciled": False, "reconciled_at": None
                },
            ]
            for inv in invoices:
                await session.execute(text("""
                    INSERT INTO invoices (id, po_id, vendor_id, amount, po_value, payment_terms,
                        line_item_summary, submitted_at, due_date, matched, mismatch_type,
                        mismatch_delta, reconciled, reconciled_at)
                    VALUES (:id, :po_id, :vendor_id, :amount, :po_value, :payment_terms,
                        :line_item_summary, :submitted_at, :due_date, :matched, :mismatch_type,
                        :mismatch_delta, :reconciled, :reconciled_at)
                    ON CONFLICT (id) DO UPDATE SET
                        reconciled = EXCLUDED.reconciled,
                        reconciled_at = EXCLUDED.reconciled_at,
                        matched = EXCLUDED.matched,
                        mismatch_type = EXCLUDED.mismatch_type,
                        mismatch_delta = EXCLUDED.mismatch_delta
                """), inv)
            print(f"✅ Invoices seeded ({len(invoices)})")


            # ─── Risk Signals (from HIGH risk clauses) ───
            risk_signal_counter = 0
            for cl in clauses:
                if cl["risk_tier"] in ("high", "medium"):
                    risk_signal_counter += 1
                    rs_id = uuid.UUID(f"70000000-0000-0000-0000-{risk_signal_counter:012d}")
                    # Determine vendor from contract
                    if cl["contract_id"] == CONTRACT_HIGH_ID:
                        vid = BUILDCORP_ID
                    elif cl["contract_id"] == CONTRACT_MED_ID:
                        vid = STEELPRO_ID
                    else:
                        vid = TECHVENTURES_ID

                    severity = "high" if cl["risk_tier"] == "high" else "medium"
                    await session.execute(text("""
                        INSERT INTO risk_signals (id, source_type, clause_id, vendor_id, contract_id,
                            signal_type, severity, description, created_at)
                        VALUES (:id, 'clause', :clause_id, :vendor_id, :contract_id,
                            :signal_type, :severity, :description, :created_at)
                        ON CONFLICT (id) DO NOTHING
                    """), {
                        "id": rs_id, "clause_id": cl["id"], "vendor_id": vid,
                        "contract_id": cl["contract_id"],
                        "signal_type": f"{cl['category']}_risk",
                        "severity": severity,
                        "description": cl["explanation"],
                        "created_at": NOW
                    })

            # Invoice-sourced risk signals
            for inv in invoices:
                if inv["mismatch_type"]:
                    risk_signal_counter += 1
                    rs_id = uuid.UUID(f"70000000-0000-0000-0000-{risk_signal_counter:012d}")
                    await session.execute(text("""
                        INSERT INTO risk_signals (id, source_type, invoice_id, vendor_id,
                            signal_type, severity, description, created_at)
                        VALUES (:id, 'invoice', :invoice_id, :vendor_id,
                            :signal_type, :severity, :description, :created_at)
                        ON CONFLICT (id) DO NOTHING
                    """), {
                        "id": rs_id, "invoice_id": inv["id"], "vendor_id": inv["vendor_id"],
                        "signal_type": inv["mismatch_type"],
                        "severity": "high" if inv["mismatch_type"] == "amount_overage" else "medium",
                        "description": f"Invoice mismatch: {inv['mismatch_type']} (delta: ₹{inv['mismatch_delta']:,.0f})",
                        "created_at": NOW
                    })

            print(f"✅ Risk signals seeded ({risk_signal_counter})")

        print("\n🎉 Database seeding complete!")
        print(f"   Project: Metro Line Phase-2 Expansion")
        print(f"   Vendors: 5 | Contracts: 3 | POs: {len(po_data)} | Invoices: {len(invoices)}")
        print(f"   Clauses: {len(clauses)} | Risk Signals: {risk_signal_counter}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())
