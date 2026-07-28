"""
T-203 — Vendor Scoring Prompt Validation
==========================================
Standalone test harness, same spirit as scripts/test_clause_risk_prompts.py.
No Postgres available in dev — this tests the prompt-building + Gemini call +
validation path directly against the ACTUAL vendor_history values Hiruthik's
seed script (T-116) writes to the DB (hardcoded here as fixtures, not read
from a live connection), plus an offline check of the local_preference rule
against all 5 real seeded vendor addresses.

Usage:
    python scripts/test_vendor_scoring_prompts.py
"""

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from google.genai import types  # noqa: E402

from app.engines.vendor_engine import compute_local_preference  # noqa: E402
from app.prompts.vendor_scoring import (  # noqa: E402
    LLM_CRITERIA,
    MODEL_NAME,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    build_vendor_score_prompt,
    validate_response,
)
from app.utils.llm_client import get_genai_client  # noqa: E402

# Mirrors scripts/seed_database.py exactly (vendor_history rows + registration addresses)
VENDOR_FIXTURES = [
    {"name": "BuildCorp Industries",
     "address": "45 Industrial Estate, Sector 12, Gurgaon, Haryana 122001",
     "history": {"late_delivery_rate": 0.32, "dispute_count": 7,
                 "avg_order_value": 4500000, "price_volatility_index": 0.18, "category": "structural"},
     "flagged_clauses": [
         {"clause_id": "40000000-0000-0000-0001-000000000001", "category": "liability",
          "risk_tier": "high", "explanation": "Uncapped liability clause — no monetary ceiling."},
         {"clause_id": "40000000-0000-0000-0001-000000000002", "category": "termination",
          "risk_tier": "high", "explanation": "One-sided auto-renewal, contractor cannot exit."},
     ]},
    {"name": "SteelPro Solutions",
     "address": "Plot 78, MIDC Ranjangaon, Pune, Maharashtra 412220",
     "history": {"late_delivery_rate": 0.12, "dispute_count": 2,
                 "avg_order_value": 2800000, "price_volatility_index": 0.09, "category": "steel_supply"},
     "flagged_clauses": []},
    {"name": "TechVentures Engineering",
     "address": "12/A Knowledge Park, Noida, UP 201309",
     "history": {"late_delivery_rate": 0.05, "dispute_count": 0,
                 "avg_order_value": 1500000, "price_volatility_index": 0.04, "category": "electrical"},
     "flagged_clauses": []},
    {"name": "ConcreteWorks Ltd",
     "address": "Survey No 234, Hosur Road, Bangalore, Karnataka 560100",
     "history": {"late_delivery_rate": 0.08, "dispute_count": 1,
                 "avg_order_value": 3200000, "price_volatility_index": 0.07, "category": "concrete"},
     "flagged_clauses": []},
    {"name": "ElectraPower Systems",
     "address": "B-52 Okhla Industrial Area Phase-2, New Delhi 110020",
     "history": {"late_delivery_rate": 0.15, "dispute_count": 3,
                 "avg_order_value": 2100000, "price_volatility_index": 0.11, "category": "electrical"},
     "flagged_clauses": []},
]


def check_local_preference():
    print("=" * 70)
    print("OFFLINE CHECK: compute_local_preference() against real seed addresses")
    print("=" * 70)
    expected_local = {"BuildCorp Industries": True, "SteelPro Solutions": False,
                       "TechVentures Engineering": True, "ConcreteWorks Ltd": False,
                       "ElectraPower Systems": True}
    all_ok = True
    for v in VENDOR_FIXTURES:
        vendor = SimpleNamespace(registration_address=v["address"])
        score, reasoning = compute_local_preference(vendor)
        is_local = score == 2.0
        ok = is_local == expected_local[v["name"]]
        all_ok &= ok
        print(f"  [{'OK' if ok else 'FAIL'}] {v['name']:<28} score={score}  {reasoning}")
    print(f"\nAll local_preference checks passed: {all_ok}\n")


def build_data_block(criterion: str, vendor: dict) -> str:
    h = vendor["history"]
    if criterion == "contract_terms":
        return f"flagged_clauses={json.dumps(vendor['flagged_clauses'])}"
    if criterion == "past_performance":
        return (f"late_delivery_rate={h['late_delivery_rate']}, dispute_count={h['dispute_count']}, "
                f"category={h['category']}")
    if criterion == "price_competitiveness":
        return f"price_volatility_index={h['price_volatility_index']}, avg_order_value={h['avg_order_value']}"
    if criterion == "financial_stability":
        return (f"avg_order_value={h['avg_order_value']}, dispute_count={h['dispute_count']}, "
                f"late_delivery_rate={h['late_delivery_rate']}")
    raise ValueError(criterion)


async def grade(client, vendor: dict, criterion: str) -> dict:
    prompt = build_vendor_score_prompt(vendor["name"], criterion, build_data_block(criterion, vendor))
    response = await client.aio.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=RESPONSE_SCHEMA,
            temperature=0.1,
        ),
    )
    data = json.loads(response.text)
    validate_response(data)
    return data


async def main():
    check_local_preference()

    print("=" * 70)
    print(f"LIVE CHECK: {len(VENDOR_FIXTURES)} vendors x {len(LLM_CRITERIA)} criteria "
          f"against {MODEL_NAME} via Vertex AI (single pass, no repeats)")
    print("=" * 70)
    client = get_genai_client()

    for vendor in VENDOR_FIXTURES:
        print(f"\n{vendor['name']}:")
        for criterion in LLM_CRITERIA:
            try:
                data = await grade(client, vendor, criterion)
                cite = f" cite={data['cited_clause_id'][:8]}..." if data.get("cited_clause_id") else ""
                print(f"  {criterion:<24} score={data['score']}  conf={data['confidence']:<6}{cite}")
                print(f"    -> {data['reasoning']}")
            except Exception as e:
                print(f"  {criterion:<24} ERROR: {e}")

    print("\n" + "=" * 70)
    print("Expect: BuildCorp low across the board (bad history + 2 high-risk clauses cited),")
    print("TechVentures high across the board, SteelPro/ConcreteWorks/ElectraPower in between.")
    print("financial_stability confidence should read 'low' throughout (proxy data, by design).")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
