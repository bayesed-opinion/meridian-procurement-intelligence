"""
T-105 — Clause Segmentation Acceptance Test
==============================================
Validates backend/app/utils/clause_segmenter.py against all 5 real T-106
sample contracts (including the OCR'd scanned one), using ground truth
extracted directly from data/synthetic/generate_contracts.py -- the exact
clause list I wrote when generating these PDFs, not a re-derived estimate.

AC (docs/02_ticket_breakdown.md):
  - correct clause boundaries (no mid-clause splits)
  - clause count matches manually verified count
  - source page stored

Also unit-tests the LLM fallback path against a synthetic non-numbered
passage, since none of the T-106 contracts are messy enough to trigger it
naturally (they're all well-formed by construction).

Usage:
    python scripts/test_clause_segmenter.py
"""

import asyncio
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "data" / "synthetic"))

from app.utils.clause_segmenter import segment_contract_text  # noqa: E402
from app.utils.pdf_extractor import extract_text  # noqa: E402
import generate_contracts as gc  # noqa: E402

CONTRACTS = [
    ("BuildCorp_Structural_Contract_2026.pdf", gc.buildcorp_blocks),
    ("SteelPro_Supply_Agreement_2026.pdf", gc.steelpro_blocks),
    ("TechVentures_Electrical_Contract_2026.pdf", gc.techventures_blocks),
    ("ConcreteWorks_Framework_Agreement_2026.pdf", gc.concreteworks_blocks),
    ("ElectraPower_Maintenance_Contract_2026_scanned.pdf", gc.electrapower_blocks),
]


def ground_truth_numbers(blocks_fn) -> list[str]:
    return [b["number"] for b in blocks_fn() if b["type"] == "clause"]


async def test_contract(filename: str, blocks_fn) -> bool:
    expected_numbers = ground_truth_numbers(blocks_fn)
    path = ROOT / "data" / "sample_contracts" / filename

    extraction = extract_text(str(path))
    clauses = await segment_contract_text(extraction.text)
    got_numbers = [c.section_number for c in clauses]

    count_ok = len(got_numbers) == len(expected_numbers)
    order_ok = got_numbers == expected_numbers
    pages_ok = all(c.page >= 1 for c in clauses)
    # "no mid-clause splits" spot check: no clause's own body should contain
    # a second, uncaught clause-header line -- that would mean the boundary
    # cut (ARTICLE/SCHEDULE or next-clause) failed to fire and two clauses
    # got fused into one text_content.
    from app.utils.clause_segmenter import CLAUSE_HEADER_RE
    no_bleed_ok = all(
        not CLAUSE_HEADER_RE.search(c.text_content.split("\n", 1)[-1]) for c in clauses
    )

    print(f"\n{filename}")
    print(f"  expected {len(expected_numbers)} clauses: {expected_numbers}")
    print(f"  got      {len(got_numbers)} clauses: {got_numbers}")
    print(f"  [{'OK' if count_ok else 'FAIL'}] count matches")
    print(f"  [{'OK' if order_ok else 'FAIL'}] section_numbers match exactly, in order")
    print(f"  [{'OK' if pages_ok else 'FAIL'}] all clauses have page >= 1")
    print(f"  [{'OK' if no_bleed_ok else 'FAIL'}] no clause body contains an uncaught header (no bleed)")

    if not order_ok:
        missing = set(expected_numbers) - set(got_numbers)
        extra = set(got_numbers) - set(expected_numbers)
        if missing:
            print(f"    MISSING: {missing}")
        if extra:
            print(f"    UNEXPECTED: {extra}")

    for c in clauses[:3]:
        preview = c.text_content[:80].replace("\n", " ")
        print(f"    [{c.section_number} p{c.page}] {preview}...")

    return count_ok and order_ok and pages_ok and no_bleed_ok


async def test_llm_fallback():
    print("\n" + "=" * 78)
    print("LLM FALLBACK unit test (synthetic non-numbered passage)")
    print("=" * 78)
    from app.utils.clause_segmenter import segment_contract_text

    messy_text = (
        "MISCELLANEOUS PROVISIONS\n\n"
        "(a) The Vendor shall maintain confidentiality of all Client information "
        "disclosed under this engagement, for a period of three years following "
        "termination, subject to standard legal exceptions.\n\n"
        "(b) Either party may assign its rights under this agreement only with "
        "the prior written consent of the other party, such consent not to be "
        "unreasonably withheld.\n\n"
        "(c) This document, together with any attached exhibits, represents the "
        "complete understanding between the parties and supersedes all prior "
        "discussions on the subject matter."
    )
    clauses = await segment_contract_text(messy_text)
    print(f"  input: no 'N.N' numbering at all, 3 lettered sub-paragraphs")
    print(f"  got {len(clauses)} clause(s) via LLM fallback:")
    for c in clauses:
        preview = c.text_content[:100].replace("\n", " ")
        print(f"    [{c.section_number}] {c.heading!r} -> {preview}...")
    ok = len(clauses) >= 2  # should find roughly 3 distinct provisions, not 0 or 1
    print(f"  [{'OK' if ok else 'FAIL'}] fallback found multiple distinct clauses")
    return ok


async def main():
    results = []
    for filename, blocks_fn in CONTRACTS:
        results.append(await test_contract(filename, blocks_fn))
    results.append(await test_llm_fallback())

    print("\n" + "=" * 78)
    print(f"SUMMARY: {sum(results)}/{len(results)} checks passed")
    print("=" * 78)


if __name__ == "__main__":
    asyncio.run(main())
