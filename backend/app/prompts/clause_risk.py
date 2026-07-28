"""
Meridian — Clause Risk Classification Prompts (T-110)
=======================================================
Prompt content only. The orchestration (calling Gemini in a loop, writing
`clauses.risk_tier`/`explanation`/`confidence`/`category`, timeout/retry,
`unscored` fallback) lives in Hiruthik's `backend/app/workers/risk_worker.py`
(T-111) — this module just builds the prompt text and exposes the schema/
constants that orchestration code needs.

RISK FRAMING (load-bearing — read this before touching the examples):
Every classification is made from the perspective of the CLIENT — the party
PAYING for the work (Metro Rail Corporation in our seed data), not the
vendor. A clause is risky when it leaves the buyer financially or
operationally exposed. It is NOT risky just because it is unfavorable to the
vendor. Concretely: an uncapped VENDOR liability clause protects the buyer
(low risk); a vendor liability capped at a token amount is what actually
exposes the buyer (high risk). See data/ground_truth/planted_risks.json
("risk_framing_note") for the T-106 contracts this was validated against —
an earlier synthetic dataset (scripts/seed_database.py) had this backwards
in places and should not be used as a reference for "correct" tiering.

ENUM ALIGNMENT (must match backend/app/models/clause.py exactly):
- category: free-text column, but constrained here to exactly six values —
  liability, termination, payment, force_majeure, delivery, ip_confidentiality
  (these match scripts/seed_database.py and data/ground_truth/planted_risks.json).
- risk_tier: DB enum is low/medium/high/unscored. The model only ever
  emits low/medium/high — "unscored" is set by risk_worker.py on failure,
  never by the classifier itself. There is no "none" tier in the DB, so
  purely administrative/boilerplate clauses (notices, governing law, etc.)
  are instructed to take the closest category and risk_tier="low" rather
  than inventing a seventh category.
- confidence: DB enum is low/medium/high.
"""

from __future__ import annotations

CATEGORIES: tuple[str, ...] = (
    "liability",
    "termination",
    "payment",
    "force_majeure",
    "delivery",
    "ip_confidentiality",
)

RISK_TIERS: tuple[str, ...] = ("low", "medium", "high")

CONFIDENCE_LEVELS: tuple[str, ...] = ("low", "medium", "high")

CATEGORY_HINTS: dict[str, str] = {
    "liability": "does a vendor liability cap leave the buyer exposed, or is the "
                 "buyer's own liability to the vendor uncapped/asymmetric?",
    "termination": "can the buyer exit on reasonable terms, or is the buyer locked "
                    "in while the vendor can walk away easily?",
    "payment": "does the payment structure (advances, retention, windows, "
               "escalation) remove the buyer's financial leverage or budget certainty?",
    "force_majeure": "is the force-majeure definition broad enough to excuse normal "
                      "vendor business risk, and who decides when it applies?",
    "delivery": "are there enforceable dates and liquidated damages, or is the "
                "delivery commitment too vague to hold the vendor to?",
    "ip_confidentiality": "does the buyer get ownership/license to what it paid "
                           "for, and is the buyer's confidential information "
                           "actually protected?",
}

MODEL_NAME = "gemini-2.5-flash"

