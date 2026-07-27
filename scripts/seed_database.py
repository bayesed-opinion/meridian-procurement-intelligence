"""T-116: Hardcoded Seed Script (Day 1 Contingency).

Bypasses the live extraction/segmentation/LLM-scoring pipeline (T-104/T-105/
T-111/T-112/T-113) entirely and writes its end state -- pre-scored contracts,
clauses, and risk_signals -- straight into Postgres, plus the already-generated
Ghost PO / invoice datasets (T-107/T-119). This is what lets Prashant's and
Antareep's engines be built and tested before the real pipeline exists.

Idempotent: every insert is `ON CONFLICT (id) DO UPDATE`, keyed on deterministic
UUID5 ids (same NAMESPACE convention as data/synthetic/common.py and
app/constants.py) -- re-running this script never duplicates rows.

Usage: python scripts/seed_database.py
"""

import asyncio
import json
import sys
import uuid
from datetime import date, datetime
from pathlib import Path

# So `from app...` imports resolve regardless of the cwd this is invoked from.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sqlalchemy.dialects.postgresql import insert as pg_insert  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.database import AsyncSessionLocal  # noqa: E402
from app.models.clause import Clause  # noqa: E402
from app.models.contract import Contract  # noqa: E402
from app.models.invoice import Invoice  # noqa: E402
from app.models.project import Project  # noqa: E402
from app.models.purchase_order import PurchaseOrder  # noqa: E402
from app.models.risk_signal import RiskSignal  # noqa: E402
from app.models.vendor import Vendor  # noqa: E402
from app.models.vendor_history import VendorHistory  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERATED_DIR = REPO_ROOT / "data" / "generated"

# Same NAMESPACE as data/synthetic/common.py and app/constants.py -- must stay
# identical so ids generated here match ids already embedded in the generated
# JSON files (vendors.json, purchase_orders.json, ...).
NAMESPACE = uuid.UUID("6f6d6572-6964-6961-6e00-000000000001")
DEMO_PROJECT_ID = uuid.uuid5(NAMESPACE, "meridian-demo-project")
DEMO_ORG_ID = uuid.uuid5(NAMESPACE, "meridian-demo-org")


def stable_id(*parts: str) -> uuid.UUID:
    """Deterministic UUID5 for hand-authored seed entities (contracts, clauses,
    risk_signals) that don't come from a data/generated/*.json file.
    """
    return uuid.uuid5(NAMESPACE, "|".join(parts))


