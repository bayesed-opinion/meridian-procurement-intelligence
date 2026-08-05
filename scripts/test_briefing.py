"""
T-302 — Briefing Prompt Validation
=====================================
Tests app.prompts.briefing live against Gemini using data shapes matching
exactly what app.engines.briefing_engine._top_pos_for_briefing() /
_compute_cards() actually produce (not the few-shot examples verbatim --
a real generalization check). No DB in this dev environment, so the SQL
in briefing_engine.py is verified by inspection, not executed here --
same limitation as T-203/T-212.

Usage:
    python scripts/test_briefing.py
"""

import asyncio
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import google.genai.types as genai_types  # noqa: E402

from app.prompts.briefing import (  # noqa: E402
    MODEL_NAME,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    build_briefing_prompt,
    validate_response,
)
from app.utils.llm_client import get_genai_client  # noqa: E402

TEST_CASES = [
    {"po_count": 2, "top_pos": [
        {"po_id": "50000000-...", "vendor_name": "BuildCorp Industries", "risk_score": 74,
         "top_signal": "Vendor historical late delivery rate is 32.0%"},
        {"po_id": "50000000-...", "vendor_name": "ElectraPower Systems", "risk_score": 58,
         "top_signal": "3 recorded commercial disputes"},
     ], "contracts_pending": 1, "vendor_decisions_pending": 0},
    {"po_count": 0, "top_pos": [], "contracts_pending": 0, "vendor_decisions_pending": 1},
]


async def main():
    client = get_genai_client()
    for i, data in enumerate(TEST_CASES, 1):
        prompt = build_briefing_prompt(json.dumps(data))
        response = await client.aio.models.generate_content(
            model=MODEL_NAME, contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT, response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA, temperature=0.2,
            ),
        )
        parsed = json.loads(response.text)
        try:
            validate_response(parsed)
            status = "OK"
        except Exception as e:
            status = f"FAIL: {e}"
        print(f"[{i}] [{status}] input po_count={data['po_count']}")
        print(f"    -> {parsed['briefing_text']}")


if __name__ == "__main__":
    asyncio.run(main())