SYSTEM_PROMPT = """You are a procurement risk analyst reviewing a construction \
and infrastructure contract on behalf of the BUYER (the client paying for the \
work) — not the vendor. Your job is to classify a single contract clause into \
a risk category and assess how much that clause exposes the BUYER to loss, \
delay, or disadvantage.

Always judge risk from the buyer's side. A clause is HIGH or MEDIUM risk when \
it leaves the buyer financially or operationally exposed — for example: a \
vendor liability cap that is too low, a termination right that favors the \
vendor over the buyer, a force-majeure definition broad enough to excuse \
normal vendor underperformance, a delivery commitment too vague to enforce, \
an IP/confidentiality term that doesn't protect the buyer, or a payment \
structure that removes the buyer's financial leverage. Do NOT flag a clause \
as risky merely because it is unfavorable to the vendor — that is the \
opposite of what you are assessing, and getting this backwards is the most \
common mistake to avoid.

You must:
- Classify the clause into exactly ONE of these six categories: liability, \
termination, payment, force_majeure, delivery, ip_confidentiality.
- If a clause is administrative/boilerplate and does not substantively touch \
any of the six categories (e.g. notices, governing law, assignment, entire \
agreement), pick whichever category it is closest to and set risk_tier to \
"low". Never invent a category outside the six.
- Assign a risk_tier: "low", "medium", or "high".
- Write a plain-language explanation naming the SPECIFIC mechanism that \
creates — or doesn't create — exposure for the buyer. Never write a generic \
statement like "this clause is risky." Keep it to ONE short sentence, at \
most 150 characters — outputs of 200 characters or more are rejected, so \
stay well under that ceiling rather than writing right up to it.
- Self-report your confidence as "low", "medium", or "high". There are two \
separate reasons to lower it, and you must check for both: (1) TEXTUAL \
ambiguity — the clause is vague, refers to external terms not shown to you, \
or could reasonably be read more than one way; (2) SEVERITY ambiguity — the \
clause's meaning is perfectly clear, but a reasonable analyst could place it \
at either of two adjacent tiers (e.g. it's a real, partial excuse that isn't \
clearly "medium" or "high"). Severity ambiguity is easy to miss because the \
text itself feels unambiguous — check for it explicitly on every clause, not \
just when the wording is unclear. Use "high" confidence only when you are \
sure another careful analyst would land on the same tier, not just the same \
reading of the text.
- Base your classification only on the clause text given. Never invent \
facts, numbers, or context not present in the text.
- Respond with ONLY the JSON object described in the instructions — no \
markdown, no code fences, no commentary before or after it."""


# ─────────────────────────────────────────────────────────────────────────
# Few-shot examples: 4 per category (HIGH / MEDIUM / LOW / low-confidence-
# ambiguous), all in the corrected buyer-perspective framing. These are
# deliberately distinct from (but consistent in style with) the T-106
# sample contract clauses, so testing against planted_risks.json is a real
# generalization check, not the model recognizing its own few-shot text.
# ─────────────────────────────────────────────────────────────────────────
FewShotExample = dict  # {"clause": str, "output": dict}

