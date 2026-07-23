"""
T-110 — Clause Risk Prompt Validation
======================================
Standalone test harness for backend/app/prompts/clause_risk.py. Does NOT
touch the database or the live pipeline (T-104/T-105/T-111 aren't built
yet) — it calls Gemini (via Vertex AI) directly against the planted risks
in data/ground_truth/planted_risks.json (T-106) and checks:

1. Consistency — does the same clause get the same risk_tier across 3
   consecutive runs?
2. Accuracy — does the tier/category match what was planted?

Usage:
    python scripts/test_clause_risk_prompts.py [--limit N] [--contains TEXT]

    --contains filters test cases to those whose "contract§clause_number"
    label contains TEXT (case-insensitive) — use this for targeted re-checks
    of one or two clauses instead of burning a full-suite run.

Requires GOOGLE_APPLICATION_CREDENTIALS pointing at a valid service account
JSON (see credentials/gcp_service_account.json, gitignored, distributed by
Hiruthik per T-122) and GOOGLE_CLOUD_PROJECT set.
"""

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.prompts.clause_risk import (  # noqa: E402
    MODEL_NAME,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    InvalidClauseRiskOutput,
    build_clause_risk_prompt,
    validate_response,
)

MANIFEST_PATH = ROOT / "data" / "ground_truth" / "planted_risks.json"
RUNS_PER_CLAUSE = 3


def load_test_cases(limit: int | None, contains: str | None) -> list[dict]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = []
    for contract in manifest["contracts"]:
        for risk in contract["planted_risks"]:
            cases.append({
                "contract": contract["filename"],
                "clause_number": risk["clause_number"],
                "page": risk["source_page"],
                "clause_text": risk["planted_text"],
                "expected_category": risk["category"],
                "expected_tier": risk["expected_tier"],
            })
    if contains:
        needle = contains.lower()
        cases = [c for c in cases if needle in f"{c['contract']}§{c['clause_number']}".lower()]
    if limit:
        cases = cases[:limit]
    return cases


def get_client():
    from google import genai

    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "meridian-hackathon-2026")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    return genai.Client(vertexai=True, project=project, location=location)


def classify(client, case: dict) -> dict:
    from google.genai import types

    prompt = build_clause_risk_prompt(
        case["clause_text"], section_number=case["clause_number"], page=case["page"]
    )
    response = client.models.generate_content(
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None,
                         help="Only test the first N planted-risk clauses")
    parser.add_argument("--contains", type=str, default=None,
                         help="Only test clauses whose 'contract§clause_number' label "
                              "contains this substring (case-insensitive)")
    args = parser.parse_args()

    cases = load_test_cases(args.limit, args.contains)
    print(f"Loaded {len(cases)} planted-risk test clauses from {MANIFEST_PATH.relative_to(ROOT)}")
    print(f"Running {RUNS_PER_CLAUSE}x each against {MODEL_NAME} via Vertex AI...\n")

    client = get_client()

    tier_correct = 0
    category_correct = 0
    consistent = 0
    errors = 0
    failures = []

    for i, case in enumerate(cases, 1):
        label = f"{case['contract']} §{case['clause_number']}"
        tiers, categories, confidences = [], [], []
        for run in range(RUNS_PER_CLAUSE):
            try:
                result = classify(client, case)
                tiers.append(result["risk_tier"])
                categories.append(result["category"])
                confidences.append(result["confidence"])
            except (InvalidClauseRiskOutput, json.JSONDecodeError, Exception) as e:
                errors += 1
                print(f"[{i}/{len(cases)}] {label} — run {run + 1} ERROR: {e}")

        if not tiers:
            failures.append((label, "all runs errored"))
            continue

        tier_mode, tier_count = Counter(tiers).most_common(1)[0]
        cat_mode, _ = Counter(categories).most_common(1)[0]
        is_consistent = tier_count == len(tiers)
        tier_ok = tier_mode == case["expected_tier"]
        cat_ok = cat_mode == case["expected_category"]
        flagged_low_conf = any(c == "low" for c in confidences)

        consistent += int(is_consistent)
        tier_correct += int(tier_ok)
        category_correct += int(cat_ok)

        status = "OK" if (tier_ok and cat_ok and is_consistent) else "REVIEW"
        conf_note = ""
        if not is_consistent:
            conf_note = f"  confidences={confidences}  " + \
                ("(low-conf flagged: good)" if flagged_low_conf else "(NEVER flagged low — check)")
        print(f"[{i}/{len(cases)}] {label} [{status}]  "
              f"expected={case['expected_category']}/{case['expected_tier']}  "
              f"got={cat_mode}/{tier_mode} (tiers={tiers})  "
              f"{'consistent' if is_consistent else 'INCONSISTENT'}{conf_note}")
        if not (tier_ok and cat_ok and is_consistent):
            failures.append((label, f"expected {case['expected_category']}/{case['expected_tier']}, "
                                     f"got {cat_mode}/{tier_mode}, tiers={tiers}, "
                                     f"confidences={confidences}"))

    n = len(cases)
    print("\n" + "=" * 70)
    print(f"Category accuracy:   {category_correct}/{n} ({100 * category_correct / n:.0f}%)")
    print(f"Tier accuracy:       {tier_correct}/{n} ({100 * tier_correct / n:.0f}%)")
    print(f"Consistency (3/3):   {consistent}/{n} ({100 * consistent / n:.0f}%)")
    print(f"API/parse errors:    {errors}")
    if failures:
        print(f"\n{len(failures)} clause(s) need review:")
        for label, reason in failures:
            print(f"  - {label}: {reason}")
    print("=" * 70)


if __name__ == "__main__":
    main()
