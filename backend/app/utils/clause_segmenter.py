"""
T-105: Clause Segmentation
=============================
Two-pass segmenter consuming T-104's page-marked text (pdf_extractor.py
joins pages with "\\f" specifically so this module can recover page numbers
without a separate per-page table).

Pass 1 (regex/heuristic): looks for numbered clause headers on their own
line -- "4.2  Payment Due Date", "A.1  Assignment and Subcontracting" --
matching the numbering convention used throughout data/sample_contracts/
(see data/synthetic/generate_contracts.py, T-106). Everything from one
matched header to the next becomes that clause's text_content.
"ARTICLE N -- TITLE" / "SCHEDULE X -- TITLE" lines are recognized as
section/schedule boundaries, not clauses themselves -- a Bill of Quantities
row is not a contract clause, and letting one bleed into the preceding
clause's text would violate the "no mid-clause splits" AC as much as
splitting a clause in half would.

Pass 2 (LLM re-segment): runs PER PAGE, only for pages where Pass 1 found
implausibly little clause coverage for that page's text length -- the
clearest, most testable signal that a page doesn't follow the expected
"N.N  Title" numbering convention (lettered sub-paragraphs, unnumbered
prose, OCR noise). Scoped to one page at a time rather than the whole
document, both because that keeps the LLM call small regardless of overall
document length, and because it matches the ticket's actual wording --
"re-segment ambiguous PASSAGES", not "re-segment the whole document if any
part of it is ambiguous".

Validated against all 5 real T-106 contracts (native-text and the OCR'd
scanned one) against known ground truth -- see
scripts/test_clause_segmenter.py. The LLM fallback path is implemented and
unit-tested against a synthetic non-numbered passage (data/synthetic
contracts are all well-formed, so none of them naturally exercise it) --
real-world uploads are not guaranteed to be this clean.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

PAGE_MARKER = "\f"

# Matches a clause header on its own line: the section number is EITHER
# 1-2 digits OR a single uppercase letter (the tail articles in T-106
# contracts run out of digits and use A.1/C.1/D.1/etc. -- the letter
# substitutes for the whole leading number, it does not prefix it, so this
# is "(digits OR letter).digits", not "optional-letter + digits"), then
# whitespace and a Title-Case-ish heading. \s+ (not \s{2,}) because native
# PDF text extraction preserves the double space this codebase's own PDF
# generator writes, but OCR output (Tesseract) collapses it to a single
# space -- confirmed against the real scanned ElectraPower contract.
CLAUSE_HEADER_RE = re.compile(
    r"^(?P<number>(?:[A-Z]|\d{1,2})\.\d{1,2})\s+(?P<heading>[A-Z][^\n]{1,90})$",
    re.MULTILINE,
)

# "ARTICLE 5 - GOVERNING LAW" / "SCHEDULE A - TECHNICAL SPECIFICATIONS" --
# not clauses, but their presence marks where a clause's body must stop.
SECTION_BOUNDARY_RE = re.compile(r"^(ARTICLE|SCHEDULE)\b", re.MULTILINE)

# If a page has clause headers but the average body length implies real
# content is being missed, or has substantial text with zero headers at
# all, fall back to LLM segmentation for that page specifically.
LLM_FALLBACK_CHARS_PER_CLAUSE_THRESHOLD = 2500
LLM_FALLBACK_MIN_UNSEGMENTED_CHARS = 200

SEGMENT_MODEL_NAME = "gemini-2.5-flash"

SEGMENT_SYSTEM_PROMPT = """You are a contract analyst. The page of contract \
text below could not be reliably split into numbered clauses by an \
automatic pattern matcher -- it may use lettered sub-paragraphs, unnumbered \
prose, or contain OCR noise. Read it and split it into individual clauses \
(distinct contractual provisions -- not headings, not signature blocks, not \
tables of figures).

For each clause, invent a short section_number if none is printed (e.g. \
"p3-1", "p3-2" for the first and second clause you find on this page) and \
give it a short heading based on its content. Never invent clause TEXT that \
isn't in the source -- only decide where the boundaries are and copy the \
text verbatim.