FEW_SHOT_EXAMPLES: dict[str, list[FewShotExample]] = {
    "liability": [
        {"clause": "The Contractor's aggregate liability under this Agreement "
                    "shall not exceed Indian Rupees One (INR 1), regardless of "
                    "the cause or extent of any claim.",
         "output": {"category": "liability", "risk_tier": "high",
                     "explanation": "Liability is capped at a token INR 1, "
                                    "leaving the buyer with no real recourse "
                                    "for any loss, however severe.",
                     "confidence": "high"}},
        {"clause": "The Contractor's liability for indirect or consequential "
                    "damages shall be excluded, and direct damages shall be "
                    "capped at the value of goods delivered in the preceding "
                    "three months.",
         "output": {"category": "liability", "risk_tier": "medium",
                     "explanation": "The cap is tied to a short trailing "
                                    "window and fully excludes consequential "
                                    "damages, likely under-covering a major "
                                    "loss.",
                     "confidence": "high"}},
        {"clause": "The Contractor's aggregate liability shall not exceed two "
                    "(2) times the total Contract Price, save for claims "
                    "arising from death, personal injury, or willful "
                    "misconduct, which shall be unlimited.",
         "output": {"category": "liability", "risk_tier": "low",
                     "explanation": "A 2x contract-value cap with unlimited "
                                    "carve-outs for injury and willful "
                                    "misconduct is a standard, protective "
                                    "structure for the buyer.",
                     "confidence": "high"}},
        {"clause": "Each party shall be liable for its own acts and omissions "
                    "in accordance with applicable law.",
         "output": {"category": "liability", "risk_tier": "medium",
                     "explanation": "No cap or carve-outs are stated; it "
                                    "relies entirely on undefined 'applicable "
                                    "law', so real exposure can't be assessed "
                                    "from this text alone.",
                     "confidence": "low"}},
    ],
    "termination": [
        {"clause": "The Contractor may terminate this Agreement at any time "
                    "upon 15 days' written notice for any reason, while the "
                    "Client may only terminate for the Contractor's uncured "
                    "material breach following a 90-day cure period.",
         "output": {"category": "termination", "risk_tier": "high",
                     "explanation": "Termination rights are asymmetric — the "
                                    "vendor can exit in 15 days for any "
                                    "reason while the buyer is locked into a "
                                    "90-day cure process.",
                     "confidence": "high"}},
        {"clause": "This Agreement shall automatically renew for successive "
                    "12-month terms unless either party provides written "
                    "notice of non-renewal at least 60 days prior to the "
                    "renewal date.",
         "output": {"category": "termination", "risk_tier": "medium",
                     "explanation": "Auto-renewal creates lock-in risk if the "
                                    "buyer misses the notice window, though "
                                    "the 60-day mutual notice period is "
                                    "otherwise reasonable.",
                     "confidence": "high"}},
        {"clause": "Either party may terminate this Agreement for convenience "
                    "upon 30 days' written notice, or immediately for the "
                    "other party's uncured material breach following a "
                    "15-day cure period.",
         "output": {"category": "termination", "risk_tier": "low",
                     "explanation": "Mutual, symmetric termination rights "
                                    "with a reasonable notice and cure "
                                    "period protect both sides equally.",
                     "confidence": "high"}},
        {"clause": "This Agreement may be terminated in accordance with the "
                    "provisions set out in the Master Services Agreement.",
         "output": {"category": "termination", "risk_tier": "medium",
                     "explanation": "Termination rights are incorporated by "
                                    "reference from a document not shown "
                                    "here, so the actual terms can't be "
                                    "verified from this clause alone.",
                     "confidence": "low"}},
    ],
    "payment": [
        {"clause": "The Client shall pay the Contractor a mobilization "
                    "advance equal to forty percent (40%) of the Contract "
                    "Price within 7 days of execution, non-refundable, with "
                    "no bank guarantee required.",
         "output": {"category": "payment", "risk_tier": "high",
                     "explanation": "A large, unsecured 40% advance with no "
                                    "bank guarantee leaves the buyer unable "
                                    "to recover the funds if the vendor fails "
                                    "to perform.",
                     "confidence": "high"}},
        {"clause": "Payment of undisputed invoice amounts shall be due within "
                    "fifteen (15) calendar days of the Client's written "
                    "acceptance of the corresponding delivery milestone.",
         "output": {"category": "payment", "risk_tier": "medium",
                     "explanation": "A 15-day payment window is tight versus "
                                    "the 30-day norm, giving the buyer's "
                                    "finance team little time to complete "
                                    "quality checks before paying.",
                     "confidence": "high"}},
        {"clause": "Payment shall be due within 30 days of invoice receipt, "
                    "supported by delivery documentation, with 10% retention "
                    "released upon satisfactory completion of the defects "
                    "liability period.",
         "output": {"category": "payment", "risk_tier": "low",
                     "explanation": "Standard 30-day terms plus a retention "
                                    "tied to defect-free completion give the "
                                    "buyer normal financial leverage.",
                     "confidence": "high"}},
        {"clause": "Payment shall be made in accordance with standard "
                    "industry practice.",
         "output": {"category": "payment", "risk_tier": "medium",
                     "explanation": "No concrete schedule, window, or "
                                    "retention is specified — 'standard "
                                    "industry practice' is undefined, so "
                                    "exposure can't be pinned down.",
                     "confidence": "low"}},
    ],
    "force_majeure": [
        {"clause": "Force Majeure shall include any change in the "
                    "Contractor's business or financial circumstances, price "
                    "fluctuation, labour shortage, or any other event the "
                    "Contractor determines in its sole discretion to be "
                    "beyond its control, for which the Contractor's "
                    "obligations shall be suspended indefinitely.",
         "output": {"category": "force_majeure", "risk_tier": "high",
                     "explanation": "The definition sweeps in ordinary "
                                    "business risk and lets the vendor alone "
                                    "decide when it applies and for how "
                                    "long, an open-ended excuse to stop "
                                    "performing.",
                     "confidence": "high"}},
        {"clause": "Force Majeure includes ordinary seasonal monsoon "
                    "rainfall, for which the Contractor's performance shall "
                    "be suspended for the duration of the monsoon season "
                    "each year, without requiring advance notice.",
         "output": {"category": "force_majeure", "risk_tier": "medium",
                     "explanation": "A foreseeable seasonal event excusing "
                                    "performance with no notice is a real "
                                    "but partial risk — reasonable analysts "
                                    "could place this at medium or high.",
                     "confidence": "medium"}},
        {"clause": "A party affected by a Force Majeure event beyond its "
                    "reasonable control, including natural disaster, war, or "
                    "government action, shall notify the other party within "
                    "5 business days, and both parties shall be excused for "
                    "the duration of the event, subject to a right to "
                    "terminate if it exceeds 90 days.",
         "output": {"category": "force_majeure", "risk_tier": "low",
                     "explanation": "A narrow, mutual definition with a "
                                    "notice requirement and a termination "
                                    "backstop is the standard, balanced "
                                    "structure.",
                     "confidence": "high"}},
        {"clause": "Neither party shall be liable for delay caused by "
                    "circumstances beyond its reasonable control.",
         "output": {"category": "force_majeure", "risk_tier": "medium",
                     "explanation": "No definition of what qualifies and no "
                                    "notice obligation is given, so it's "
                                    "unclear how broadly this could be "
                                    "invoked.",
                     "confidence": "low"}},
    ],
    "delivery": [
        {"clause": "Completion of the Works shall occur within a reasonable "
                    "time as determined by the Contractor having regard to "
                    "prevailing site conditions, and no fixed milestone "
                    "dates or liquidated damages for delay shall apply.",
         "output": {"category": "delivery", "risk_tier": "high",
                     "explanation": "There is no enforceable deadline of any "
                                    "kind and liquidated damages are "
                                    "expressly excluded, leaving the buyer no "
                                    "recourse for indefinite delay.",
                     "confidence": "high"}},
        {"clause": "The Contractor shall use reasonable efforts to deliver "
                    "in accordance with the indicative schedule in Schedule "
                    "A, provided that delivery dates are estimates only and "
                    "time shall not be of the essence.",
         "output": {"category": "delivery", "risk_tier": "medium",
                     "explanation": "Delivery dates are explicitly "
                                    "non-binding estimates with 'time not of "
                                    "the essence', weakening the buyer's "
                                    "ability to enforce the schedule.",
                     "confidence": "high"}},
        {"clause": "The Contractor shall deliver each milestone by the fixed "
                    "date in Schedule A. Liquidated damages for delay shall "
                    "be 0.5% of the milestone value per week, capped at 10% "
                    "of the milestone value.",
         "output": {"category": "delivery", "risk_tier": "low",
                     "explanation": "Fixed dates with a proportionate, "
                                    "capped liquidated-damages regime give "
                                    "the buyer a standard enforcement "
                                    "mechanism.",
                     "confidence": "high"}},
        {"clause": "Delivery shall occur promptly following completion of "
                    "manufacturing.",
         "output": {"category": "delivery", "risk_tier": "medium",
                     "explanation": "'Promptly' is not a measurable "
                                    "commitment and no milestone dates are "
                                    "given, but severity is hard to judge "
                                    "without knowing typical lead times.",
                     "confidence": "low"}},
    ],
    "ip_confidentiality": [
        {"clause": "All drawings, designs, and deliverables prepared by the "
                    "Contractor shall remain the sole property of the "
                    "Contractor, and the Client acquires no license to use, "
                    "reproduce, or modify such deliverables. The Contractor "
                    "may disclose the Client's confidential information to "
                    "third parties at its sole discretion.",
         "output": {"category": "ip_confidentiality", "risk_tier": "high",
                     "explanation": "The buyer pays for the deliverables but "
                                    "gets no ownership or license to them, "
                                    "and its confidential information has no "
                                    "protection at all.",
                     "confidence": "high"}},
        {"clause": "Technical specifications jointly developed by the "
                    "parties shall be jointly owned, and either party may "
                    "license or disclose such material to third parties "
                    "without the other's consent.",
         "output": {"category": "ip_confidentiality", "risk_tier": "medium",
                     "explanation": "Joint ownership without a consent "
                                    "requirement lets the vendor license "
                                    "jointly developed material to a third "
                                    "party, potentially a competitor, "
                                    "unilaterally.",
                     "confidence": "high"}},
        {"clause": "All deliverables created under this Agreement shall be "
                    "assigned to the Client upon full payment. Each party "
                    "shall keep the other's confidential information "
                    "confidential during the term and for five years "
                    "thereafter, subject to standard exceptions.",
         "output": {"category": "ip_confidentiality", "risk_tier": "low",
                     "explanation": "Clean assignment of ownership to the "
                                    "paying party plus a standard mutual "
                                    "confidentiality term is protective for "
                                    "the buyer.",
                     "confidence": "high"}},
        {"clause": "Ownership of deliverables shall be governed by the "
                    "parties' standard terms of business.",
         "output": {"category": "ip_confidentiality", "risk_tier": "medium",
                     "explanation": "Ownership is deferred to undefined "
                                    "external 'standard terms of business' "
                                    "not provided here, so allocation can't "
                                    "be verified from this text.",
                     "confidence": "low"}},
    ],
}


