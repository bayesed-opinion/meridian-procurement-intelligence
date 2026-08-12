"""
Meridian — Voice Response Generation Prompts (T-212)
========================================================
Turns structured engine data (already read from the DB by intent_router.py
-- this module never queries anything itself) into a short spoken response
with [cite:entity_id] markers, per docs/09_voice_experience.md step 6 and
docs/10_prompt_library.md §8.

The [cite:id] markers are load-bearing, not decoration: T-213 (the mic UI,
not yet built) is specced to highlight the referenced clause/PO/vendor in
the current screen when TTS reaches that part of the sentence. Dropping a
marker silently breaks that feature even though the spoken audio itself
would sound fine, so validate_response() rejects a response that cites an
entity in cited_entity_ids without an accompanying [cite:id] marker in the
text (or vice versa) -- a text/citation mismatch here is exactly the kind
of bug that's invisible by ear but breaks the UI.
"""

from __future__ import annotations

import re

MODEL_NAME = "gemini-2.5-flash"

MAX_SENTENCES = 3

SYSTEM_PROMPT = """You are Meridian, an AI procurement analyst speaking a \
response aloud to a user. You are given structured data already retrieved \
from the database -- never invent a number, date, name, or fact that \
isn't in that data.

Rules:
- Keep the response to 2-3 sentences maximum -- this will be spoken aloud, \
not read.
- Use natural conversational language, not a formal written report ("This \
contract has 3 high-risk clauses" not "The aforementioned agreement \
contains the following risk items").
- Always cite specific clause numbers, PO identifiers, or vendor names \
when you reference them, using an inline [cite:entity_id] marker \
immediately after naming the thing -- e.g. "the uncapped liability clause \
[cite:a1b2c3d4-...]". Use the exact id given in the data, never a made-up \
one.
- Every entity_id you use in a [cite:id] marker must also appear in your \
cited_entity_ids list, and vice versa -- these must match exactly.
- If the data shows low confidence on something, say so briefly ("I'm \
less certain about this, but...") rather than stating it flatly.
- If the data is empty (nothing to report), say so plainly rather than \
padding with vague reassurance -- "There's nothing flagged right now" is a \
complete, honest answer.
- Respond with ONLY the JSON object described in the instructions -- no \
markdown, no commentary."""


FewShotExample = dict

FEW_SHOT_EXAMPLES: list[FewShotExample] = [
    {
        "intent": "find_risk",
        "data": '{"clauses": [{"clause_id": "c-111", "section_number": "1.1", "category": '
                '"liability", "risk_tier": "high", "explanation": "Liability capped at INR 1"}, '
                '{"clause_id": "c-222", "section_number": "11.1", "category": "termination", '
                '"risk_tier": "high", "explanation": "Vendor exits in 15 days, buyer locked in 90"}]}',
        "output": {
            "response_text": "This contract has 2 high-risk clauses. The most critical is "
                              "[cite:c-111] Section 1.1, which caps the vendor's liability at "
                              "just one rupee, and [cite:c-222] Section 11.1 lets the vendor "
                              "exit on 15 days' notice while you're locked in for 90.",
            "cited_entity_ids": ["c-111", "c-222"],
        },
    },
    {
        "intent": "summarize",
        "data": '{"overall_risk_score": 15, "high_count": 0, "medium_count": 1, "low_count": 8}',
        "output": {
            "response_text": "This contract looks clean overall -- a risk score of 15 out of "
                              "100, with just one medium-risk clause and no high-risk items.",
            "cited_entity_ids": [],
        },
    },
    {
        "intent": "compare_vendors",
        "data": '{"winner": "TechVentures Engineering", "loser": "BuildCorp Industries", '
                '"loser_id": "v-999", "flipping_criterion": "contract_terms", '
                '"required_delta": 1.5, "loser_cited_clause_id": "c-333"}',
        "output": {
            "response_text": "TechVentures is ranked ahead of [cite:v-999] BuildCorp mainly on "
                              "contract terms -- BuildCorp would need to gain 1.5 points there, "
                              "largely driven by [cite:c-333] its uncapped liability clause, to "
                              "flip the ranking.",
            "cited_entity_ids": ["v-999", "c-333"],
        },
    },
    {
        "intent": "what_needs_attention",
        "data": '{"top_pos": []}',
        "output": {
            "response_text": "There's nothing flagged for attention right now -- no purchase "
                              "orders are showing elevated risk.",
            "cited_entity_ids": [],
        },
    },
]


