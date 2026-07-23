"""
Meridian Sample Contract Generator (T-106)
===========================================
Generates realistic procurement contract PDFs with deliberately planted risks,
plus a ground-truth manifest documenting every planted risk for prompt/eval testing.

RISK FRAMING (important): every planted risk is scored from the CLIENT's
(Metro Rail Corporation, the buyer) perspective — i.e. "does this clause leave
the party paying for the work exposed?" A clause that caps the *vendor's*
liability too low, or lets the *vendor* terminate at will, is what's risky —
not the reverse. (Earlier synthetic data had this backwards in a few places —
e.g. "Contractor bears unlimited liability" flagged as high risk, when
unlimited vendor liability actually protects the buyer. Corrected here.)

Content is original — not copied from scripts/seed_database.py. Vendor
identities (BuildCorp Industries, SteelPro Solutions, TechVentures
Engineering, ConcreteWorks Ltd, ElectraPower Systems) are kept consistent
with the already-seeded `vendors` / `vendor_history` rows so the narrative
lines up (e.g. BuildCorp's vendor_history shows the worst delivery/dispute
record — its contract should read as the riskiest one too).

Six contracts are generated:
  1. BuildCorp_Structural_Contract_2026.pdf        — HIGH risk, all 6 categories
  2. SteelPro_Supply_Agreement_2026.pdf             — MEDIUM risk
  3. TechVentures_Electrical_Contract_2026.pdf      — LOW risk, one minor issue
  4. ElectraPower_Maintenance_Contract_2026_scanned.pdf
        — EDGE CASE: short maintenance addendum, rendered as an image-only
          PDF (no text layer) to exercise the Tesseract OCR fallback (T-104).
  5. ConcreteWorks_Framework_Agreement_2026.pdf
        — EDGE CASE: 40+ page master framework agreement. Real infra
          contracts get long via schedules (BOQ, drawing register,
          subcontractor list), not padded prose, so that's how this one
          gets long too — exercises segmentation/extraction at scale.

Usage:
    python data/synthetic/generate_contracts.py

Outputs:
    data/sample_contracts/*.pdf
    data/ground_truth/planted_risks.json
    uploads/*.pdf   (copies, so contracts.file_path values from the seed script resolve)
"""

import json
import random
import textwrap
from pathlib import Path

import fitz  # PyMuPDF

# ─── Paths ───
ROOT = Path(__file__).resolve().parent.parent.parent
SAMPLE_DIR = ROOT / "data" / "sample_contracts"
GT_DIR = ROOT / "data" / "ground_truth"
UPLOADS_DIR = ROOT / "uploads"

