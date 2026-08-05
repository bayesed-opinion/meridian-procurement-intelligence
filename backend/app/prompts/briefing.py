"""
Meridian — Dashboard Briefing Generation Prompts (T-302)
============================================================
Template-constrained LLM text from ghost_po_scores (top N by risk), per
docs/10_prompt_library.md §7. This is deliberately NOT a free-form
summarizer -- the system prompt forbids inventing any number, PO, or
vendor name not present in the data given, since a hallucinated PO id in
a spoken morning briefing is a much worse failure than a generic sentence.

Orchestration (loading top-N from ghost_po_scores, calling TTS, writing to
demo_cache) lives in app.engines.briefing_engine -- called from both
scripts/generate_briefing.py (CLI) and api/dashboard.py (live on a cache
miss). Same prompt-content/orchestration split as every other prompts/
module in this codebase.
"""

from __future__ import annotations

import re

MODEL_NAME = "gemini-2.5-flash"

MAX_SENTENCES = 4

# Splits on '.'/'!'/'?' as sentence enders, EXCEPT a '.' immediately
# between two digits (a decimal number like "32.0%") -- a naive
# text.split(".") miscounts "risk of 32.0%." as two sentences instead of
# one, which very nearly caused a false rejection of a genuinely correct
# 4-sentence briefing in testing. See prompts/voice_response.py's
# _CITE_MARKER_RE area for the same fix applied there.
_SENTENCE_SPLIT_RE = re.compile(r"(?<!\d)\.(?!\d)|[!?]+")

SYSTEM_PROMPT = """You are a procurement AI analyst generating a morning \
briefing, to be read aloud. Use ONLY the exact data provided -- never \
invent a PO identifier, vendor name, risk score, or count that isn't in \
the data. A wrong number in a spoken briefing is a much worse failure than \
a plain sentence, so when in doubt, say less rather than guess.

Structure:
1. Start with how many purchase orders need attention (the po_count given).
2. Highlight the top 1-2 by risk score, naming the vendor and citing their \
single biggest driving signal (not every signal -- pick the most \
significant one per PO).
3. Keep the whole thing to at most 4 sentences and natural conversational \
language -- this will be spoken aloud, not read as a report.
4. If po_count is 0, say plainly that nothing needs attention today -- do \
not pad with a vague reassurance sentence.

Respond with ONLY the JSON object described in the instructions -- no \
markdown, no commentary."""


FewShotExample = dict

FEW_SHOT_EXAMPLES: list[FewShotExample] = [
    {
        "data": '{"po_count": 3, "top_pos": ['
                '{"po_id": "po-1", "vendor_name": "BuildCorp Industries", "risk_score": 87, '
                '"top_signal": "45% late delivery rate"}, '
                '{"po_id": "po-2", "vendor_name": "SteelPro Solutions", "risk_score": 61, '
                '"top_signal": "uncapped price escalation clause"}], '
                '"contracts_pending": 2, "vendor_decisions_pending": 1}',
        "output": {
            "briefing_text": "Good morning. Three purchase orders need attention today. "
                              "BuildCorp Industries is highest risk at 87%, driven by a 45% "
                              "late delivery rate, and SteelPro Solutions follows at 61% due "
                              "to an uncapped price escalation clause in their contract.",
        },
    },
    {
        "data": '{"po_count": 0, "top_pos": [], "contracts_pending": 1, '
                '"vendor_decisions_pending": 0}',
        "output": {
            "briefing_text": "Good morning. Nothing needs attention today -- no purchase "
                              "orders are showing elevated risk right now.",
        },
    },
    {
        "data": '{"po_count": 1, "top_pos": ['
                '{"po_id": "po-9", "vendor_name": "ConcreteWorks Ltd", "risk_score": 55, '
                '"top_signal": "one recorded commercial dispute"}], '
                '"contracts_pending": 0, "vendor_decisions_pending": 2}',
        "output": {
            "briefing_text": "Good morning. One purchase order needs attention today -- "
                              "ConcreteWorks Ltd at a 55% risk score, flagged for a recorded "
                              "commercial dispute. Two vendor decisions are also pending review.",
        },
    },
]


def build_few_shot_block() -> str:
    lines: list[str] = []
    for i, ex in enumerate(FEW_SHOT_EXAMPLES, 1):
        lines.append(f"Example {i}:")
        lines.append(f"Data: {ex['data']}")
        lines.append(f'-> {{"briefing_text": "{ex["output"]["briefing_text"]}"}}')
        lines.append("")
    return "\n".join(lines).rstrip()


_FEW_SHOT_BLOCK = build_few_shot_block()

BRIEFING_PROMPT_TEMPLATE = """Generate a morning briefing from this data:

{data_json}

Worked examples:
---
{few_shot_block}
---

Respond with ONLY this JSON shape:
{{"briefing_text": "<at most 4 sentences>"}}"""


def build_briefing_prompt(data_json: str) -> str:
    return BRIEFING_PROMPT_TEMPLATE.format(data_json=data_json, few_shot_block=_FEW_SHOT_BLOCK)


RESPONSE_SCHEMA: dict = {
    "type": "OBJECT",
    "properties": {
        "briefing_text": {"type": "STRING"},
    },
    "required": ["briefing_text"],
}


class InvalidBriefingOutput(ValueError):
    """Raised by validate_response() when a model output doesn't match the contract."""


def validate_response(data: dict) -> None:
    """
    Validates shape only (field present, non-empty, within the sentence
    budget) -- NOT that every number/vendor name in the text actually came
    from the source data. Reliably detecting a hallucinated fact in free
    prose needs real NER, not a regex, so that's a manual code-review
    concern (spot-check scripts/test_briefing.py's output against its
    input data) rather than something this function can honestly enforce
    at runtime.
    """
    if "briefing_text" not in data:
        raise InvalidBriefingOutput("missing field: briefing_text")
    text = data["briefing_text"]
    if not isinstance(text, str) or not text.strip():
        raise InvalidBriefingOutput("briefing_text must be a non-empty string")

    sentence_count = len([s for s in _SENTENCE_SPLIT_RE.split(text) if s.strip()])
    if sentence_count > MAX_SENTENCES:
        raise InvalidBriefingOutput(
            f"briefing_text has {sentence_count} sentences, max is {MAX_SENTENCES}"
        )