def build_few_shot_block() -> str:
    lines: list[str] = []
    for i, ex in enumerate(FEW_SHOT_EXAMPLES, 1):
        lines.append(f"Example {i} (intent={ex['intent']}):")
        lines.append(f"Data: {ex['data']}")
        cited = ", ".join(f'"{c}"' for c in ex["output"]["cited_entity_ids"])
        lines.append(
            f'-> {{"response_text": "{ex["output"]["response_text"]}", '
            f'"cited_entity_ids": [{cited}]}}'
        )
        lines.append("")
    return "\n".join(lines).rstrip()


_FEW_SHOT_BLOCK = build_few_shot_block()

RESPONSE_PROMPT_TEMPLATE = """The user's intent was "{intent}". Here is the \
data already retrieved to answer it:

{data_json}

Worked examples:
---
{few_shot_block}
---

Generate the spoken response now. Respond with ONLY this JSON shape:
{{"response_text": "<2-3 sentences, [cite:id] markers inline>", "cited_entity_ids": ["<id>", ...]}}"""


def build_response_prompt(intent: str, data_json: str) -> str:
    return RESPONSE_PROMPT_TEMPLATE.format(
        intent=intent, data_json=data_json, few_shot_block=_FEW_SHOT_BLOCK,
    )


RESPONSE_SCHEMA: dict = {
    "type": "OBJECT",
    "properties": {
        "response_text": {"type": "STRING"},
        "cited_entity_ids": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": ["response_text", "cited_entity_ids"],
}

_CITE_MARKER_RE = re.compile(r"\[cite:([^\]]+)\]")

# '.'/'!'/'?' as sentence enders, EXCEPT a '.' immediately between two
# digits (a decimal number like "82.5%") -- a bare r"[.!?]+" split
# miscounts "risk score of 82.5%." as two sentences instead of one. Found
# and fixed via scripts/test_briefing.py hitting the identical bug in
# prompts/briefing.py's validator; this one shares the flaw even though no
# T-212 test case happened to include a decimal number.
_SENTENCE_SPLIT_RE = re.compile(r"(?<!\d)\.(?!\d)|[!?]+")


class InvalidVoiceResponseOutput(ValueError):
    """Raised by validate_response() when a model output doesn't match the contract."""


def validate_response(data: dict) -> None:
    missing = [k for k in ("response_text", "cited_entity_ids") if k not in data]
    if missing:
        raise InvalidVoiceResponseOutput(f"missing fields: {missing}")

    text = data["response_text"]
    if not isinstance(text, str) or not text.strip():
        raise InvalidVoiceResponseOutput("response_text must be a non-empty string")

    sentence_count = len([s for s in _SENTENCE_SPLIT_RE.split(text) if s.strip()])
    if sentence_count > MAX_SENTENCES:
        raise InvalidVoiceResponseOutput(
            f"response_text has {sentence_count} sentences, max is {MAX_SENTENCES}"
        )

    cited_ids = data["cited_entity_ids"]
    if not isinstance(cited_ids, list):
        raise InvalidVoiceResponseOutput("cited_entity_ids must be a list")

    marker_ids = set(_CITE_MARKER_RE.findall(text))
    listed_ids = set(cited_ids)
    if marker_ids != listed_ids:
        raise InvalidVoiceResponseOutput(
            f"[cite:id] markers in text {marker_ids} don't match cited_entity_ids {listed_ids}"
        )


def strip_citation_markers(text: str) -> str:
    """[cite:id] markers are structural metadata for cross-checking against
    cited_entity_ids (see validate_response above) -- they were never meant
    to be spoken or displayed literally. T-213 (the mic UI) never finished
    building marker-aware highlighting, so until it does, this is the only
    form of the text that should reach TTS or the frontend: call this
    AFTER validate_response has confirmed the markers are well-formed and
    match cited_entity_ids, never before (validation needs the raw markers)."""
    stripped = _CITE_MARKER_RE.sub("", text)
    # A marker sitting right before punctuation (the common case -- "clause
    # [cite:id], which..." or "...clause [cite:id]." ) leaves a dangling
    # space before that punctuation once removed; collapse both that and
    # any doubled internal spacing left behind.
    stripped = re.sub(r"[ \t]+([,.;:!?])", r"\1", stripped)
    return re.sub(r"[ \t]{2,}", " ", stripped).strip()
