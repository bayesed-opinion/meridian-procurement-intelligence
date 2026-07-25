"""
Meridian — Vendor Scoring Prompts (T-203)
===========================================
Prompt content for LLM-graded vendor scoring criteria. Orchestration (calling
Gemini, writing to `vendor_scores`, retry/fallback) lives in
`backend/app/engines/vendor_engine.py` — this module builds the prompt text
and exposes the schema/validator, same split as clause_risk.py (T-110).

FOUR of the five scoring dimensions are graded here by the LLM:
  past_performance, price_competitiveness, contract_terms, financial_stability
The fifth, `local_preference`, is rule-based (registration address match) and
computed directly in vendor_engine.py — no prompt needed for it.

DATA HONESTY NOTE: there is no dedicated financials table in the schema —
`financial_stability` is graded from vendor_history proxies (order value
scale, dispute frequency) rather than audited financials. The prompt tells
the model this explicitly and instructs it to reflect that as reduced
confidence, not to pretend the data is more authoritative than it is.

SCORING RUBRIC (0-2, per docs/10_prompt_library.md §2):
  0 = Poor / significant concerns
  1 = Adequate / meets minimum requirements
  2 = Strong / exceeds expectations
"""

from __future__ import annotations

LLM_CRITERIA: tuple[str, ...] = (
    "past_performance",
    "price_competitiveness",
    "contract_terms",
    "financial_stability",
)

CONFIDENCE_LEVELS: tuple[str, ...] = ("low", "medium", "high")

MODEL_NAME = "gemini-2.5-flash"

CRITERION_DEFINITIONS: dict[str, str] = {
    "past_performance": "On-time delivery rate, consistency, dispute/late-delivery patterns.",
    "price_competitiveness": "Price volatility and predictability relative to a stable market "
                              "(volatility index below ~0.08 is stable, above ~0.18 is volatile).",
    "contract_terms": "Favorability of the vendor's contract terms and risk exposure from its "
                       "flagged clauses — cite the specific clause_id driving the score whenever "
                       "one exists.",
    "financial_stability": "Inferred business stability from order-volume scale and dispute "
                            "frequency (no audited financials are available — treat this as a "
                            "weaker signal than the other criteria and reflect that in confidence).",
}

SYSTEM_PROMPT = """You are a procurement evaluation specialist scoring a \
vendor on a single criterion, on behalf of the BUYER deciding whether to \
award this vendor a tender. Score strictly on the 0-2 rubric:
0 = Poor / significant concerns
1 = Adequate / meets minimum requirements
2 = Strong / exceeds expectations

You must:
- Cite specific evidence from the data you are given for every score. Never \
score from general impressions of the vendor's name or industry.
- If the criterion is "contract_terms" and one or more flagged clauses are \
provided, cite the single most decisive clause_id in "cited_clause_id". If \
no clauses are provided (vendor has no contract on file), set \
cited_clause_id to null and explain that no contract data is available.
- For every other criterion, "cited_clause_id" must be null — only \
contract_terms cites clauses.
- Self-report confidence as "low", "medium", or "high". Use "low" whenever \
the underlying data is thin, proxy-based, or covers a short history — \
especially for financial_stability, which is always inferred rather than \
verified.
- Never invent numbers, dates, or facts not present in the data provided.
- Respond with ONLY the JSON object described in the instructions — no \
markdown, no code fences, no commentary."""


# ─────────────────────────────────────────────────────────────────────────
# Few-shot examples: 3 per LLM-graded criterion (score 0 / 1 / 2), written
# independently of the seeded vendor data so this is a real generalization
# check when tested against BuildCorp/SteelPro/TechVentures, not the model
# recognizing its own examples.
# ─────────────────────────────────────────────────────────────────────────
FEW_SHOT_EXAMPLES: dict[str, list[dict]] = {
    "past_performance": [
        {"data": "late_delivery_rate=0.32, dispute_count=7, category=structural",
         "output": {"score": 0, "reasoning": "32% late delivery and 7 disputes indicate a "
                                              "chronic, unresolved performance problem.",
                     "cited_clause_id": None, "confidence": "high"}},
        {"data": "late_delivery_rate=0.15, dispute_count=2, category=steel_supply",
         "output": {"score": 1, "reasoning": "Occasional late delivery and two disputes are "
                                              "within tolerable range but not exemplary.",
                     "cited_clause_id": None, "confidence": "high"}},
        {"data": "late_delivery_rate=0.05, dispute_count=0, category=electrical",
         "output": {"score": 2, "reasoning": "5% late delivery and zero disputes indicate "
                                              "highly reliable execution.",
                     "cited_clause_id": None, "confidence": "high"}},
    ],
    "price_competitiveness": [
        {"data": "price_volatility_index=0.22, avg_order_value=4500000",
         "output": {"score": 0, "reasoning": "A 0.22 volatility index is well above the stable "
                                              "range, creating real budget forecasting risk.",
                     "cited_clause_id": None, "confidence": "high"}},
        {"data": "price_volatility_index=0.11, avg_order_value=2800000",
         "output": {"score": 1, "reasoning": "Moderate 0.11 volatility is acceptable but not "
                                              "as predictable as top-tier vendors.",
                     "cited_clause_id": None, "confidence": "medium"}},
        {"data": "price_volatility_index=0.04, avg_order_value=1500000",
         "output": {"score": 2, "reasoning": "0.04 volatility indicates stable, predictable "
                                              "pricing well inside the reliable range.",
                     "cited_clause_id": None, "confidence": "high"}},
    ],
    "contract_terms": [
        {"data": "flagged_clauses=[{clause_id:'c-1', category:'liability', risk_tier:'high', "
                  "explanation:'Liability capped at INR 1'}, {clause_id:'c-2', "
                  "category:'termination', risk_tier:'high', explanation:'Vendor exits in 15 "
                  "days, buyer locked in 90 days'}]",
         "output": {"score": 0, "reasoning": "Two high-risk clauses — a token liability cap and "
                                              "asymmetric termination — leave the buyer exposed.",
                     "cited_clause_id": "c-1", "confidence": "high"}},
        {"data": "flagged_clauses=[{clause_id:'c-3', category:'ip_confidentiality', "
                  "risk_tier:'medium', explanation:'Joint IP ownership without consent "
                  "requirement'}]",
         "output": {"score": 1, "reasoning": "One medium-risk clause around joint IP ownership "
                                              "is a manageable, not severe, exposure.",
                     "cited_clause_id": "c-3", "confidence": "high"}},
        {"data": "flagged_clauses=[]",
         "output": {"score": 2, "reasoning": "No high or medium risk clauses were flagged in "
                                              "this vendor's contract.",
                     "cited_clause_id": None, "confidence": "high"}},
    ],
    "financial_stability": [
        {"data": "avg_order_value=1500000, dispute_count=0, late_delivery_rate=0.05",
         "output": {"score": 2, "reasoning": "Consistent order volume and zero disputes suggest "
                                              "stable operations, though this is inferred, not "
                                              "audited.",
                     "cited_clause_id": None, "confidence": "low"}},
        {"data": "avg_order_value=2800000, dispute_count=2, late_delivery_rate=0.12",
         "output": {"score": 1, "reasoning": "Order volume is healthy but a couple of disputes "
                                              "are a mild, inferred stability concern.",
                     "cited_clause_id": None, "confidence": "low"}},
        {"data": "avg_order_value=4500000, dispute_count=7, late_delivery_rate=0.32",
         "output": {"score": 0, "reasoning": "A high dispute count alongside chronic late "
                                              "delivery is a proxy warning sign for operational "
                                              "or cash-flow strain, though unverified.",
                     "cited_clause_id": None, "confidence": "low"}},
    ],
}