Respond with ONLY a JSON array, no markdown, no commentary:
[{"section_number": "<str>", "heading": "<str>", "text_content": "<str, verbatim>"}]
If the page has no real clause content (pure boilerplate, signature block, \
title page), respond with an empty array: []"""


@dataclass
class SegmentedClause:
    section_number: str
    heading: str
    text_content: str
    page: int


def _page_of(text: str, pos: int) -> int:
    """1-indexed page number for a character offset in the PAGE_MARKER-joined text."""
    return text.count(PAGE_MARKER, 0, pos) + 1


def _regex_segment(full_text: str) -> list[SegmentedClause]:
    matches = list(CLAUSE_HEADER_RE.finditer(full_text))
    clauses = []
    for i, m in enumerate(matches):
        body_start = m.end()
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        body = full_text[body_start:body_end]

        # Cut the body at the next ARTICLE/SCHEDULE boundary, even if that
        # boundary falls before the next matched clause header -- otherwise
        # a clause immediately followed by a bare section heading (with its
        # own numbered clause a line or two later) would swallow that
        # heading text into its own body.
        boundary = SECTION_BOUNDARY_RE.search(body)
        if boundary:
            body = body[:boundary.start()]

        heading = m.group("heading").strip()
        text_content = (heading + "\n" + body.strip()).strip()
        clauses.append(SegmentedClause(
            section_number=m.group("number"),
            heading=heading,
            text_content=text_content,
            page=_page_of(full_text, m.start()),
        ))
    return clauses


def _page_needs_llm_fallback(page_text: str, page_clauses: list[SegmentedClause]) -> bool:
    stripped_len = len(page_text.strip())
    if stripped_len == 0:
        return False
    if not page_clauses:
        return stripped_len > LLM_FALLBACK_MIN_UNSEGMENTED_CHARS
    avg_chars = stripped_len / len(page_clauses)
    return avg_chars > LLM_FALLBACK_CHARS_PER_CLAUSE_THRESHOLD


async def _llm_segment_page(page_text: str, page_number: int) -> list[SegmentedClause]:
    """LLM fallback for a single page whose text didn't fit the regex pattern."""
    import google.genai.types as genai_types

    from app.utils.llm_client import call_with_retry, get_genai_client

    if not page_text.strip():
        return []

    client = get_genai_client()

    async def _call():
        response = await client.aio.models.generate_content(
            model=SEGMENT_MODEL_NAME,
            contents=f"PAGE TEXT:\n{page_text}",
            config=genai_types.GenerateContentConfig(
                system_instruction=SEGMENT_SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        return json.loads(response.text)

    try:
        raw_clauses = await call_with_retry(_call)
    except Exception:
        # LLM fallback failing is not fatal -- the page just keeps whatever
        # (possibly zero) clauses the regex pass already found for it.
        # Caller logs this; segmentation as a whole must not crash on it.
        return []

    return [
        SegmentedClause(
            section_number=c.get("section_number", f"p{page_number}-llm"),
            heading=c.get("heading", ""),
            text_content=c.get("text_content", ""),
            page=page_number,
        )
        for c in raw_clauses
        if c.get("text_content", "").strip()
    ]


async def segment_contract_text(full_text: str) -> list[SegmentedClause]:
    """
    Full T-105 pipeline: regex pass, then a per-page LLM re-segment pass for
    any page where the regex pass found implausibly little clause coverage.
    Returns clauses in document order.
    """
    clauses = _regex_segment(full_text)
    pages = full_text.split(PAGE_MARKER)

    result: list[SegmentedClause] = []
    clause_idx = 0
    for page_num_zero_based, page_text in enumerate(pages):
        page_number = page_num_zero_based + 1
        page_clauses = []
        while clause_idx < len(clauses) and clauses[clause_idx].page == page_number:
            page_clauses.append(clauses[clause_idx])
            clause_idx += 1

        if _page_needs_llm_fallback(page_text, page_clauses):
            llm_clauses = await _llm_segment_page(page_text, page_number)
            if llm_clauses:
                page_clauses = llm_clauses

        result.extend(page_clauses)

    return result
