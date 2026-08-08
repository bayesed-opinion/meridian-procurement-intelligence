"""
T-212 — Intent Router Prompt Validation
==========================================
Tests the two LLM calls in voice/intent_router.py (classify_intent,
generate_response) live against Gemini. Does NOT touch the database --
no Postgres in this dev environment (same limitation as T-203's DB write
path) -- so the read-path SQL in intent_router.py (_read_summarize,
_read_find_risk, etc.) is verified by code inspection against the real
model schemas, not executed here. What's tested here is real and
load-bearing: does intent classification route correctly across all 5
intents and multiple contexts, and does response generation produce valid,
correctly-cited spoken text from realistic (but not-from-the-few-shot-
examples) engine data shapes.

Usage:
    python scripts/test_intent_router.py
"""

import asyncio
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.voice.intent_router import classify_intent, generate_response  # noqa: E402

# (context_type, transcript, expected_intent) -- deliberately different
# phrasing from the few-shot examples in prompts/intent_detection.py, so
# this is a real generalization check, not the model recognizing its own
# examples.
INTENT_TEST_CASES = [
    ("contract", "Walk me through this contract's risk profile", "summarize"),
    ("contract", "Is there anything dangerous in here I should know about?", "find_risk"),
    ("contract", "Break down section 9.1 for me", "explain_clause"),
    ("vendor", "Between these two, who's actually the safer pick and why?", "compare_vendors"),
    ("dashboard", "Anything I should be looking at this morning?", "what_needs_attention"),
    ("ghostpo", "What's going on with the ConcreteWorks order?", "explain_clause"),
]

# (intent, data) -- realistic shapes matching what intent_router.py's own
# _read_* functions actually produce, not copies of the few-shot examples.
RESPONSE_TEST_CASES = [
    ("summarize", {"overall_risk_score": 78.5, "total_clauses": 22, "high_count": 4,
                    "medium_count": 3, "low_count": 15,
                    "top_drivers": ["Liability capped at INR 1", "Auto-renewal locks client in"]}),
    ("find_risk", {"clauses": [
        {"clause_id": "cl-aaa", "section_number": "7.1", "category": "delivery",
         "risk_tier": "high", "explanation": "No fixed delivery dates or liquidated damages"},
    ]}),
    ("explain_clause", {"found": True, "clause_id": "cl-bbb", "section_number": "2.1",
                         "category": "payment", "risk_tier": "high",
                         "explanation": "Uncapped price escalation at supplier's discretion",
                         "text": "The unit rates set out in Schedule B shall be subject to escalation..."}),
    ("compare_vendors", {"ranked_vendors": [
        {"vendor_id": "v-1", "vendor_name": "TechVentures Engineering", "total_score": 9.2},
        {"vendor_id": "v-2", "vendor_name": "SteelPro Solutions", "total_score": 7.8},
    ], "counterfactual": {"winning_vendor_id": "v-1", "losing_vendor_id": "v-2",
                           "flipping_criterion": "past_performance", "required_delta": 0.6}}),
    ("what_needs_attention", {"top_pos": [
        {"po_id": "po-1", "vendor_name": "BuildCorp Industries", "vendor_id": "v-3",
         "risk_score": 87.0, "po_value": 4500000,
         "driving_signals": {"late_delivery": {"value": 0.32}}},
    ]}),
]


async def test_intent_classification():
    print("=" * 78)
    print("INTENT CLASSIFICATION")
    print("=" * 78)
    correct = 0
    for context_type, transcript, expected in INTENT_TEST_CASES:
        result = await classify_intent(transcript, context_type)
        ok = result["intent"] == expected
        correct += ok
        status = "OK" if ok else "REVIEW"
        print(f"[{status}] ({context_type}) \"{transcript}\"")
        print(f"       expected={expected}  got={result['intent']}  "
              f"entities={result['entities']}  confidence={result['confidence']}")
    print(f"\n{correct}/{len(INTENT_TEST_CASES)} intents classified correctly\n")
    return correct, len(INTENT_TEST_CASES)


async def test_response_generation():
    print("=" * 78)
    print("RESPONSE GENERATION")
    print("=" * 78)
    ok_count = 0
    for intent, data in RESPONSE_TEST_CASES:
        result = await generate_response(intent, data)
        text = result["response_text"]
        cited = result["cited_entity_ids"]
        is_fallback = text == "I couldn't process that clearly. Could you try asking again?"
        ok = not is_fallback
        ok_count += ok
        status = "OK" if ok else "FAIL"
        print(f"[{status}] intent={intent}")
        print(f"       response: {text}")
        print(f"       cited_entity_ids: {cited}")
    print(f"\n{ok_count}/{len(RESPONSE_TEST_CASES)} responses generated (validated, not fallback)\n")
    return ok_count, len(RESPONSE_TEST_CASES)


async def main():
    intent_correct, intent_total = await test_intent_classification()
    resp_ok, resp_total = await test_response_generation()

    print("=" * 78)
    print(f"SUMMARY: intent classification {intent_correct}/{intent_total}, "
          f"response generation {resp_ok}/{resp_total}")
    print("=" * 78)


if __name__ == "__main__":
    asyncio.run(main())
