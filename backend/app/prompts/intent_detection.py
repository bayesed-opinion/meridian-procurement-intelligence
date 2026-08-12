"""
Meridian — Voice Intent Detection Prompts (T-212)
=====================================================
Classifies a transcribed voice query into one of 5 fixed intents, plus any
entity references named in the query text (a clause section number, a
vendor name).

context_type/context_id are NOT classified by this prompt -- they're
supplied by the caller. Per docs/09_voice_experience.md's own worked
pipeline ("User taps mic on contract report screen" -> intent detection
input is `{transcript, context_type: "contract", context_id: contract_id}`),
the frontend already knows what screen the user is on when they tap the
mic. This prompt's only job is: given a transcript AND that known screen
context, pick an intent and pull out anything specific the user named --
never guess the screen context itself.
"""

from __future__ import annotations

INTENTS: tuple[str, ...] = (
    "summarize",
    "find_risk",
    "compare_vendors",
    "explain_clause",
    "what_needs_attention",
    "chitchat",
)
# chitchat added because every other intent is a real procurement question --
# a greeting or off-topic remark had nowhere to go, so it was being forced
# into whichever procurement intent the classifier found least-wrong for
# the current screen (usually what_needs_attention, since that one accepts
# vague input with no named entity). That meant "hi, how are you" on the
# dashboard always got answered with a Ghost PO risk briefing -- correct
# per the old 5-intent contract, but not what anyone would call working.
# Underscore, not the hyphenated spelling docs/10_prompt_library.md uses in
# places -- normalized to match this codebase's own convention elsewhere
# (signal_type values like "amount_overage", "late_submission" are all
# snake_case; T-212's own ticket description also uses underscores).

CONTEXT_TYPES: tuple[str, ...] = ("contract", "dashboard", "vendor", "ghostpo")
# Subset of the VoiceContext DB enum (which also has negotiation_sim,
# audit) -- those two aren't voice-query-router contexts, they're written
# by other flows (T-301, and audit trail voice is out of scope for T-212).

CONFIDENCE_LEVELS: tuple[str, ...] = ("low", "medium", "high")

MODEL_NAME = "gemini-2.5-flash"

SYSTEM_PROMPT = """You are a voice intent classifier for a procurement AI \
assistant. You are given a transcribed spoken query AND the screen the \
user was already on when they asked it (context_type) -- you are NOT \
guessing the screen, that's already known. Your only job is to pick the \
single intent that best matches what the user is asking for, and pull out \
any specific thing they named (a clause number, a vendor name).

Available intents:
- summarize: wants an overview of a contract's overall risk
- find_risk: asks about risky/dangerous/concerning CLAUSES within a single \
contract (only makes sense when context_type is "contract" -- it reads \
that one contract's clause list)
- compare_vendors: asks about vendor rankings, comparisons, or why one \
scored higher/lower than another (including "what would change the ranking")
- explain_clause: asks about one specific clause, section, PO, or vendor \
by name/number/reference
- what_needs_attention: asks what needs focus or review right now, \
without naming a specific item -- this INCLUDES "which POs/vendors are \
risky" style questions, because that's asking for a prioritized list \
across many items, not one contract's clauses
- chitchat: ONLY when the ENTIRE transcript has no actual request in it at \
all -- a bare greeting, thanks, or farewell and nothing else ("hi", "how \
are you", "hello", "thanks"). The moment the transcript contains ANY real \
ask -- even one word of it, even wrapped in a greeting, even vaguely \
phrased ("give me something", "what's going on", "tell me about today's \
briefing") -- it is NOT chitchat, classify it by that ask instead. A \
transcript that opens with "hi"/"hey"/"bro" is not automatically chitchat: \
read past the greeting for a real request before deciding. When in doubt \
between chitchat and what_needs_attention, prefer what_needs_attention -- \
that intent is built to handle vague open-ended asks, so it's the safer \
default whenever there's ANY hint of an actual question, not just a greeting.

The word "risky" alone does not mean find_risk -- what matters is WHAT is \
risky. "Which clauses are risky" (context_type=contract) is find_risk.
"Which POs are risky" or "which vendors are risky" (any other context) is \
what_needs_attention, even though it uses the same word "risky" -- it's \
asking for a ranked list of POs/vendors, not reading one contract's clauses.

If a query could plausibly fit more than one intent, prefer the more \
specific one over "what_needs_attention" (that intent is for genuinely \
open-ended "what should I look at" questions, not a catch-all) -- but the \
PO/vendor "risky" case above is the one deliberate exception to that rule.

You must:
- Pick exactly one intent from the list above.
- Extract entities ONLY if the user actually named something specific in \
their words: clause_reference (a section number like "4.2", or a short \
description like "the payment clause" if that's literally how they said \
it) and vendor_reference (a vendor name). Leave either null if not named.
- Self-report confidence: "low" whenever the query is vague, could fit \
more than one intent equally well, or names an entity ambiguously.
- Never invent an entity the user didn't actually reference.
- Respond with ONLY the JSON object described in the instructions -- no \
markdown, no commentary."""