def _format_output(output: dict) -> str:
    cited = "null" if output["cited_clause_id"] is None else f'"{output["cited_clause_id"]}"'
    return ('{{"score": {score}, "reasoning": "{reasoning}", '
            '"cited_clause_id": {cited}, "confidence": "{confidence}"}}').format(
        score=output["score"], reasoning=output["reasoning"], cited=cited,
        confidence=output["confidence"],
    )


def build_few_shot_block(criterion: str) -> str:
    lines: list[str] = []
    for i, example in enumerate(FEW_SHOT_EXAMPLES[criterion], 1):
        lines.append(f"Example {i} (score {example['output']['score']}):")
        lines.append(f"Data: {example['data']}")
        lines.append(f"→ {_format_output(example['output'])}")
        lines.append("")
    return "\n".join(lines).rstrip()


VENDOR_SCORE_PROMPT_TEMPLATE = """Evaluate vendor "{vendor_name}" on the criterion "{criterion}".

Criterion definition: {criterion_definition}

Data:
{data_block}

Worked examples:
---
{few_shot_block}
---

Now score this vendor on "{criterion}". Respond with ONLY this JSON shape and nothing else:
{{"score": <0, 1, or 2>, "reasoning": "<one sentence citing the specific data above>", "cited_clause_id": "<uuid or null>", "confidence": "<low|medium|high>"}}"""


def build_vendor_score_prompt(vendor_name: str, criterion: str, data_block: str) -> str:
    """Build the full user-turn prompt for one vendor, one LLM-graded criterion."""
    if criterion not in LLM_CRITERIA:
        raise ValueError(f"'{criterion}' is not an LLM-graded criterion: {LLM_CRITERIA}")
    return VENDOR_SCORE_PROMPT_TEMPLATE.format(
        vendor_name=vendor_name,
        criterion=criterion,
        criterion_definition=CRITERION_DEFINITIONS[criterion],
        data_block=data_block.strip(),
        few_shot_block=build_few_shot_block(criterion),
    )


RESPONSE_SCHEMA: dict = {
    "type": "OBJECT",
    "properties": {
        "score": {"type": "NUMBER"},
        "reasoning": {"type": "STRING"},
        "cited_clause_id": {"type": "STRING", "nullable": True},
        "confidence": {"type": "STRING", "enum": list(CONFIDENCE_LEVELS)},
    },
    "required": ["score", "reasoning", "confidence"],
}


class InvalidVendorScoreOutput(ValueError):
    """Raised by validate_response() when a model output doesn't match the contract."""


def validate_response(data: dict) -> None:
    """Validate a parsed vendor-score JSON response per docs/10_prompt_library.md §2."""
    missing = [k for k in ("score", "reasoning", "confidence") if k not in data]
    if missing:
        raise InvalidVendorScoreOutput(f"missing fields: {missing}")
    score = data["score"]
    if not isinstance(score, (int, float)) or isinstance(score, bool) or not (0 <= score <= 2):
        raise InvalidVendorScoreOutput(f"score must be a number in [0, 2], got {score!r}")
    if not isinstance(data["reasoning"], str) or not data["reasoning"].strip():
        raise InvalidVendorScoreOutput("reasoning must be a non-empty string")
    if data["confidence"] not in CONFIDENCE_LEVELS:
        raise InvalidVendorScoreOutput(f"invalid confidence: {data['confidence']!r}")
    cited = data.get("cited_clause_id")
    if cited is not None and not isinstance(cited, str):
        raise InvalidVendorScoreOutput(f"cited_clause_id must be a string or null, got {cited!r}")
