"""T-104: Text Extraction Pipeline -- native-text extraction via PyMuPDF, with a
per-page Tesseract OCR fallback for scanned pages.

Design: native extraction is always tried first (fast, exact characters, no
guessing). A page only falls back to OCR if its native text is suspiciously
empty -- e.g. a scanned page, or a signature page that's just an image. This
means a single contract can be part-native, part-OCR; the fallback decision is
per-page, not per-document, since real contracts mix typed pages with scanned
signature/stamp pages.

Page boundaries are preserved in the returned text as `\\f` (form feed, the
classic plain-text "new page" marker) so that a later stage (T-105 clause
segmentation) can recover which page a piece of text came from via
`text.split("\\f")`, without needing a separate per-page table.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

import fitz  # PyMuPDF
import pytesseract
from PIL import Image

PAGE_MARKER = "\f"

# A native-text page with real content easily clears this; a scanned page
# with no text layer returns empty or near-empty native text.
MIN_NATIVE_CHARS_PER_PAGE = 20

OCR_RENDER_DPI = 300


class PDFExtractionError(Exception):
    """Raised for empty/corrupt PDFs that can't be opened or contain no pages."""


@dataclass
class ExtractionResult:
    text: str
    page_count: int
    ocr_page_count: int


def _extract_native_page_text(page: fitz.Page) -> str:
    return page.get_text().strip()


def _extract_ocr_page_text(page: fitz.Page) -> str:
    pixmap = page.get_pixmap(dpi=OCR_RENDER_DPI)
    image = Image.open(io.BytesIO(pixmap.tobytes("png")))
    return pytesseract.image_to_string(image).strip()


def extract_text(file_path: str) -> ExtractionResult:
    try:
        doc = fitz.open(file_path)
    except Exception as exc:  # PyMuPDF raises its own error types for corrupt files
        raise PDFExtractionError(f"Could not open PDF: {exc}") from exc

    if doc.page_count == 0:
        doc.close()
        raise PDFExtractionError("PDF has no pages")

    page_texts: list[str] = []
    ocr_page_count = 0

    for page in doc:
        native_text = _extract_native_page_text(page)
        if len(native_text) >= MIN_NATIVE_CHARS_PER_PAGE:
            page_texts.append(native_text)
        else:
            ocr_text = _extract_ocr_page_text(page)
            page_texts.append(ocr_text)
            ocr_page_count += 1

    doc.close()

    full_text = PAGE_MARKER.join(page_texts)
    if not full_text.strip():
        raise PDFExtractionError("No extractable text found on any page (native or OCR)")

    return ExtractionResult(text=full_text, page_count=len(page_texts), ocr_page_count=ocr_page_count)