for d in (SAMPLE_DIR, GT_DIR, UPLOADS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ─── Layout constants ───
PAGE_W, PAGE_H = 595, 842  # A4 points
MARGIN_X = 56
TOP_Y = 92
BOTTOM_Y = 780
LINE_H = 14
CHARS_PER_LINE = 92
BODY_SIZE = 10
HEADING_SIZE = 11.5
TITLE_SIZE = 15

TABLE_LINE_H = 11
TABLE_SIZE = 8


class PDFWriter:
    """Minimal paginating text/table layout on top of PyMuPDF."""

    def __init__(self, doc: fitz.Document, running_title: str):
        self.doc = doc
        self.running_title = running_title
        self.page_num = 0
        self.page = None
        self.y = TOP_Y
        self._new_page()

    def _new_page(self):
        self.page = self.doc.new_page(width=PAGE_W, height=PAGE_H)
        self.page_num += 1
        self.page.insert_text((MARGIN_X, 40), self.running_title, fontsize=8,
                               fontname="helv", color=(0.45, 0.45, 0.45))
        self.page.insert_text((PAGE_W - MARGIN_X - 50, 40), f"Page {self.page_num}",
                               fontsize=8, fontname="helv", color=(0.45, 0.45, 0.45))
        self.page.draw_line((MARGIN_X, 48), (PAGE_W - MARGIN_X, 48),
                             color=(0.7, 0.7, 0.7), width=0.5)
        self.y = TOP_Y

    def _ensure_space(self, height_pts: float):
        if self.y + height_pts > BOTTOM_Y:
            self._new_page()

    def title_block(self, lines: list[str]):
        self._ensure_space((len(lines) + 2) * LINE_H)
        for i, line in enumerate(lines):
            size = TITLE_SIZE if i == 0 else BODY_SIZE
            font = "hebo" if i == 0 else "helv"
            self.page.insert_text((MARGIN_X, self.y), line, fontsize=size, fontname=font)
            self.y += (size + 8) if i == 0 else (LINE_H + 2)
        self.y += 14

    def article_heading(self, text: str):
        self._ensure_space(3 * LINE_H)
        self.y += 8
        self.page.insert_text((MARGIN_X, self.y), text, fontsize=HEADING_SIZE, fontname="hebo")
        self.y += HEADING_SIZE + 10

    def numbered_clause(self, number: str, heading: str, paragraphs: list[str]) -> dict:
        """Render a numbered sub-clause and return {page} for provenance."""
        self._ensure_space(2 * LINE_H)
        header_line = f"{number}  {heading}"
        start_page = self.page_num
        self.page.insert_text((MARGIN_X, self.y), header_line, fontsize=BODY_SIZE + 0.5,
                               fontname="hebo")
        self.y += LINE_H + 3
        for para in paragraphs:
            wrapped = textwrap.wrap(para, CHARS_PER_LINE)
            for line in wrapped:
                self._ensure_space(LINE_H)
                self.page.insert_text((MARGIN_X + 14, self.y), line, fontsize=BODY_SIZE,
                                       fontname="helv")
                self.y += LINE_H
            self.y += 5
        self.y += 6
        return {"page": start_page}

    def free_paragraphs(self, paragraphs: list[str], indent: int = 0, center_first: bool = False):
        for i, para in enumerate(paragraphs):
            wrapped = textwrap.wrap(para, CHARS_PER_LINE - indent // 6)
            for line in wrapped:
                self._ensure_space(LINE_H)
                x = MARGIN_X + indent
                if center_first and i == 0:
                    x = MARGIN_X
                self.page.insert_text((x, self.y), line, fontsize=BODY_SIZE, fontname="helv")
                self.y += LINE_H
            self.y += 6

    def table(self, title: str, headers: list[str], rows: list[list[str]],
              col_widths: list[int]):
        self._ensure_space(3 * LINE_H)
        self.y += 6
        self.page.insert_text((MARGIN_X, self.y), title, fontsize=HEADING_SIZE - 1, fontname="hebo")
        self.y += HEADING_SIZE + 6

        def draw_row(cells, font):
            x = MARGIN_X
            for cell, w in zip(cells, col_widths):
                text = str(cell)
                max_chars = max(1, w // 5)
                if len(text) > max_chars:
                    text = text[:max_chars - 1] + "…"
                self.page.insert_text((x, self.y), text, fontsize=TABLE_SIZE, fontname=font)
                x += w

        self._ensure_space(TABLE_LINE_H + 4)
        draw_row(headers, "hebo")
        self.y += TABLE_LINE_H
        self.page.draw_line((MARGIN_X, self.y - 3), (PAGE_W - MARGIN_X, self.y - 3),
                             color=(0.6, 0.6, 0.6), width=0.5)
        for row in rows:
            self._ensure_space(TABLE_LINE_H)
            draw_row(row, "cour")
            self.y += TABLE_LINE_H
        self.y += 10


def render_document(filename: str, running_title: str, title_lines: list[str],
                     blocks: list[dict]) -> tuple[Path, list[dict]]:
    """
    blocks: ordered list of:
      {"type": "article", "heading": ...}
      {"type": "clause", "number", "heading", "paragraphs", "planted": {...}|None}
      {"type": "free", "paragraphs": [...]}
      {"type": "table", "title", "headers", "rows", "col_widths"}
    Returns (pdf_path, planted_clause_records)
    """
    doc = fitz.open()
    pw = PDFWriter(doc, running_title=running_title)
    pw.title_block(title_lines)

    planted_records = []
    for block in blocks:
        if block["type"] == "article":
            pw.article_heading(block["heading"])
        elif block["type"] == "clause":
            prov = pw.numbered_clause(block["number"], block["heading"], block["paragraphs"])
            if block.get("planted"):
                planted_records.append({
                    "clause_number": block["number"],
                    "heading": block["heading"],
                    "category": block["planted"]["category"],
                    "expected_tier": block["planted"]["risk_tier"],
                    "planted_text": " ".join(block["paragraphs"]),
                    "explanation": block["planted"]["explanation"],
                    "source_page": prov["page"],
                })
        elif block["type"] == "free":
            pw.free_paragraphs(block["paragraphs"])
        elif block["type"] == "table":
            pw.table(block["title"], block["headers"], block["rows"], block["col_widths"])

    out_path = SAMPLE_DIR / filename
    doc.save(str(out_path), garbage=4, deflate=True)
    page_count = doc.page_count
    doc.close()
    return out_path, planted_records, page_count


def rasterize_to_scanned(src_path: Path, dst_filename: str) -> Path:
    """Re-render a text PDF as an image-only PDF (no text layer) to simulate a scan."""
    src = fitz.open(str(src_path))
    scanned = fitz.open()
    for page in src:
        pix = page.get_pixmap(dpi=120)
        img_page = scanned.new_page(width=pix.width * 72 / 120, height=pix.height * 72 / 120)
        img_page.insert_image(img_page.rect, stream=pix.tobytes("jpg", jpg_quality=70))
    dst_path = SAMPLE_DIR / dst_filename
    scanned.save(str(dst_path), garbage=4, deflate=True)
    scanned.close()
    src.close()
    return dst_path


# ─── Shared boilerplate blocks (same client → same template, realistic reuse) ───

def recitals(client: str, vendor_full: str, vendor_address: str, scope_summary: str) -> dict:
    return {"type": "free", "paragraphs": [
        f"THIS AGREEMENT is made on the Effective Date set out above BETWEEN {client}, "
        f"acting for the Metro Line Phase-2 Expansion project (\"Client\"), of the one part, "
        f"AND {vendor_full}, a company incorporated under the Companies Act, 2013, having its "
        f"registered office at {vendor_address} (\"Contractor\"), of the other part.",
        f"WHEREAS the Client wishes to procure {scope_summary} for the Project and has selected "
        f"the Contractor pursuant to a competitive tender process; AND WHEREAS the Contractor "
        f"has represented that it possesses the skill, experience, and resources necessary to "
        f"perform the Works in accordance with the terms of this Agreement.",
        "NOW THEREFORE, in consideration of the mutual covenants contained herein, the parties "
        "agree as follows:",
    ]}


def definitions_article() -> list[dict]:
    return [
        {"type": "article", "heading": "ARTICLE 1 — DEFINITIONS AND INTERPRETATION"},
        {"type": "clause", "number": "1.1", "heading": "Definitions", "paragraphs": [
            "In this Agreement, unless the context otherwise requires: \"Agreement\" means this "
            "contract together with all Schedules annexed hereto; \"Works\" means the works, "
            "goods, or services described in Schedule A; \"Effective Date\" means the date first "
            "written above; and \"Project\" means the Metro Line Phase-2 Expansion."
        ], "planted": None},
        {"type": "clause", "number": "1.2", "heading": "Interpretation", "paragraphs": [
            "Headings are for convenience only and shall not affect interpretation. Words "
            "importing the singular include the plural and vice versa. References to statutes "
            "include any statutory modification or re-enactment then in force."
        ], "planted": None},
    ]


def tail_articles() -> list[dict]:
    return [
        {"type": "article", "heading": "ARTICLE — ASSIGNMENT AND SUBCONTRACTING"},
        {"type": "clause", "number": "A.1", "heading": "Assignment and Subcontracting", "paragraphs": [
            "Neither party may assign this Agreement or any rights or obligations hereunder "
            "without the prior written consent of the other party, save that the Client may "
            "assign this Agreement to any successor project authority without consent. "
            "Subcontracting of any material portion of the Works requires the Client's prior "
            "written approval, and the Contractor shall remain fully responsible for the acts "
            "and omissions of its subcontractors."
        ], "planted": None},
        {"type": "article", "heading": "ARTICLE — COMPLIANCE"},
        {"type": "clause", "number": "C.1", "heading": "Compliance with Laws", "paragraphs": [
            "The Contractor shall comply, and shall procure that its personnel and "
            "subcontractors comply, with all applicable laws including anti-bribery and "
            "anti-corruption laws, labour and minimum wage legislation, and applicable health, "
            "safety, and environmental regulations at the Project site. Breach of this Article "
            "shall entitle the Client to terminate this Agreement with immediate effect."
        ], "planted": None},
        {"type": "article", "heading": "ARTICLE — DISPUTE RESOLUTION"},
        {"type": "clause", "number": "D.1", "heading": "Dispute Resolution", "paragraphs": [
            "Any dispute arising out of or in connection with this Agreement shall first be "
            "referred to good-faith negotiation between the parties' senior representatives for "
            "a period of 30 days. If unresolved, the dispute shall be referred to arbitration "
            "under the Arbitration and Conciliation Act, 1996, by a sole arbitrator appointed by "
            "mutual agreement, seated in New Delhi, with proceedings conducted in English. The "
            "pendency of arbitration shall not relieve the Contractor of its obligation to "
            "continue performance of undisputed portions of the Works."
        ], "planted": None},
        {"type": "article", "heading": "ARTICLE — NOTICES"},
        {"type": "clause", "number": "N.1", "heading": "Notices", "paragraphs": [
            "All notices under this Agreement shall be in writing and delivered by hand, "
            "registered post with acknowledgment due, or email with read receipt, to the "
            "addresses specified in the Notices Schedule. Notices shall be deemed received on "
            "actual delivery, or in the case of email, on the next business day following "
            "transmission."
        ], "planted": None},
        {"type": "article", "heading": "ARTICLE — GOVERNING LAW"},
        {"type": "clause", "number": "G.1", "heading": "Governing Law", "paragraphs": [
            "This Agreement and any dispute or claim arising out of or in connection with it "
            "shall be governed by and construed in accordance with the laws of India, without "
            "regard to its conflict of laws principles."
        ], "planted": None},
        {"type": "article", "heading": "ARTICLE — MISCELLANEOUS"},
        {"type": "clause", "number": "M.1", "heading": "Entire Agreement", "paragraphs": [
            "This Agreement, together with its Schedules, constitutes the entire agreement "
            "between the parties and supersedes all prior negotiations, representations, or "
            "agreements, whether written or oral, relating to its subject matter. No amendment "
            "shall be effective unless in writing and signed by both parties. If any provision "
            "is held invalid or unenforceable, the remainder shall continue in full force and "
            "effect. This Agreement may be executed in counterparts, each an original."
        ], "planted": None},
    ]


def signature_block(client: str, vendor_full: str) -> dict:
    return {"type": "free", "paragraphs": [
        "IN WITNESS WHEREOF, the parties have executed this Agreement as of the Effective Date.",
        f"For and on behalf of {client}:        Name: ______________________   "
        f"Title: ______________________   Date: ______________________",
        f"For and on behalf of {vendor_full}:        Name: ______________________   "
        f"Title: ______________________   Date: ______________________",
    ]}


def notices_schedule(vendor_short: str, vendor_email: str) -> dict:
    return {"type": "table", "title": "SCHEDULE — NOTICE ADDRESSES AND CONTACTS",
            "headers": ["Party", "Contact", "Email", "Role"],
            "col_widths": [130, 130, 170, 105],
            "rows": [
                ["Metro Rail Corporation", "Procurement Manager", "procurement@metrorail.example.in", "Client Contact"],
                ["Metro Rail Corporation", "Project Engineer", "engineer.p2@metrorail.example.in", "Technical Contact"],
                [vendor_short, "Contracts Manager", vendor_email, "Contractor Contact"],
            ]}


CLIENT = "Metro Rail Corporation"

# ══════════════════════════════════════════════════════════════════════════
# CONTRACT 1 — BuildCorp Industries — HIGH RISK (all 6 categories)
# ══════════════════════════════════════════════════════════════════════════
def buildcorp_blocks() -> list[dict]:
    blocks = [recitals(CLIENT, "BuildCorp Industries", "45 Industrial Estate, Sector 12, "
                        "Gurgaon, Haryana 122001", "structural works")]
    blocks += definitions_article()

    blocks += [
        {"type": "article", "heading": "ARTICLE 2 — SCOPE OF WORK"},
        {"type": "clause", "number": "2.1", "heading": "Scope", "paragraphs": [
            "The Contractor shall design, supply materials for, and construct the structural "
            "works described in Schedule A, including foundations, columns, and superstructure "
            "elements for the designated Project stations, in accordance with the drawings and "
            "specifications issued by the Client's engineer."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 3 — TERM"},
        {"type": "clause", "number": "3.1", "heading": "Term", "paragraphs": [
            "This Agreement shall commence on the Effective Date and continue until the "
            "issuance of the Completion Certificate for the Works, unless earlier terminated "
            "in accordance with Article 11."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 4 — PAYMENT TERMS AND INVOICING"},
        {"type": "clause", "number": "4.1", "heading": "Invoicing", "paragraphs": [
            "The Contractor shall submit monthly invoices supported by measurement sheets "
            "certified by the Client's engineer, in the form set out in Schedule B."
        ], "planted": None},
        {"type": "clause", "number": "4.2", "heading": "Payment Due Date", "paragraphs": [
            "Payment of undisputed invoice amounts shall be due within fifteen (15) calendar "
            "days of the Client's written acceptance of the corresponding delivery milestone."
        ], "planted": {"category": "payment", "risk_tier": "medium",
                        "explanation": "A fifteen-day payment window is unusually tight for a "
                                       "contract of this value — industry norm is 30 days — "
                                       "leaving the Client's finance team little time to complete "
                                       "quality verification before funds must be released."}},
        {"type": "clause", "number": "4.3", "heading": "Mobilization Advance", "paragraphs": [
            "The Client shall pay the Contractor a mobilization advance equal to forty percent "
            "(40%) of the total Contract Price within seven (7) days of execution of this "
            "Agreement. The advance shall be adjusted against future invoices and is "
            "non-refundable in the event the Contractor fails to commence the Works, and no "
            "bank guarantee or security shall be required from the Contractor in respect of "
            "the advance."
        ], "planted": {"category": "payment", "risk_tier": "high",
                        "explanation": "A 40% upfront advance is exceptionally large for a "
                                       "construction contract (5–10% is customary) and is not "
                                       "secured by any bank guarantee — if the Contractor fails "
                                       "to perform, the Client has no instrument to recover "
                                       "nearly half the contract value."}},

        {"type": "article", "heading": "ARTICLE 5 — DELIVERY AND PERFORMANCE"},
        {"type": "clause", "number": "5.1", "heading": "Delivery Schedule", "paragraphs": [
            "Completion of each phase of the Works shall occur within a reasonable time as "
            "determined by the Contractor having regard to prevailing site conditions, and no "
            "fixed completion dates, milestone dates, or liquidated damages for delay shall "
            "apply under this Agreement."
        ], "planted": {"category": "delivery", "risk_tier": "high",
                        "explanation": "There is no enforceable delivery deadline of any kind, "
                                       "and liquidated damages for delay are expressly excluded "
                                       "— the Client has no contractual recourse if the Works "
                                       "are delayed indefinitely."}},

        {"type": "article", "heading": "ARTICLE 6 — QUALITY ASSURANCE AND WARRANTY"},
        {"type": "clause", "number": "6.1", "heading": "Inspection", "paragraphs": [
            "The Client's engineer shall have the right to inspect the Works at any reasonable "
            "time and reject any work that does not conform to the Schedule A specifications, "
            "requiring rectification by the Contractor at its own cost within 14 days."
        ], "planted": None},
        {"type": "clause", "number": "6.2", "heading": "Warranty", "paragraphs": [
            "The Contractor warrants that the Works shall be free from material defects for a "
            "period of 24 months from the date of the Completion Certificate."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 7 — LIABILITY AND INDEMNIFICATION"},
        {"type": "clause", "number": "7.1", "heading": "Limitation of Liability", "paragraphs": [
            "The Contractor's aggregate liability to the Client under or in connection with "
            "this Agreement, whether in contract, tort, or otherwise, shall in no event exceed "
            "Indian Rupees One (INR 1), regardless of the nature, cause, or extent of any loss, "
            "damage, defect, or claim."
        ], "planted": {"category": "liability", "risk_tier": "high",
                        "explanation": "Capping the Contractor's total liability at a token "
                                       "INR 1 removes essentially all financial recourse for the "
                                       "Client, no matter how severe a structural defect, delay, "
                                       "or breach turns out to be — this is a floor, not a "
                                       "ceiling, dressed up as a liability clause."}},
        {"type": "clause", "number": "7.2", "heading": "Indemnity", "paragraphs": [
            "The Contractor shall indemnify the Client against third-party claims for personal "
            "injury or property damage arising from the negligence of the Contractor's "
            "personnel at the Project site, subject to the limitation in Clause 7.1."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 8 — INSURANCE"},
        {"type": "clause", "number": "8.1", "heading": "Insurance", "paragraphs": [
            "The Contractor shall maintain, at its own cost, Contractor's All Risk insurance, "
            "third-party liability insurance of not less than INR 10,000,000 per occurrence, "
            "and workmen's compensation insurance, throughout the Works, with the Client named "
            "as co-insured, and shall furnish certificates of insurance prior to mobilization."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 9 — INTELLECTUAL PROPERTY AND CONFIDENTIALITY"},
        {"type": "clause", "number": "9.1", "heading": "Ownership and Confidentiality", "paragraphs": [
            "All drawings, specifications, structural designs, and other deliverables prepared "
            "by the Contractor in connection with the Works shall remain the sole property of "
            "the Contractor notwithstanding full payment by the Client, and the Client shall "
            "acquire no license to use, reproduce, or modify such deliverables beyond the "
            "physical structure itself. The Contractor may disclose the Client's confidential "
            "project information, including technical drawings and cost data, to any third "
            "party at its sole discretion, without the Client's consent."
        ], "planted": {"category": "ip_confidentiality", "risk_tier": "high",
                        "explanation": "The Client pays for the structural designs and drawings "
                                       "but is never granted ownership or even a usage license "
                                       "to them, and separately the Contractor is free to hand "
                                       "the Client's confidential drawings and cost data to any "
                                       "third party — including competing bidders — without "
                                       "consent."}},

        {"type": "article", "heading": "ARTICLE 10 — FORCE MAJEURE"},
        {"type": "clause", "number": "10.1", "heading": "Force Majeure", "paragraphs": [
            "A Force Majeure event shall include, without limitation, any pandemic, natural "
            "disaster, government action, act of war, labour shortage, price fluctuation in "
            "raw materials, change in the Contractor's business or financial circumstances, or "
            "any other event beyond the Contractor's reasonable control as determined by the "
            "Contractor in its sole discretion. Upon notifying a Force Majeure event, the "
            "Contractor's performance obligations, including all delivery timelines, shall be "
            "suspended for so long as the Contractor determines the event to be continuing."
        ], "planted": {"category": "force_majeure", "risk_tier": "high",
                        "explanation": "The definition sweeps in ordinary commercial risks "
                                       "(price fluctuation, labour shortage, even the "
                                       "Contractor's own financial circumstances) that a "
                                       "contractor should absorb as normal business risk — and "
                                       "the Contractor alone decides both whether the event "
                                       "qualifies and how long the suspension lasts."}},

        {"type": "article", "heading": "ARTICLE 11 — TERMINATION"},
        {"type": "clause", "number": "11.1", "heading": "Termination", "paragraphs": [
            "This Agreement shall automatically renew for successive twelve (12) month terms "
            "unless the Client provides written notice of non-renewal at least 180 days prior "
            "to the end of the then-current term. The Contractor may terminate this Agreement "
            "at any time upon 15 days' written notice for any reason or no reason. The Client "
            "may terminate only for the Contractor's uncured material breach following a "
            "90-day cure period."
        ], "planted": {"category": "termination", "risk_tier": "high",
                        "explanation": "The termination rights are entirely asymmetric: the "
                                       "Contractor can walk away on just 15 days' notice for any "
                                       "reason, while the Client is locked into an auto-renewing "
                                       "term and can only exit after a lengthy 90-day cure "
                                       "process — the Client bears all the continuity risk on "
                                       "a structural-works contract where a sudden Contractor "
                                       "exit is especially disruptive."}},
    ]

    blocks += tail_articles()
    blocks.append(signature_block(CLIENT, "BuildCorp Industries"))
    blocks.append({"type": "table", "title": "SCHEDULE A — TECHNICAL SPECIFICATIONS (SUMMARY)",
                    "headers": ["Item", "Specification", "Standard"],
                    "col_widths": [140, 260, 125],
                    "rows": [
                        ["Concrete grade", "M30 for foundations, M40 for superstructure", "IS 456:2000"],
                        ["Reinforcement steel", "Fe 500D TMT bars", "IS 1786:2008"],
                        ["Structural steel", "Grade E250 sections", "IS 2062:2011"],
                        ["Welding", "Shielded metal arc welding, certified welders only", "IS 816:1969"],
                        ["Formwork", "Steel/ply formwork, tolerance ±5mm", "IS 14687:1999"],
                    ]})
    blocks.append({"type": "table", "title": "SCHEDULE B — PAYMENT MILESTONES",
                    "headers": ["Milestone", "Description", "% of Value"],
                    "col_widths": [90, 340, 95],
                    "rows": [
                        ["M1", "Mobilization advance (see Clause 4.3)", "40%"],
                        ["M2", "Foundation works complete", "20%"],
                        ["M3", "Superstructure erection complete", "25%"],
                        ["M4", "Final inspection and Completion Certificate", "15%"],
                    ]})
    blocks.append(notices_schedule("BuildCorp Industries", "contracts@buildcorp.in"))
    return blocks


# ══════════════════════════════════════════════════════════════════════════
# CONTRACT 2 — SteelPro Solutions — MEDIUM RISK
# ══════════════════════════════════════════════════════════════════════════
def steelpro_blocks() -> list[dict]:
    blocks = [recitals(CLIENT, "SteelPro Solutions", "Plot 78, MIDC Ranjangaon, Pune, "
                        "Maharashtra 412220", "steel supply")]
    blocks += definitions_article()

    blocks += [
        {"type": "article", "heading": "ARTICLE 2 — SCOPE OF SUPPLY"},
        {"type": "clause", "number": "2.1", "heading": "Scope of Supply", "paragraphs": [
            "The Supplier shall supply hot-rolled steel coils, TMT bars, and structural "
            "sections as ordered from time to time under this Agreement, in accordance with "
            "the IS specifications referenced in Schedule A."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 3 — TERM"},
        {"type": "clause", "number": "3.1", "heading": "Term", "paragraphs": [
            "This Agreement shall remain in effect for 24 months from the Effective Date, "
            "unless terminated earlier in accordance with Article 8."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 4 — PAYMENT AND PRICING"},
        {"type": "clause", "number": "4.1", "heading": "Payment", "paragraphs": [
            "Payment shall be made within 30 days of invoice receipt, supported by delivery "
            "challans and quality test certificates. Late payments beyond 30 days shall accrue "
            "interest at 1.5% per month in favour of the Supplier."
        ], "planted": None},
        {"type": "clause", "number": "4.2", "heading": "Price Escalation", "paragraphs": [
            "The unit rates set out in Schedule B shall be subject to escalation at the "
            "Supplier's discretion to reflect fluctuations in raw material costs, freight, and "
            "statutory levies, without any cap on the amount or frequency of such escalation, "
            "and the Client shall accept revised invoices reflecting the escalated rates for "
            "all Goods delivered after the date of any such revision."
        ], "planted": {"category": "payment", "risk_tier": "high",
                        "explanation": "An uncapped, supplier-discretion price-escalation "
                                       "clause means the Client has no budget certainty at all "
                                       "— the Supplier can revise prices upward at will with "
                                       "no ceiling and no independent index requirement."}},

        {"type": "article", "heading": "ARTICLE 5 — DELIVERY"},
        {"type": "clause", "number": "5.1", "heading": "Delivery and Liquidated Damages", "paragraphs": [
            "Delivery shall occur to the site specified in each purchase order in accordance "
            "with the dates set out therein. Liquidated damages for late delivery shall be "
            "0.5% of the delayed shipment value per week, capped at 10% of the shipment value."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 6 — QUALITY AND INSPECTION"},
        {"type": "clause", "number": "6.1", "heading": "Inspection Rights", "paragraphs": [
            "The Client may inspect Goods at the Supplier's facility prior to dispatch, and "
            "may reject any batch that fails to meet the specifications in Schedule A."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 7 — LIABILITY"},
        {"type": "clause", "number": "7.1", "heading": "Liability", "paragraphs": [
            "The Supplier's aggregate liability under this Agreement shall not exceed two (2) "
            "times the value of the purchase order giving rise to the claim, save in respect "
            "of claims for death or personal injury, which shall be unlimited."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 8 — TERMINATION"},
        {"type": "clause", "number": "8.1", "heading": "Termination", "paragraphs": [
            "Either party may terminate this Agreement with 60 days written notice for "
            "convenience, or immediately for material breach following a 30-day cure period."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 9 — FORCE MAJEURE"},
        {"type": "clause", "number": "9.1", "heading": "Force Majeure", "paragraphs": [
            "In the event of force majeure, both parties shall be excused from performance for "
            "the duration of the event. Either party may terminate if force majeure extends "
            "beyond 90 days."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 10 — INTELLECTUAL PROPERTY AND CONFIDENTIALITY"},
        {"type": "clause", "number": "10.1", "heading": "Confidentiality and Joint IP", "paragraphs": [
            "Each party shall keep confidential the other's proprietary information disclosed "
            "under this Agreement for a period of two years following termination, subject to "
            "customary exceptions. Any technical specifications or drawings jointly developed "
            "by the parties in connection with a custom order shall be jointly owned, and "
            "either party may use, license, or disclose such jointly-owned material to third "
            "parties without the other's consent or any obligation to account for resulting "
            "revenue."
        ], "planted": {"category": "ip_confidentiality", "risk_tier": "medium",
                        "explanation": "The confidentiality term itself is standard, but the "
                                       "joint-ownership provision lets either party license or "
                                       "hand jointly developed technical material to a third "
                                       "party — potentially a competitor — without the "
                                       "other party's consent and without sharing any resulting "
                                       "revenue."}},
    ]

    blocks += tail_articles()
    blocks.append(signature_block(CLIENT, "SteelPro Solutions"))
    blocks.append({"type": "table", "title": "SCHEDULE A — TECHNICAL SPECIFICATIONS (SUMMARY)",
                    "headers": ["Item", "Specification", "Standard"],
                    "col_widths": [140, 260, 125],
                    "rows": [
                        ["TMT bars", "Fe 500D, 8mm–32mm dia", "IS 1786:2008"],
                        ["Hot-rolled coils", "2mm–6mm thickness", "IS 10748:2004"],
                        ["Structural sections", "Angles, channels, beams", "IS 2062:2011"],
                    ]})
    blocks.append({"type": "table", "title": "SCHEDULE B — INDICATIVE UNIT RATES",
                    "headers": ["Product", "Unit", "Rate (INR)"],
                    "col_widths": [230, 90, 205],
                    "rows": [
                        ["TMT bars Fe 500D", "per MT", "58,500 (subject to Clause 4.2 escalation)"],
                        ["Hot-rolled coil", "per MT", "52,000 (subject to Clause 4.2 escalation)"],
                        ["Structural sections", "per MT", "61,200 (subject to Clause 4.2 escalation)"],
                    ]})
    blocks.append(notices_schedule("SteelPro Solutions", "bids@steelpro.in"))
    return blocks


# ══════════════════════════════════════════════════════════════════════════
# CONTRACT 3 — TechVentures Engineering — LOW RISK (one minor issue)
# ══════════════════════════════════════════════════════════════════════════
def techventures_blocks() -> list[dict]:
    blocks = [recitals(CLIENT, "TechVentures Engineering", "12/A Knowledge Park, Noida, "
                        "UP 201309", "electrical distribution works")]
    blocks += definitions_article()

    blocks += [
        {"type": "article", "heading": "ARTICLE 2 — SCOPE OF WORK"},
        {"type": "clause", "number": "2.1", "heading": "Scope", "paragraphs": [
            "The Provider shall design, supply, and commission low-voltage electrical "
            "distribution systems for the Project stations as described in Schedule A."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 3 — TERM"},
        {"type": "clause", "number": "3.1", "heading": "Term", "paragraphs": [
            "This Agreement shall commence on the Effective Date and continue until "
            "commissioning of all systems described in Schedule A, unless earlier terminated "
            "under Article 7."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 4 — PAYMENT TERMS"},
        {"type": "clause", "number": "4.1", "heading": "Payment", "paragraphs": [
            "Payment shall be due within 30 business days of invoice submission via electronic "
            "transfer. Late payment interest at the RBI base rate plus 2%."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 5 — DELIVERY AND SERVICE LEVELS"},
        {"type": "clause", "number": "5.1", "heading": "Service Level Agreement", "paragraphs": [
            "The Provider targets 99% on-time delivery against the schedule in Schedule A. "
            "Liquidated damages of 0.25% per week apply for delay, capped at 5% of the "
            "applicable order value."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 6 — LIABILITY"},
        {"type": "clause", "number": "6.1", "heading": "Liability", "paragraphs": [
            "The Provider's total liability shall not exceed the fees paid by the Client in "
            "the twelve months preceding the claim. Neither party shall be liable for indirect "
            "or consequential damages."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 7 — TERMINATION"},
        {"type": "clause", "number": "7.1", "heading": "Termination", "paragraphs": [
            "Either party may terminate with 30 days written notice. Upon termination, the "
            "Provider shall deliver all work product completed to date."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 8 — FORCE MAJEURE"},
        {"type": "clause", "number": "8.1", "heading": "Force Majeure", "paragraphs": [
            "Force majeure excuses both parties for the duration of the event. If the event "
            "exceeds 60 days, either party may terminate with a prorated refund of prepaid "
            "fees."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 9 — INTELLECTUAL PROPERTY AND CONFIDENTIALITY"},
        {"type": "clause", "number": "9.1", "heading": "Ownership and Background IP", "paragraphs": [
            "All deliverables created specifically for the Client under this Agreement, "
            "including as-built drawings and commissioning reports, shall be assigned to the "
            "Client upon full payment. The Provider's pre-existing background intellectual "
            "property, including proprietary control-panel designs and firmware incorporated "
            "into the deliverables, shall remain the Provider's property, and this Agreement "
            "does not specify any license granting the Client the right to continue using, "
            "maintaining, or modifying systems that incorporate such background IP after the "
            "engagement ends."
        ], "planted": {"category": "ip_confidentiality", "risk_tier": "medium",
                        "explanation": "Ownership of the project-specific deliverables is "
                                       "clean, but the clause is silent on licensing the "
                                       "Provider's background IP (control-panel designs, "
                                       "firmware) embedded in the delivered systems — without "
                                       "an explicit license, the Client's long-term right to "
                                       "maintain or modify its own electrical systems is legally "
                                       "ambiguous."}},
    ]

    blocks += tail_articles()
    blocks.append(signature_block(CLIENT, "TechVentures Engineering"))
    blocks.append({"type": "table", "title": "SCHEDULE A — TECHNICAL SPECIFICATIONS (SUMMARY)",
                    "headers": ["Item", "Specification", "Standard"],
                    "col_widths": [140, 260, 125],
                    "rows": [
                        ["LV switchgear", "415V, 50Hz, TPN distribution boards", "IS/IEC 61439"],
                        ["Cabling", "XLPE armoured cable, fire-retardant", "IS 7098"],
                        ["Earthing", "Pipe earthing per station, tested <1Ω", "IS 3043:2018"],
                    ]})
    blocks.append(notices_schedule("TechVentures Engineering", "procurement@techventures.in"))
    return blocks


# ══════════════════════════════════════════════════════════════════════════
# EDGE CASE 1 — ElectraPower Systems — short maintenance addendum,
# rendered as an image-only "scanned" PDF (OCR fallback test, T-104)
# ══════════════════════════════════════════════════════════════════════════
def electrapower_blocks() -> list[dict]:
    blocks = [recitals(CLIENT, "ElectraPower Systems", "B-52 Okhla Industrial Area Phase-2, "
                        "New Delhi 110020", "electrical maintenance services")]
    blocks += [
        {"type": "article", "heading": "ARTICLE 1 — SCOPE OF MAINTENANCE"},
        {"type": "clause", "number": "1.1", "heading": "Scope", "paragraphs": [
            "The Contractor shall provide preventive and corrective maintenance for electrical "
            "distribution equipment installed at the Project stations, on a quarterly "
            "inspection cycle, as described in the attached scope note."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 2 — LIABILITY"},
        {"type": "clause", "number": "2.1", "heading": "Liability", "paragraphs": [
            "The Contractor's aggregate liability under this Agreement shall not exceed the "
            "total value of the applicable purchase order. Neither party shall be liable for "
            "indirect, incidental, or consequential damages."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 3 — PAYMENT TERMS"},
        {"type": "clause", "number": "3.1", "heading": "Payment", "paragraphs": [
            "Payment shall be made within 45 days of invoice submission. No retention or "
            "holdback shall be applied to any invoice, irrespective of outstanding punch-list "
            "items or unresolved inspection findings at the time of payment."
        ], "planted": {"category": "payment", "risk_tier": "medium",
                        "explanation": "With no retention withheld against unresolved "
                                       "inspection findings, once an invoice ages 45 days the "
                                       "Client loses its main financial leverage to compel the "
                                       "Contractor to complete outstanding defect-rectification "
                                       "items."}},

        {"type": "article", "heading": "ARTICLE 4 — TERMINATION"},
        {"type": "clause", "number": "4.1", "heading": "Termination", "paragraphs": [
            "Either party may terminate this Agreement with 30 days written notice. Outstanding "
            "purchase orders shall be completed under the terms of this Agreement."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 5 — GOVERNING LAW"},
        {"type": "clause", "number": "5.1", "heading": "Governing Law", "paragraphs": [
            "This Agreement is governed by the laws of India, with courts at New Delhi having "
            "exclusive jurisdiction."
        ], "planted": None},
    ]
    blocks.append(signature_block(CLIENT, "ElectraPower Systems"))
    return blocks


# ══════════════════════════════════════════════════════════════════════════
# EDGE CASE 2 — ConcreteWorks Ltd — 40+ page master framework agreement.
# Gets long the way real infra contracts do: large schedules (BOQ, drawing
# register, subcontractor list), not padded prose.
# ══════════════════════════════════════════════════════════════════════════
def _generate_boq_rows(n: int, rng: random.Random) -> list[list[str]]:
    zones = ["Station 3 Concourse", "Station 3 Platform", "Station 4 Concourse",
             "Station 4 Platform", "Viaduct Span 12-18", "Viaduct Span 19-25",
             "Depot Yard Slab", "Entry Plaza A", "Entry Plaza B", "Underpass 2"]
    items = ["PCC bed below foundation", "RCC footing M30", "RCC column M40",
             "RCC beam M40", "RCC slab M35", "Retaining wall M35",
             "Waterproofing membrane", "Expansion joint filler", "Precast parapet unit",
             "Kerb and channel", "Grouting of construction joint", "Reinforcement fabrication Fe500D",
             "Formwork - column", "Formwork - slab soffit", "Curing compound application"]
    units = ["Cum", "Sqm", "Rmt", "Nos", "Kg", "Ton"]
    rows = []
    for i in range(1, n + 1):
        zone = zones[i % len(zones)]
        item = items[i % len(items)]
        unit = units[i % len(units)]
        qty = rng.randint(5, 480)
        rate = rng.randint(320, 9800)
        amount = qty * rate
        rows.append([f"CW-BOQ-{i:04d}", f"{item} — {zone}", unit, str(qty),
                     f"{rate:,}", f"{amount:,}"])
    return rows


def _generate_drawing_register(n: int, rng: random.Random) -> list[list[str]]:
    titles = ["Foundation Layout", "Column Schedule", "Beam Reinforcement Detail",
              "Slab Reinforcement Detail", "Retaining Wall Section", "Waterproofing Detail",
              "Expansion Joint Detail", "Rebar Bending Schedule", "Formwork Shop Drawing",
              "Site Grading Plan"]
    revs = ["A", "B", "C", "D"]
    statuses = ["Approved for Construction", "Under Review", "Superseded", "Issued for Tender"]
    rows = []
    for i in range(1, n + 1):
        rows.append([f"MRC-P2-CW-{i:04d}", titles[i % len(titles)] + f" — Sheet {i}",
                     revs[i % len(revs)], statuses[i % len(statuses)]])
    return rows


def _generate_subcontractors(n: int, rng: random.Random) -> list[list[str]]:
    trades = ["Formwork", "Rebar Fixing", "Concrete Pumping", "Waterproofing",
              "Scaffolding", "Surveying", "Curing & Finishing", "Demolition"]
    rows = []
    for i in range(1, n + 1):
        rows.append([f"SC-{i:03d}", f"Approved Subcontractor {i:03d}", trades[i % len(trades)],
                     f"REG-{10000 + i}"])
    return rows


def _generate_sla_matrix(n: int, rng: random.Random) -> list[list[str]]:
    metrics = ["Concrete cube test pass rate", "Rebar placement tolerance", "Slump test compliance",
               "Curing duration compliance", "Formwork stripping time compliance",
               "Safety incident rate", "Housekeeping audit score", "Survey checkpoint accuracy"]
    rows = []
    for i in range(1, n + 1):
        metric = metrics[i % len(metrics)]
        target = f"{rng.randint(92, 99)}%"
        rows.append([f"SLA-{i:03d}", metric, target, "Monthly site audit", "0.5% of monthly value"])
    return rows


def concreteworks_blocks() -> list[dict]:
    rng = random.Random(42)  # deterministic / idempotent generation

    blocks = [recitals(CLIENT, "ConcreteWorks Ltd", "Survey No 234, Hosur Road, Bangalore, "
                        "Karnataka 560100", "concrete works supply and installation services")]
    blocks += definitions_article()

    blocks += [
        {"type": "article", "heading": "ARTICLE 2 — SCOPE OF WORK"},
        {"type": "clause", "number": "2.1", "heading": "Scope", "paragraphs": [
            "The Contractor shall supply, place, and finish concrete works across the station "
            "and viaduct zones listed in Schedule B (Bill of Quantities), in accordance with "
            "the drawings listed in the Drawing Register (Schedule C) and the specifications "
            "in Schedule A."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 3 — TERM"},
        {"type": "clause", "number": "3.1", "heading": "Term", "paragraphs": [
            "This Agreement shall commence on the Effective Date and continue until issuance "
            "of the Defects Liability Certificate for the final zone handed over, unless "
            "earlier terminated under Article 9."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 4 — PAYMENT TERMS"},
        {"type": "clause", "number": "4.1", "heading": "Invoicing and Payment", "paragraphs": [
            "The Contractor shall submit monthly invoices against measured quantities per "
            "Schedule B. Payment shall be made within 30 days of certification by the Client's "
            "engineer."
        ], "planted": None},
        {"type": "clause", "number": "4.2", "heading": "Payment Prior to Curing Verification", "paragraphs": [
            "The Client shall pay 100% of the value of concrete materials and placement upon "
            "delivery and placement at site, prior to any inspection or verification of curing "
            "outcomes, with no retention withheld for defects that may arise during or after "
            "the curing period."
        ], "planted": {"category": "payment", "risk_tier": "high",
                        "explanation": "Paying the full value before curing-related defects "
                                       "(cracking, insufficient strength) can even be detected "
                                       "removes the Client's financial leverage to enforce "
                                       "remediation — a large share of contract value is "
                                       "disbursed before quality is verifiable."}},

        {"type": "article", "heading": "ARTICLE 5 — DELIVERY AND PROGRAMME"},
        {"type": "clause", "number": "5.1", "heading": "Programme", "paragraphs": [
            "The Contractor shall complete each zone in accordance with the milestone dates in "
            "Schedule D. Liquidated damages for delay shall be 0.4% of the affected zone's "
            "value per week, capped at 8% of that zone's value."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 6 — QUALITY ASSURANCE"},
        {"type": "clause", "number": "6.1", "heading": "Testing and Inspection", "paragraphs": [
            "The Contractor shall conduct cube testing and slump testing per zone in "
            "accordance with the metrics in Schedule F (SLA Matrix), with results submitted to "
            "the Client's engineer within 48 hours of each pour."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 7 — LIABILITY"},
        {"type": "clause", "number": "7.1", "heading": "Liability", "paragraphs": [
            "The Contractor's aggregate liability under this Agreement shall not exceed two "
            "(2) times the total Contract Price, save in respect of claims for death or "
            "personal injury, which shall be unlimited."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 8 — FORCE MAJEURE"},
        {"type": "clause", "number": "8.1", "heading": "Force Majeure", "paragraphs": [
            "Force Majeure includes ordinary seasonal monsoon rainfall and any resulting site "
            "inaccessibility, for which the Contractor's performance obligations shall be "
            "suspended for the full duration of the monsoon season each year, without "
            "requiring any advance notice to the Client."
        ], "planted": {"category": "force_majeure", "risk_tier": "medium",
                        "explanation": "Monsoon rainfall in this region is a foreseeable, "
                                       "recurring seasonal event, not an extraordinary "
                                       "circumstance — treating an entire annual season as "
                                       "automatic force majeure, without even requiring notice, "
                                       "gives the Contractor a standing excuse for months of "
                                       "schedule slippage every year."}},

        {"type": "article", "heading": "ARTICLE 9 — TERMINATION"},
        {"type": "clause", "number": "9.1", "heading": "Termination", "paragraphs": [
            "Either party may terminate this Agreement with 60 days written notice for "
            "convenience, or immediately for material breach following a 30-day cure period."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 10 — INTELLECTUAL PROPERTY AND CONFIDENTIALITY"},
        {"type": "clause", "number": "10.1", "heading": "Ownership and Confidentiality", "paragraphs": [
            "All method statements, mix designs, and as-built records prepared for the Project "
            "shall be assigned to the Client upon payment. Each party shall keep the other's "
            "confidential information confidential for the duration of this Agreement and five "
            "years thereafter."
        ], "planted": None},

        {"type": "article", "heading": "ARTICLE 11 — INSURANCE"},
        {"type": "clause", "number": "11.1", "heading": "Insurance", "paragraphs": [
            "The Contractor shall maintain Contractor's All Risk insurance and third-party "
            "liability insurance of not less than INR 15,000,000 per occurrence for the "
            "duration of the Works, with certificates furnished prior to mobilization on each "
            "zone."
        ], "planted": None},
    ]

    blocks += tail_articles()
    blocks.append(signature_block(CLIENT, "ConcreteWorks Ltd"))

    # ── Large schedules — this is what makes a real infra framework agreement long ──
    blocks.append({"type": "table", "title": "SCHEDULE A — TECHNICAL SPECIFICATIONS",
                    "headers": ["Item", "Specification", "Standard"],
                    "col_widths": [140, 260, 125],
                    "rows": [
                        ["Concrete grade (foundation)", "M30, slump 100–125mm", "IS 456:2000"],
                        ["Concrete grade (superstructure)", "M40, slump 75–100mm", "IS 456:2000"],
                        ["Reinforcement", "Fe 500D TMT, min cover per drawing", "IS 1786:2008"],
                        ["Curing", "Minimum 14 days wet curing or approved compound", "IS 456:2000"],
                        ["Cube testing", "1 set per 50 cum or per pour, whichever is less", "IS 516:1959"],
                        ["Waterproofing", "APP-modified bitumen membrane, 3mm", "IS 15477:2004"],
                        ["Formwork tolerance", "±5mm on all exposed faces", "IS 14687:1999"],
                        ["Construction joints", "Located and detailed per structural drawings only", "IS 456:2000"],
                        ["Expansion joints", "Per drawing spacing, filled with approved sealant", "IRC:SP:14"],
                        ["Rebar lap length", "As per structural drawing, min 50D unless noted", "IS 456:2000"],
                        ["Surface finish", "Fair-face finish, Class F3 on exposed surfaces", "IS 456:2000"],
                        ["Admixtures", "Approved plasticizers only, per mix design", "IS 9103:1999"],
                        ["Aggregate", "20mm graded, sourced from approved quarry list", "IS 383:2016"],
                        ["Cement", "OPC 43 grade or PPC per mix design", "IS 269:2015 / IS 1489"],
                        ["Water quality", "Potable water only, tested quarterly", "IS 456:2000"],
                    ]})
    blocks.append({"type": "table", "title": "SCHEDULE B — BILL OF QUANTITIES",
                    "headers": ["Item Code", "Description", "Unit", "Qty", "Rate (INR)", "Amount (INR)"],
                    "col_widths": [75, 235, 40, 45, 65, 80],
                    "rows": _generate_boq_rows(1300, rng)})
    blocks.append({"type": "table", "title": "SCHEDULE C — DRAWING REGISTER",
                    "headers": ["Drawing No.", "Title", "Rev", "Status"],
                    "col_widths": [130, 280, 45, 140],
                    "rows": _generate_drawing_register(500, rng)})
    blocks.append({"type": "table", "title": "SCHEDULE D — PAYMENT AND PROGRAMME MILESTONES",
                    "headers": ["Milestone", "Zone", "% of Zone Value", "Target Week"],
                    "col_widths": [90, 250, 100, 105],
                    "rows": [[f"D-{i:02d}", f"{['Station 3 Concourse', 'Station 3 Platform', 'Station 4 Concourse', 'Station 4 Platform', 'Viaduct Span 12-18', 'Viaduct Span 19-25', 'Depot Yard Slab', 'Entry Plaza A', 'Entry Plaza B', 'Underpass 2'][i % 10]} — Pour {i // 10 + 1}",
                              f"{rng.randint(3, 12)}%", f"Week {i + 2}"] for i in range(1, 81)]})
    blocks.append({"type": "table", "title": "SCHEDULE E — APPROVED SUBCONTRACTORS LIST",
                    "headers": ["Code", "Subcontractor", "Trade", "Registration No."],
                    "col_widths": [60, 220, 160, 155],
                    "rows": _generate_subcontractors(200, rng)})
    blocks.append({"type": "table", "title": "SCHEDULE F — SERVICE LEVEL / QUALITY METRICS MATRIX",
                    "headers": ["Code", "Metric", "Target", "Measurement", "Penalty"],
                    "col_widths": [55, 190, 60, 150, 140],
                    "rows": _generate_sla_matrix(150, rng)})
    blocks.append(notices_schedule("ConcreteWorks Ltd", "sales@concreteworks.in"))
    return blocks


def main():
    manifest = {"risk_framing_note": (
        "All planted risks are scored from the CLIENT's (buyer's, Metro Rail Corporation's) "
        "perspective: a risk clause is one that leaves the party PAYING for the work exposed "
        "(e.g. a vendor liability cap that is too low, a vendor termination right with no "
        "matching client right, an overbroad force-majeure definition, a vague delivery "
        "commitment, an IP/confidentiality term that doesn't protect the client, or a payment "
        "structure that removes the client's financial leverage). This is the opposite of "
        "flagging clauses that merely disadvantage the vendor."
    ), "contracts": []}

    jobs = [
        ("BuildCorp_Structural_Contract_2026.pdf",
         ["STRUCTURAL WORKS CONTRACT AGREEMENT",
          "Between: Metro Rail Corporation (\"Client\") and BuildCorp Industries (\"Contractor\")",
          "Project: Metro Line Phase-2 Expansion",
          "Effective Date: 15 January 2026    |    Contract Value: INR 4,500,000"],
         buildcorp_blocks(), "BuildCorp Industries", "high", None),
        ("SteelPro_Supply_Agreement_2026.pdf",
         ["STEEL SUPPLY AGREEMENT",
          "Between: Metro Rail Corporation (\"Client\") and SteelPro Solutions (\"Supplier\")",
          "Project: Metro Line Phase-2 Expansion",
          "Effective Date: 20 January 2026    |    Contract Value: INR 2,800,000"],
         steelpro_blocks(), "SteelPro Solutions", "medium", None),
        ("TechVentures_Electrical_Contract_2026.pdf",
         ["ELECTRICAL WORKS CONTRACT",
          "Between: Metro Rail Corporation (\"Client\") and TechVentures Engineering (\"Provider\")",
          "Project: Metro Line Phase-2 Expansion",
          "Effective Date: 01 February 2026    |    Contract Value: INR 1,500,000"],
         techventures_blocks(), "TechVentures Engineering", "low", None),
    ]

    for filename, title_lines, blocks, vendor, risk_band, note in jobs:
        path, planted, pages = render_document(filename, title_lines[0], title_lines, blocks)
        (UPLOADS_DIR / filename).write_bytes(path.read_bytes())
        manifest["contracts"].append({
            "filename": filename, "vendor": vendor, "risk_band": risk_band,
            "page_count": pages, "planted_risks": planted,
        })
        print(f"[ok] {filename}  ({len(planted)} planted risks, {pages} pages, "
              f"{path.stat().st_size} bytes)")

    # Edge case 1: scanned / OCR fallback
    edge_text_name = "_ElectraPower_source_text.pdf"
    edge_path, edge_planted, _ = render_document(
        edge_text_name, "ELECTRICAL MAINTENANCE CONTRACT",
        ["ELECTRICAL MAINTENANCE CONTRACT",
         "Between: Metro Rail Corporation (\"Client\") and ElectraPower Systems (\"Contractor\")",
         "Project: Metro Line Phase-2 Expansion",
         "Effective Date: 10 February 2026    |    Contract Value: INR 2,100,000"],
        electrapower_blocks())
    scanned_filename = "ElectraPower_Maintenance_Contract_2026_scanned.pdf"
    scanned_path = rasterize_to_scanned(edge_path, scanned_filename)
    edge_path.unlink()
    (UPLOADS_DIR / scanned_filename).write_bytes(scanned_path.read_bytes())
    scanned_pages = fitz.open(str(scanned_path)).page_count
    manifest["contracts"].append({
        "filename": scanned_filename, "vendor": "ElectraPower Systems", "risk_band": "low",
        "page_count": scanned_pages,
        "edge_case": "scanned_no_text_layer — exercises Tesseract OCR fallback (T-104 AC)",
        "planted_risks": edge_planted,
    })
    print(f"[ok] {scanned_filename}  ({len(edge_planted)} planted risks, "
          f"{scanned_pages} pages, scanned/image-only)")

    # Edge case 2: 40+ page framework agreement
    long_filename = "ConcreteWorks_Framework_Agreement_2026.pdf"
    long_path, long_planted, long_pages = render_document(
        long_filename, "MASTER FRAMEWORK AGREEMENT — CONCRETE WORKS",
        ["MASTER FRAMEWORK AGREEMENT FOR CONCRETE WORKS SUPPLY AND INSTALLATION SERVICES",
         "Between: Metro Rail Corporation (\"Client\") and ConcreteWorks Ltd (\"Contractor\")",
         "Project: Metro Line Phase-2 Expansion",
         "Effective Date: 25 January 2026    |    Contract Value: INR 3,200,000"],
        concreteworks_blocks())
    (UPLOADS_DIR / long_filename).write_bytes(long_path.read_bytes())
    manifest["contracts"].append({
        "filename": long_filename, "vendor": "ConcreteWorks Ltd", "risk_band": "medium",
        "page_count": long_pages,
        "edge_case": f"long_form ({long_pages} pages) — exercises segmentation/extraction "
                     f"at scale (T-104/T-105 AC: 40+ page contract)",
        "planted_risks": long_planted,
    })
    print(f"[ok] {long_filename}  ({len(long_planted)} planted risks, {long_pages} pages)")
    if long_pages < 40:
        print(f"[warn] ConcreteWorks contract is only {long_pages} pages — bump row counts "
              f"in concreteworks_blocks() schedules to exceed 40.")

    manifest_path = GT_DIR / "planted_risks.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n[ok] Manifest written to {manifest_path}")

    total_planted = sum(len(c["planted_risks"]) for c in manifest["contracts"])
    categories = sorted({r["category"] for c in manifest["contracts"] for r in c["planted_risks"]})
    print(f"[ok] {len(manifest['contracts'])} contracts, {total_planted} planted risks total")
    print(f"[ok] Categories covered: {categories}")


if __name__ == "__main__":
    main()
