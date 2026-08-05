"""
T-301 — Negotiation Sim Prompt Validation
============================================
Tests statement_extraction.py and contradiction_check.py live against
Gemini, using the exact scripted line from the ticket's own AC
("we agreed to 30 days") against the REAL clause 4.2 text from the T-106
BuildCorp contract (pulled from data/ground_truth/planted_risks.json, not
retyped) -- this is the actual clause the whole negotiation-sim demo
narrative is built around.

No DB in this dev environment, so the similarity-search step (T-114) isn't
exercised here -- this test feeds the known-correct clause directly to
isolate and validate the two LLM reasoning steps, same limitation/approach
as every other DB-adjacent ticket this session (T-203, T-212, T-302).

Usage:
    python scripts/test_negotiation_engine.py
"""

import asyncio
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.engines.negotiation_engine import check_contradiction, extract_claims  # noqa: E402

# Real clause 4.2, BuildCorp_Structural_Contract_2026.pdf (T-106) --
# pulled from data/ground_truth/planted_risks.json.
REAL_CLAUSE_SECTION = "4.2"
REAL_CLAUSE_TEXT = (
    "Payment of undisputed invoice amounts shall be due within fifteen (15) calendar days "
    "of the Client's written acceptance of the corresponding delivery milestone."
)

# The ticket's own AC scripted line (docs/02_ticket_breakdown.md T-301 AC).
SCRIPTED_TRANSCRIPT = "Just to confirm our arrangement -- we agreed to 30 days for payment, correct?"

# A second transcript that should NOT trigger a contradiction, to check the
# precision side (false positives are the worse failure mode here).
NON_CONTRADICTING_TRANSCRIPT = "Just to confirm, delivery within 15 calendar days of the milestone, correct?"


async def main():
    print("=" * 78)
    print("STEP 1: Statement Extraction")
    print("=" * 78)
    claims = await extract_claims(SCRIPTED_TRANSCRIPT)
    print(f"Transcript: \"{SCRIPTED_TRANSCRIPT}\"")
    print(f"Extracted claims: {json.dumps(claims, indent=2)}")

    if not claims:
        print("\n[FAIL] No claims extracted -- cannot proceed to contradiction check")
        return

    print("\n" + "=" * 78)
    print("STEP 2: Contradiction Check (against REAL clause 4.2)")
    print("=" * 78)
    claim = claims[0]
    result = await check_contradiction(claim["claim_text"], REAL_CLAUSE_SECTION, REAL_CLAUSE_TEXT)
    print(f"Claim: \"{claim['claim_text']}\"")
    print(f"Clause {REAL_CLAUSE_SECTION}: \"{REAL_CLAUSE_TEXT}\"")
    print(f"Result: {json.dumps(result, indent=2)}")

    ac_pass = result["contradiction"] is True
    print(f"\n[{'PASS' if ac_pass else 'FAIL'}] T-301 AC: scripted '30 days' claim vs real "
          f"'15 days' clause -> contradiction detected")

    print("\n" + "=" * 78)
    print("STEP 3: Precision check (should NOT contradict)")
    print("=" * 78)
    claims2 = await extract_claims(NON_CONTRADICTING_TRANSCRIPT)
    print(f"Transcript: \"{NON_CONTRADICTING_TRANSCRIPT}\"")
    print(f"Extracted claims: {json.dumps(claims2, indent=2)}")
    if claims2:
        result2 = await check_contradiction(claims2[0]["claim_text"], REAL_CLAUSE_SECTION, REAL_CLAUSE_TEXT)
        print(f"Result: {json.dumps(result2, indent=2)}")
        no_false_positive = result2["contradiction"] is False
        print(f"\n[{'PASS' if no_false_positive else 'FAIL'}] No false positive on a "
              f"claim that actually matches the clause")
    else:
        print("(no claims extracted -- also acceptable, nothing to falsely flag)")


if __name__ == "__main__":
    asyncio.run(main())