def _format_output(output: dict) -> str:
    return ('{{"category": "{category}", "risk_tier": "{risk_tier}", '
            '"explanation": "{explanation}", "confidence": "{confidence}"}}').format(**output)


def build_few_shot_block() -> str:
    """Render all few-shot examples (4 per category, 24 total) as prompt text."""
    lines: list[str] = []
    n = 0
    for category in CATEGORIES:
        for example in FEW_SHOT_EXAMPLES[category]:
            n += 1
            tier = example["output"]["risk_tier"]
            lines.append(f'Example {n} ({category}, {tier} risk):')
            lines.append(f'Clause: "{example["clause"]}"')
            lines.append(f'→ {_format_output(example["output"])}')
            lines.append("")
    return "\n".join(lines).rstrip()


_FEW_SHOT_BLOCK = build_few_shot_block()

CLAUSE_RISK_PROMPT_TEMPLATE = """Classify the following contract clause.

Section: {section_number}
Page: {page}
Clause text: "{clause_text}"

Categories (pick exactly one): liability, termination, payment, force_majeure, delivery, ip_confidentiality

Worked examples:
---
{few_shot_block}
---

Now classify the clause above. Respond with ONLY this JSON shape and nothing else:
{{"category": "<one of the six categories>", "risk_tier": "<low|medium|high>", "explanation": "<one short sentence, under 150 characters, naming the specific mechanism>", "confidence": "<low|medium|high>"}}"""


