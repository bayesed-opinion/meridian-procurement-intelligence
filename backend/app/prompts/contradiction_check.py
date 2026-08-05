"""
Meridian — Contradiction Check Prompts (T-301, Negotiation Sim)
====================================================================
Step 4 of the negotiation-sim pipeline: given one extracted vendor claim
and the contract clause the similarity search (T-114) matched it against,
decide whether the claim actually contradicts the clause.

Precision matters more than recall here: docs/10_prompt_library.md's own
instruction is "a contradiction exists only when the claim directly
conflicts with the clause text, not when it's merely ambiguous" -- a false
"contradiction detected" alert during a live demo is a worse failure than
a missed one, since it's visibly, embarrassingly wrong on stage.
"""

from __future__ import annotations

SEVERITY_LEVELS: tuple[str, ...] = ("low", "medium", "high")

MODEL_NAME = "gemini-2.5-flash"

SYSTEM_PROMPT = """You are a contract verification specialist. Determine \
if a vendor's verbal claim contradicts a specific contract clause.

Answer with a clear yes/no judgment and a brief explanation. Be precise -- \
a contradiction exists ONLY when the claim directly conflicts with the \
clause text (a different number, a different date, an opposite \
obligation), not when it's merely ambiguous, unrelated, or about a \
different topic than the clause covers. When genuinely unsure whether two \
things conflict, answer false rather than guess true -- a false alarm \
during a live demo is worse than a missed one.

Respond with ONLY the JSON object described in the instructions -- no \
markdown, no commentary."""


FewShotExample = dict

FEW_SHOT_EXAMPLES: list[FewShotExample] = [
    {
        "claim": "30-day payment term",
        "section_number": "4.2",
        "clause_text": "Payment of undisputed invoice amounts shall be due within fifteen "
                        "(15) calendar days of the Client's written acceptance of the "
                        "corresponding delivery milestone.",
        "output": {"contradiction": True,
                    "explanation": "Vendor claims 30-day payment terms but Clause 4.2 "
                                   "specifies payment within 15 calendar days.",
                    "severity": "high"},
    },
    {
        "claim": "500 units/month supply capacity",
        "section_number": "2.1",
        "clause_text": "The Contractor shall design, supply materials for, and construct "
                        "the structural works described in Schedule A.",
        "output": {"contradiction": False,
                    "explanation": "The clause describes scope of work generally and doesn't "
                                   "state a monthly capacity figure to compare against.",
                    "severity": "low"},
    },
    {
        "claim": "standard (capped) liability",
        "section_number": "7.1",
        "clause_text": "The Contractor's aggregate liability to the Client under or in "
                        "connection with this Agreement shall in no event exceed Indian "
                        "Rupees One (INR 1), regardless of the nature, cause, or extent of "
                        "any loss, damage, defect, or claim.",
        "output": {"contradiction": True,
                    "explanation": "Vendor describes the liability cap as 'standard', but "
                                   "Clause 7.1 caps liability at a token INR 1, far below any "
                                   "standard cap.",
                    "severity": "medium"},
    },
    {
        "claim": "price locked for the contract term",
        "section_number": "4.2",
        "clause_text": "The unit rates set out in Schedule B shall be subject to escalation "
                        "at the Supplier's discretion to reflect fluctuations in raw "
                        "material costs, freight, and statutory levies, without any cap on "
                        "the amount or frequency of such escalation.",
        "output": {"contradiction": True,
                    "explanation": "Vendor claims prices are locked, but Clause 4.2 allows "
                                   "uncapped, discretionary price escalation at any time.",
                    "severity": "high"},
    },
]


def build_few_shot_block() -> str:
    lines: list[str] = []
    for i, ex in enumerate(FEW_SHOT_EXAMPLES, 1):
        lines.append(f"Example {i}:")
        lines.append(f'Vendor claim: "{ex["claim"]}"')
        lines.append(f'Contract clause (Section {ex["section_number"]}): "{ex["clause_text"]}"')
        out = ex["output"]
        lines.append(
            f'-> {{"contradiction": {str(out["contradiction"]).lower()}, '
            f'"explanation": "{out["explanation"]}", "severity": "{out["severity"]}"}}'
        )
        lines.append("")
    return "\n".join(lines).rstrip()


_FEW_SHOT_BLOCK = build_few_shot_block()

CONTRADICTION_PROMPT_TEMPLATE = """Vendor claim: "{claim}"
Contract clause (Section {section_number}): "{clause_text}"

Worked examples:
---
{few_shot_block}
---

Does the vendor's claim contradict the contract clause above? Respond with ONLY this JSON shape:
{{"contradiction": <true|false>, "explanation": "<one sentence>", "severity": "<low|medium|high>"}}"""


def build_contradiction_prompt(claim: str, section_number: str, clause_text: str) -> str:
    return CONTRADICTION_PROMPT_TEMPLATE.format(
        claim=claim, section_number=section_number or "n/a", clause_text=clause_text.strip(),
        few_shot_block=_FEW_SHOT_BLOCK,
    )


RESPONSE_SCHEMA: dict = {
    "type": "OBJECT",
    "properties": {
        "contradiction": {"type": "BOOLEAN"},
        "explanation": {"type": "STRING"},
        "severity": {"type": "STRING", "enum": list(SEVERITY_LEVELS)},
    },
    "required": ["contradiction", "explanation", "severity"],
}


class InvalidContradictionOutput(ValueError):
    """Raised by validate_response() when a model output doesn't match the contract."""


def validate_response(data: dict) -> None:
    missing = [k for k in ("contradiction", "explanation", "severity") if k not in data]
    if missing:
        raise InvalidContradictionOutput(f"missing fields: {missing}")
    if not isinstance(data["contradiction"], bool):
        raise InvalidContradictionOutput("contradiction must be a boolean")
    if not isinstance(data["explanation"], str) or not data["explanation"].strip():
        raise InvalidContradictionOutput("explanation must be a non-empty string")
    if data["severity"] not in SEVERITY_LEVELS:
        raise InvalidContradictionOutput(f"invalid severity: {data['severity']!r}")
