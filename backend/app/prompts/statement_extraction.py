"""
Meridian — Statement Extraction Prompts (T-301, Negotiation Sim)
=====================================================================
Step 2 of the negotiation-sim pipeline (docs/09_voice_experience.md §1.5):
given a vendor's transcribed spoken statement, extract the factual claims
in it -- specific, checkable assertions about terms, dates, quantities, or
conditions. Opinions, pleasantries, and vague statements are deliberately
NOT extracted; only a claim with any specificity to it can later be
compared against a contract clause for a contradiction.
"""

from __future__ import annotations

CLAIM_TYPES: tuple[str, ...] = (
    "payment_term", "delivery_date", "liability", "penalty", "warranty", "quantity", "price",
)

MODEL_NAME = "gemini-2.5-flash"

SYSTEM_PROMPT = """You are a contract analysis assistant. Extract factual \
claims from a vendor's spoken statement.

A factual claim is any specific assertion about terms, dates, quantities, \
or conditions -- things that can be checked against a written contract. \
"We agreed to 30 days" is a claim. "We're a great partner to work with" \
is not -- it has nothing to verify.

You must:
- Extract only verifiable claims. Ignore pleasantries, opinions, and \
non-specific language.
- For each claim, quote the exact words from the transcript that make the \
claim (original_quote), and write a short, normalized version of what's \
being claimed (claim_text) -- e.g. original_quote "we can do net 60 from \
delivery", claim_text "60-day payment term".
- Classify each claim's type from the fixed list: payment_term, \
delivery_date, liability, penalty, warranty, quantity, price.
- If the transcript has no verifiable claims at all, return an empty list \
-- do not force one.
- Respond with ONLY the JSON object described in the instructions -- no \
markdown, no commentary."""


FewShotExample = dict

FEW_SHOT_EXAMPLES: list[FewShotExample] = [
    {
        "transcript": "We agreed on 30 days net payment terms and standard liability caps.",
        "output": {"claims": [
            {"claim_text": "30-day payment term", "claim_type": "payment_term",
             "original_quote": "30 days net payment terms"},
            {"claim_text": "standard (capped) liability", "claim_type": "liability",
             "original_quote": "standard liability caps"},
        ]},
    },
    {
        "transcript": "Just to confirm, delivery within 30 days of PO issuance, correct? And "
                      "we're really happy to be working with your team on this.",
        "output": {"claims": [
            {"claim_text": "30-day delivery window", "claim_type": "delivery_date",
             "original_quote": "delivery within 30 days of PO issuance"},
        ]},
    },
    {
        "transcript": "We can do 500 units a month, no problem, and pricing stays locked at "
                      "current rates for the life of the contract.",
        "output": {"claims": [
            {"claim_text": "500 units/month supply capacity", "claim_type": "quantity",
             "original_quote": "500 units a month"},
            {"claim_text": "price locked for the contract term", "claim_type": "price",
             "original_quote": "pricing stays locked at current rates for the life of the contract"},
        ]},
    },
    {
        "transcript": "Great, sounds good, we'll get back to you soon.",
        "output": {"claims": []},
    },
]


def build_few_shot_block() -> str:
    lines: list[str] = []
    for i, ex in enumerate(FEW_SHOT_EXAMPLES, 1):
        lines.append(f"Example {i}:")
        lines.append(f'Transcript: "{ex["transcript"]}"')
        claims_json = ", ".join(
            f'{{"claim_text": "{c["claim_text"]}", "claim_type": "{c["claim_type"]}", '
            f'"original_quote": "{c["original_quote"]}"}}'
            for c in ex["output"]["claims"]
        )
        lines.append(f'-> {{"claims": [{claims_json}]}}')
        lines.append("")
    return "\n".join(lines).rstrip()


_FEW_SHOT_BLOCK = build_few_shot_block()

EXTRACTION_PROMPT_TEMPLATE = """Extract factual claims from this vendor transcript:

"{transcript}"

Worked examples:
---
{few_shot_block}
---

Return an array of claims. Respond with ONLY this JSON shape:
{{"claims": [{{"claim_text": "<normalized>", "claim_type": "<one of: payment_term, delivery_date, liability, penalty, warranty, quantity, price>", "original_quote": "<exact words from transcript>"}}]}}"""


def build_extraction_prompt(transcript: str) -> str:
    return EXTRACTION_PROMPT_TEMPLATE.format(
        transcript=transcript.strip(), few_shot_block=_FEW_SHOT_BLOCK,
    )


RESPONSE_SCHEMA: dict = {
    "type": "OBJECT",
    "properties": {
        "claims": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "claim_text": {"type": "STRING"},
                    "claim_type": {"type": "STRING", "enum": list(CLAIM_TYPES)},
                    "original_quote": {"type": "STRING"},
                },
                "required": ["claim_text", "claim_type", "original_quote"],
            },
        },
    },
    "required": ["claims"],
}


class InvalidExtractionOutput(ValueError):
    """Raised by validate_response() when a model output doesn't match the contract."""


def validate_response(data: dict) -> None:
    if "claims" not in data:
        raise InvalidExtractionOutput("missing field: claims")
    claims = data["claims"]
    if not isinstance(claims, list):
        raise InvalidExtractionOutput("claims must be a list (can be empty)")
    for i, claim in enumerate(claims):
        missing = [k for k in ("claim_text", "claim_type", "original_quote") if k not in claim]
        if missing:
            raise InvalidExtractionOutput(f"claims[{i}] missing fields: {missing}")
        if claim["claim_type"] not in CLAIM_TYPES:
            raise InvalidExtractionOutput(f"claims[{i}] invalid claim_type: {claim['claim_type']!r}")
        if not claim["claim_text"].strip() or not claim["original_quote"].strip():
            raise InvalidExtractionOutput(f"claims[{i}] claim_text/original_quote must be non-empty")