def load_json(filename: str) -> list[dict]:
    with open(GENERATED_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


async def upsert_all(db: AsyncSession, model, rows: list[dict]) -> None:
    """Generic ON CONFLICT (id) DO UPDATE for a list of already-shaped row dicts."""
    if not rows:
        return
    stmt = pg_insert(model).values(rows)
    update_cols = {c.name: stmt.excluded[c.name] for c in model.__table__.columns if c.name != "id"}
    stmt = stmt.on_conflict_do_update(index_elements=[model.id], set_=update_cols)
    await db.execute(stmt)


async def seed_project(db: AsyncSession) -> None:
    stmt = pg_insert(Project).values(
        id=DEMO_PROJECT_ID,
        name="Meridian Demo Project",
        org_id=DEMO_ORG_ID,
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=[Project.id],
        set_={"name": stmt.excluded.name, "org_id": stmt.excluded.org_id},
    )
    await db.execute(stmt)


async def seed_vendors(db: AsyncSession) -> int:
    rows = load_json("vendors.json")
    for r in rows:
        r["id"] = uuid.UUID(r["id"])
    await upsert_all(db, Vendor, rows)
    return len(rows)


async def seed_vendor_history(db: AsyncSession) -> int:
    rows = load_json("vendor_history.json")
    for r in rows:
        r["id"] = uuid.UUID(r["id"])
        r["vendor_id"] = uuid.UUID(r["vendor_id"])
        # narrative is generator-only metadata, no column on this model.
        r.pop("narrative", None)
    await upsert_all(db, VendorHistory, rows)
    return len(rows)


async def seed_purchase_orders(db: AsyncSession) -> int:
    rows = load_json("purchase_orders.json")
    for r in rows:
        r["id"] = uuid.UUID(r["id"])
        r["project_id"] = uuid.UUID(r["project_id"])
        r["vendor_id"] = uuid.UUID(r["vendor_id"])
        r["order_date"] = date.fromisoformat(r["order_date"])
        r["expected_delivery_date"] = date.fromisoformat(r["expected_delivery_date"])
        # po_number / narrative are dataset-generator metadata with no column
        # in the purchase_orders model (Hiruthik-owned schema) -- drop them
        # rather than silently erroring on an unknown column.
        r.pop("po_number", None)
        r.pop("narrative", None)
    await upsert_all(db, PurchaseOrder, rows)
    return len(rows)


# T-121 fold-in: the demo-scripted anomalous invoices from docs/11_datasets.md
# section 4 -- 3 BuildCorp overage (>15%), 2 SteelPro late (>30 days) -- get
# pre-reconciled here so the Ghost PO engine sees invoice signals before the
# live T-120 reconciliation engine exists.
OVERAGE_INVOICES = {"INV-214", "INV-218", "INV-221"}
LATE_INVOICES = {"INV-189", "INV-195"}


async def seed_invoices(db: AsyncSession) -> tuple[int, int]:
    rows = load_json("invoices.json")
    risk_signal_rows = []

    for r in rows:
        invoice_number = r.pop("invoice_number")
        expected_delivery_date = date.fromisoformat(r.pop("expected_delivery_date"))
        r["id"] = uuid.UUID(r["id"])
        r["po_id"] = uuid.UUID(r["po_id"])
        r["vendor_id"] = uuid.UUID(r["vendor_id"])
        submitted_at = datetime.fromisoformat(r["submitted_at"])
        r["submitted_at"] = submitted_at

        r.setdefault("mismatch_type", None)
        r.setdefault("mismatch_delta", None)
        r.setdefault("reconciled_at", None)

        if invoice_number in OVERAGE_INVOICES:
            delta = (r["amount"] - r["po_value"]) / r["po_value"]
            r["mismatch_type"] = "overage"
            r["mismatch_delta"] = round(delta, 4)
            r["reconciled"] = True
            r["reconciled_at"] = submitted_at
            severity = "high" if delta >= 0.20 else "medium"
            description = (
                f"{invoice_number}: amount {r['amount']} is {delta:.0%} above "
                f"PO value {r['po_value']} (>15% overage threshold)."
            )
            risk_signal_rows.append(
                {
                    "id": stable_id("risk_signal", "invoice", invoice_number),
                    "source_type": "invoice",
                    "po_id": r["po_id"],
                    "vendor_id": r["vendor_id"],
                    "invoice_id": r["id"],
                    "signal_type": "invoice_overage",
                    "severity": severity,
                    "description": description,
                }
            )
        elif invoice_number in LATE_INVOICES:
            days_late = (submitted_at.date() - expected_delivery_date).days
            r["mismatch_type"] = "late"
            r["mismatch_delta"] = float(days_late)
            r["reconciled"] = True
            r["reconciled_at"] = submitted_at
            severity = "high" if days_late > 40 else "medium"
            description = (
                f"{invoice_number}: submitted {days_late} days after expected "
                f"delivery date {expected_delivery_date.isoformat()} (>30 day threshold)."
            )
            risk_signal_rows.append(
                {
                    "id": stable_id("risk_signal", "invoice", invoice_number),
                    "source_type": "invoice",
                    "po_id": r["po_id"],
                    "vendor_id": r["vendor_id"],
                    "invoice_id": r["id"],
                    "signal_type": "invoice_late_submission",
                    "severity": severity,
                    "description": description,
                }
            )

    await upsert_all(db, Invoice, rows)
    await upsert_all(db, RiskSignal, risk_signal_rows)
    return len(rows), len(risk_signal_rows)


# T-116 core scope: 4 pre-segmented, pre-scored contracts bypassing the live
# extraction/segmentation/LLM-scoring pipeline entirely, matching
# docs/11_datasets.md section 1 exactly (same sections, categories, planted
# risks, tiers, target overall scores). Text is hand-authored (plausible legal
# language for the planted risk), not extracted from a real PDF -- T-106
# (Antareep's sample contract PDFs) doesn't exist yet, and this data only
# needs to exist long enough for other engines to query it.
#
# embedding_vector is left NULL: computing it means a live Gemini embeddings
# API call, which this bypass path deliberately avoids (no network/API-key
# dependency for seed data). Vector search over these clauses won't work
# until the real T-114 pipeline (or a future re-seed) embeds them.
SEED_CONTRACTS = [
    {
        "key": "buildcorp_agreement",
        "filename": "BuildCorp_Vendor_Agreement.pdf",
        "vendor": "BuildCorp",
        "overall_risk_score": 72,
        "clauses": [
            {
                "section": "4.2", "page": 2, "category": "liability", "risk_tier": "high",
                "text": "4.2 Liability. The Contractor shall be liable for all damages, losses, "
                        "and costs arising from defects in workmanship or materials, without "
                        "limitation as to amount or duration, for the full term of this Agreement "
                        "and thereafter.",
                "explanation": "No liability cap is specified -- the Contractor's exposure for "
                        "defects is unlimited in both amount and time, a significant deviation "
                        "from standard limitation-of-liability practice (typically capped at "
                        "contract value).",
                "severity": "critical",
            },
            {
                "section": "5.1", "page": 3, "category": "payment_terms", "risk_tier": "medium",
                "text": "5.1 Payment Terms. Buyer shall remit payment to Contractor within fifteen "
                        "(15) calendar days of receipt of a compliant invoice.",
                "explanation": "Net-15 is an aggressive payment window relative to the Net-30/"
                        "Net-45 standard used elsewhere in this portfolio, tightening Buyer's "
                        "cash-flow runway.",
                "severity": "medium",
            },
            {
                "section": "6.3", "page": 3, "category": "delivery_obligations", "risk_tier": "high",
                "text": "6.3 Delivery. Contractor shall deliver all goods and complete all works "
                        "in a timely manner as agreed between the parties.",
                "explanation": "\"Timely manner as agreed\" sets no enforceable date, milestone, "
                        "or penalty -- a vague delivery obligation that leaves scheduling "
                        "effectively at the Contractor's discretion.",
                "severity": "high",
            },
            {
                "section": "7.1", "page": 4, "category": "termination", "risk_tier": "high",
                "text": "7.1 Termination. [No termination provisions are specified in this "
                        "Agreement.]",
                "explanation": "The Agreement contains no termination-for-cause, termination-"
                        "for-convenience, or notice-period clause -- Buyer has no contractual "
                        "exit path short of full breach litigation.",
                "severity": "critical",
            },
            {
                "section": "8.1", "page": 4, "category": "force_majeure", "risk_tier": "low",
                "text": "8.1 Force Majeure. Neither party shall be liable for delay or failure to "
                        "perform due to causes beyond its reasonable control, including acts of "
                        "God, war, or governmental action, provided the affected party gives "
                        "prompt written notice.",
                "explanation": "Standard, mutual force majeure language with a notice "
                        "requirement -- no planted risk.",
                "severity": None,
            },
            {
                "section": "9.2", "page": 5, "category": "ip_confidentiality", "risk_tier": "low",
                "text": "9.2 Confidentiality. Each party shall hold the other's confidential "
                        "information in strict confidence and shall not disclose it to any third "
                        "party without prior written consent, for a period of three (3) years "
                        "following termination.",
                "explanation": "Standard mutual NDA terms with a defined survival period -- no "
                        "planted risk.",
                "severity": None,
            },
            {
                "section": "10.1", "page": 5, "category": "delivery_obligations", "risk_tier": "medium",
                "text": "10.1 Warranty. Contractor warrants that all work shall be free from "
                        "defects in materials and workmanship for a period of six (6) months from "
                        "the date of completion.",
                "explanation": "A 6-month warranty period is shorter than the 12-month industry "
                        "standard for construction work, narrowing Buyer's window to discover and "
                        "claim for latent defects.",
                "severity": "medium",
            },
        ],
    },
    {
        "key": "steelpro_supply_contract",
        "filename": "SteelPro_Supply_Contract.pdf",
        "vendor": "SteelPro",
        "overall_risk_score": 28,
        "clauses": [
            {
                "section": "3.1", "page": 1, "category": "liability", "risk_tier": "low",
                "text": "3.1 Liability. Contractor's aggregate liability under this Agreement "
                        "shall not exceed two (2) times the total contract value.",
                "explanation": "Liability is capped at 2x contract value -- standard, bounded "
                        "exposure. No planted risk.",
                "severity": None,
            },
            {
                "section": "4.2", "page": 2, "category": "payment_terms", "risk_tier": "low",
                "text": "4.2 Payment Terms. Buyer shall remit payment within thirty (30) calendar "
                        "days of receipt of a compliant invoice.",
                "explanation": "Net-30 is the market-standard payment window -- no planted risk.",
                "severity": None,
            },
            {
                "section": "5.1", "page": 2, "category": "delivery_obligations", "risk_tier": "low",
                "text": "5.1 Delivery. Contractor shall deliver all goods on the specific dates "
                        "set out in Schedule A. Late delivery beyond five (5) business days of "
                        "the scheduled date shall incur a penalty of 0.5% of order value per day.",
                "explanation": "Specific dates with an enforceable late-delivery penalty -- no "
                        "planted risk.",
                "severity": None,
            },
            {
                "section": "6.1", "page": 3, "category": "payment_terms", "risk_tier": "high",
                "text": "6.1 Price Escalation. Contractor may adjust unit prices at any time upon "
                        "thirty (30) days' written notice, at Contractor's sole discretion, to "
                        "reflect increases in raw material costs, without any cap on the "
                        "magnitude of adjustment.",
                "explanation": "The escalation clause is uncapped and entirely at Contractor's "
                        "discretion -- Buyer has no ceiling on price exposure over the life of the "
                        "contract, unlike a standard indexed/capped escalation formula.",
                "severity": "high",
            },
            {
                "section": "7.1", "page": 3, "category": "delivery_obligations", "risk_tier": "low",
                "text": "7.1 Warranty. Contractor warrants that all steel products shall be free "
                        "from defects in materials and workmanship for a period of twelve (12) "
                        "months from delivery.",
                "explanation": "Standard 12-month warranty period -- no planted risk.",
                "severity": None,
            },
        ],
    },
    {
        "key": "conmat_materials_agreement",
        "filename": "ConMat_Materials_Agreement.pdf",
        "vendor": "ConMat",
        "overall_risk_score": 12,
        "clauses": [
            {
                "section": "3.1", "page": 1, "category": "liability", "risk_tier": "low",
                "text": "3.1 Liability. Contractor's aggregate liability under this Agreement "
                        "shall not exceed the total contract value.",
                "explanation": "Standard liability cap at contract value -- no planted risk.",
                "severity": None,
            },
            {
                "section": "4.1", "page": 1, "category": "payment_terms", "risk_tier": "low",
                "text": "4.1 Payment Terms. Buyer shall remit payment within thirty (30) calendar "
                        "days of receipt of a compliant invoice.",
                "explanation": "Net-30 is the market-standard payment window -- no planted risk.",
                "severity": None,
            },
            {
                "section": "5.1", "page": 2, "category": "delivery_obligations", "risk_tier": "low",
                "text": "5.1 Delivery. Contractor shall deliver all materials on the specific "
                        "dates set out in Schedule A, with confirmed quantities per delivery.",
                "explanation": "Specific, enforceable delivery dates -- no planted risk.",
                "severity": None,
            },
            {
                "section": "6.1", "page": 2, "category": "force_majeure", "risk_tier": "low",
                "text": "6.1 Force Majeure. Neither party shall be liable for delay or failure to "
                        "perform due to causes beyond its reasonable control, provided prompt "
                        "written notice is given.",
                "explanation": "Standard, mutual force majeure language -- no planted risk.",
                "severity": None,
            },
            {
                "section": "7.1", "page": 3, "category": "ip_confidentiality", "risk_tier": "low",
                "text": "7.1 Confidentiality. Each party shall hold the other's confidential "
                        "information in strict confidence for a period of two (2) years following "
                        "termination.",
                "explanation": "Standard mutual NDA terms -- no planted risk.",
                "severity": None,
            },
            {
                "section": "8.1", "page": 3, "category": "termination", "risk_tier": "low",
                "text": "8.1 Termination. Either party may terminate this Agreement for "
                        "convenience upon thirty (30) days' written notice.",
                "explanation": "Explicit, standard termination-for-convenience clause -- no "
                        "planted risk. (Contrast with BuildCorp's missing termination clause.)",
                "severity": None,
            },
        ],
    },
    {
        "key": "quickbuild_emergency_services",
        "filename": "QuickBuild_Emergency_Services.pdf",
        "vendor": "QuickBuild",
        "overall_risk_score": 35,
        "clauses": [
            {
                "section": "3.1", "page": 1, "category": "liability", "risk_tier": "medium",
                "text": "3.1 Liability. Contractor's aggregate liability shall not exceed the "
                        "total value of the specific work order giving rise to the claim.",
                "explanation": "Liability is capped per work order rather than per overall "
                        "contract value -- for emergency call-out services spanning many small "
                        "work orders, this materially limits recovery for cumulative or systemic "
                        "defects across orders.",
                "severity": "medium",
            },
            {
                "section": "4.2", "page": 2, "category": "payment_terms", "risk_tier": "medium",
                "text": "4.2 Payment. Buyer shall remit payment to Contractor within fifteen (15) "
                        "calendar days of delivery acceptance.",
                "explanation": "Negotiation-sim target clause: the binding term is 15 calendar "
                        "days from delivery acceptance. Any vendor claim of a longer window (e.g. "
                        "30 days) directly contradicts this section.",
                "severity": "medium",
            },
            {
                "section": "5.1", "page": 2, "category": "delivery_obligations", "risk_tier": "low",
                "text": "5.1 Service Levels. Contractor shall respond to emergency service "
                        "requests within four (4) hours and complete standard call-outs within "
                        "twenty-four (24) hours.",
                "explanation": "Specific, enforceable SLAs -- no planted risk.",
                "severity": None,
            },
            {
                "section": "6.1", "page": 3, "category": "termination", "risk_tier": "low",
                "text": "6.1 Termination. Either party may terminate this Agreement for "
                        "convenience upon fifteen (15) days' written notice.",
                "explanation": "Explicit, standard termination-for-convenience clause -- no "
                        "planted risk.",
                "severity": None,
            },
        ],
    },
]


async def seed_contracts(db: AsyncSession) -> tuple[int, int, int]:
    vendor_name_to_id = {v["name"]: uuid.UUID(v["id"]) for v in load_json("vendors.json")}

    contract_rows = []
    clause_rows = []
    risk_signal_rows = []

    for spec in SEED_CONTRACTS:
        contract_id = stable_id("contract", spec["key"])
        vendor_id = vendor_name_to_id[spec["vendor"]]

        flagged = [c for c in spec["clauses"] if c["risk_tier"] != "low"]
        top_drivers = [
            {"section": c["section"], "category": c["category"], "risk_tier": c["risk_tier"]}
            for c in sorted(flagged, key=lambda c: {"high": 0, "medium": 1}[c["risk_tier"]])[:3]
        ]

        contract_rows.append(
            {
                "id": contract_id,
                "project_id": DEMO_PROJECT_ID,
                "vendor_id": vendor_id,
                "filename": spec["filename"],
                "file_path": None,
                "status": "scored",
                "overall_risk_score": spec["overall_risk_score"],
                "top_drivers": top_drivers,
            }
        )

        for c in spec["clauses"]:
            clause_id = stable_id("clause", spec["key"], c["section"])
            clause_rows.append(
                {
                    "id": clause_id,
                    "contract_id": contract_id,
                    "section_number": c["section"],
                    "page": c["page"],
                    "text_content": c["text"],
                    "category": c["category"],
                    "risk_tier": c["risk_tier"],
                    "explanation": c["explanation"],
                    "confidence": "high",
                    "embedding_vector": None,
                    "llm_model_version": None,
                }
            )
            if c["severity"] is not None:
                risk_signal_rows.append(
                    {
                        "id": stable_id("risk_signal", "clause", spec["key"], c["section"]),
                        "source_type": "clause",
                        "clause_id": clause_id,
                        "contract_id": contract_id,
                        "vendor_id": vendor_id,
                        "signal_type": f"{c['category']}_{c['risk_tier']}",
                        "severity": c["severity"],
                        "description": c["explanation"],
                    }
                )

    await upsert_all(db, Contract, contract_rows)
    await upsert_all(db, Clause, clause_rows)
    await upsert_all(db, RiskSignal, risk_signal_rows)
    return len(contract_rows), len(clause_rows), len(risk_signal_rows)


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        await seed_project(db)
        n_vendors = await seed_vendors(db)
        n_history = await seed_vendor_history(db)
        n_pos = await seed_purchase_orders(db)
        n_invoices, n_invoice_signals = await seed_invoices(db)
        n_contracts, n_clauses, n_clause_signals = await seed_contracts(db)
        await db.commit()
    print(f"Seeded project {DEMO_PROJECT_ID}")
    print(f"Seeded {n_vendors} vendors, {n_history} vendor_history rows, {n_pos} purchase_orders")
    print(f"Seeded {n_invoices} invoices, {n_invoice_signals} invoice-sourced risk_signals (T-121)")
    print(f"Seeded {n_contracts} contracts, {n_clauses} clauses, {n_clause_signals} clause-sourced risk_signals")


if __name__ == "__main__":
    asyncio.run(seed())