FewShotExample = dict

FEW_SHOT_EXAMPLES: dict[str, list[FewShotExample]] = {
    "summarize": [
        {"context_type": "contract", "transcript": "Can you summarize this contract for me?",
         "output": {"intent": "summarize", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
        {"context_type": "contract", "transcript": "Give me the overall picture here",
         "output": {"intent": "summarize", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "medium"}},
    ],
    "find_risk": [
        {"context_type": "contract", "transcript": "Any risky clauses in here?",
         "output": {"intent": "find_risk", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
        {"context_type": "contract", "transcript": "What should worry me about this agreement?",
         "output": {"intent": "find_risk", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
    ],
    "explain_clause": [
        {"context_type": "contract", "transcript": "Explain clause 4.2 to me",
         "output": {"intent": "explain_clause",
                     "entities": {"clause_reference": "4.2", "vendor_reference": None},
                     "confidence": "high"}},
        {"context_type": "contract", "transcript": "What about the payment terms?",
         "output": {"intent": "explain_clause",
                     "entities": {"clause_reference": "payment terms", "vendor_reference": None},
                     "confidence": "medium"}},
        {"context_type": "ghostpo", "transcript": "Tell me about the BuildCorp purchase order",
         "output": {"intent": "explain_clause",
                     "entities": {"clause_reference": None, "vendor_reference": "BuildCorp"},
                     "confidence": "medium"}},
    ],
    "compare_vendors": [
        {"context_type": "vendor", "transcript": "Why did SteelPro score lower than TechVentures?",
         "output": {"intent": "compare_vendors",
                     "entities": {"clause_reference": None, "vendor_reference": "SteelPro"},
                     "confidence": "high"}},
        {"context_type": "vendor", "transcript": "What would flip this ranking?",
         "output": {"intent": "compare_vendors", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
    ],
    "what_needs_attention": [
        {"context_type": "dashboard", "transcript": "What needs my attention today?",
         "output": {"intent": "what_needs_attention",
                     "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
        {"context_type": "ghostpo", "transcript": "Which vendors are risky right now?",
         "output": {"intent": "what_needs_attention",
                     "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "medium"}},
        {"context_type": "ghostpo", "transcript": "Which POs are risky?",
         "output": {"intent": "what_needs_attention",
                     "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
        # A greeting wrapped around a real ask -- the greeting is noise, the
        # ask ("tell me about today's briefing" / "give me something") is
        # what_needs_attention. These are real transcripts that were
        # misclassified as chitchat before this instruction existed.
        {"context_type": "dashboard",
         "transcript": "Hello my dear and tell me about today's briefings.",
         "output": {"intent": "what_needs_attention",
                     "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "medium"}},
        {"context_type": "dashboard",
         "transcript": "Bro, can you give me some information on whatever it is you have? Like, give me something.",
         "output": {"intent": "what_needs_attention",
                     "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "low"}},
    ],
    "chitchat": [
        {"context_type": "dashboard", "transcript": "Hi, how are you doing today?",
         "output": {"intent": "chitchat", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
        {"context_type": "ghostpo", "transcript": "Hello, can you hear me?",
         "output": {"intent": "chitchat", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "high"}},
        {"context_type": "contract", "transcript": "Thanks, that's helpful",
         "output": {"intent": "chitchat", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "medium"}},
        {"context_type": "vendor", "transcript": "What can you help me with?",
         "output": {"intent": "chitchat", "entities": {"clause_reference": None, "vendor_reference": None},
                     "confidence": "medium"}},
    ],
}


def _format_entities(entities: dict) -> str:
    clause = "null" if entities["clause_reference"] is None else f'"{entities["clause_reference"]}"'
    vendor = "null" if entities["vendor_reference"] is None else f'"{entities["vendor_reference"]}"'
    return f'{{"clause_reference": {clause}, "vendor_reference": {vendor}}}'


def build_few_shot_block() -> str:
    lines: list[str] = []
    n = 0
    for intent in INTENTS:
        for ex in FEW_SHOT_EXAMPLES[intent]:
            n += 1
            lines.append(f'Example {n} (context_type={ex["context_type"]}, intent={intent}):')
            lines.append(f'Transcript: "{ex["transcript"]}"')
            entities_json = _format_entities(ex["output"]["entities"])
            lines.append(
                f'-> {{"intent": "{intent}", "entities": {entities_json}, '
                f'"confidence": "{ex["output"]["confidence"]}"}}'
            )
            lines.append("")
    return "\n".join(lines).rstrip()


_FEW_SHOT_BLOCK = build_few_shot_block()

INTENT_PROMPT_TEMPLATE = """The user is on the "{context_type}" screen.

Transcript: "{transcript}"

Available intents: {intents}

Worked examples:
---
{few_shot_block}
---

Now classify the transcript above. Respond with ONLY this JSON shape:
{{"intent": "<one of the intents>", "entities": {{"clause_reference": "<str or null>", "vendor_reference": "<str or null>"}}, "confidence": "<low|medium|high>"}}"""


def build_intent_prompt(transcript: str, context_type: str) -> str:
    if context_type not in CONTEXT_TYPES:
        raise ValueError(f"'{context_type}' is not a valid context_type: {CONTEXT_TYPES}")
    return INTENT_PROMPT_TEMPLATE.format(
        context_type=context_type,
        transcript=transcript.strip(),
        intents=", ".join(INTENTS),
        few_shot_block=_FEW_SHOT_BLOCK,
    )


RESPONSE_SCHEMA: dict = {
    "type": "OBJECT",
    "properties": {
        "intent": {"type": "STRING", "enum": list(INTENTS)},
        "entities": {
            "type": "OBJECT",
            "properties": {
                "clause_reference": {"type": "STRING", "nullable": True},
                "vendor_reference": {"type": "STRING", "nullable": True},
            },
            "required": ["clause_reference", "vendor_reference"],
        },
        "confidence": {"type": "STRING", "enum": list(CONFIDENCE_LEVELS)},
    },
    "required": ["intent", "entities", "confidence"],
}


class InvalidIntentOutput(ValueError):
    """Raised by validate_response() when a model output doesn't match the contract."""


def validate_response(data: dict) -> None:
    missing = [k for k in ("intent", "entities", "confidence") if k not in data]
    if missing:
        raise InvalidIntentOutput(f"missing fields: {missing}")
    if data["intent"] not in INTENTS:
        raise InvalidIntentOutput(f"invalid intent: {data['intent']!r}")
    if data["confidence"] not in CONFIDENCE_LEVELS:
        raise InvalidIntentOutput(f"invalid confidence: {data['confidence']!r}")
    entities = data["entities"]
    if not isinstance(entities, dict):
        raise InvalidIntentOutput("entities must be an object")
    for key in ("clause_reference", "vendor_reference"):
        if key not in entities:
            raise InvalidIntentOutput(f"entities missing key: {key}")
        if entities[key] is not None and not isinstance(entities[key], str):
            raise InvalidIntentOutput(f"entities.{key} must be a string or null")