def build_clause_risk_prompt(clause_text: str, section_number: str | None = None,
                              page: int | None = None) -> str:
    """Build the full user-turn prompt for a single clause."""
    return CLAUSE_RISK_PROMPT_TEMPLATE.format(
        section_number=section_number or "n/a",
        page=page if page is not None else "n/a",
        clause_text=clause_text.strip(),
        few_shot_block=_FEW_SHOT_BLOCK,
    )


# response_schema for Gemini structured output (response_mime_type="application/json").
# Shape matches google-genai's Schema/dict convention used with GenerateContentConfig.
RESPONSE_SCHEMA: dict = {
    "type": "OBJECT",
    "properties": {
        "category": {"type": "STRING", "enum": list(CATEGORIES)},
        "risk_tier": {"type": "STRING", "enum": list(RISK_TIERS)},
        "explanation": {"type": "STRING"},
        "confidence": {"type": "STRING", "enum": list(CONFIDENCE_LEVELS)},
    },
    "required": ["category", "risk_tier", "explanation", "confidence"],
}


class InvalidClauseRiskOutput(ValueError):
    """Raised by validate_response() when a model output doesn't match the contract."""


def validate_response(data: dict) -> None:
    """
    Validate a parsed clause-risk JSON response against the rules in
    docs/10_prompt_library.md. Raises InvalidClauseRiskOutput on the first
    violation. Callers (risk_worker.py, or this module's own test harness)
    should treat a validation failure the same as an API failure — retry
    once, then mark the clause unscored.
    """
    missing = [k for k in ("category", "risk_tier", "explanation", "confidence") if k not in data]
    if missing:
        raise InvalidClauseRiskOutput(f"missing fields: {missing}")
    if data["category"] not in CATEGORIES:
        raise InvalidClauseRiskOutput(f"invalid category: {data['category']!r}")
    if data["risk_tier"] not in RISK_TIERS:
        raise InvalidClauseRiskOutput(f"invalid risk_tier: {data['risk_tier']!r}")
    if data["confidence"] not in CONFIDENCE_LEVELS:
        raise InvalidClauseRiskOutput(f"invalid confidence: {data['confidence']!r}")
    if not isinstance(data["explanation"], str) or not data["explanation"].strip():
        raise InvalidClauseRiskOutput("explanation must be a non-empty string")
    if len(data["explanation"]) >= 200:
        raise InvalidClauseRiskOutput(
            f"explanation must be under 200 characters, got {len(data['explanation'])}")
