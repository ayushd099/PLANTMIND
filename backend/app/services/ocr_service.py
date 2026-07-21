"""
OCR extraction for scanned images and scanned PDF pages, using pytesseract.
"""
import logging
from pathlib import Path

import pytesseract
from PIL import Image

from app.core.config import settings

logger = logging.getLogger(__name__)

if settings.TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD


def extract_text_from_image(image_path: Path) -> str:
    """Run Tesseract OCR on a single image file and return cleaned text."""
    try:
        img = Image.open(image_path)
        # Basic pre-processing: convert to grayscale for a cleaner OCR pass
        img = img.convert("L")
        text = pytesseract.image_to_string(img)
        return _clean_ocr_text(text)
    except Exception as exc:
        logger.error("OCR failed for %s: %s", image_path, exc)
        raise RuntimeError(f"OCR extraction failed: {exc}") from exc


def extract_text_from_pdf_via_ocr(pdf_path: Path) -> str:
    """
    Fallback path for scanned PDFs with no embedded text layer:
    rasterize each page with pdf2image, then OCR each page image.
    """
    from pdf2image import convert_from_path

    try:
        pages = convert_from_path(str(pdf_path), dpi=250)
    except Exception as exc:
        logger.error("PDF rasterization failed for %s: %s", pdf_path, exc)
        raise RuntimeError(
            "Could not rasterize PDF for OCR. Ensure poppler-utils is installed."
        ) from exc

    texts = []
    for i, page in enumerate(pages):
        page = page.convert("L")
        texts.append(f"--- Page {i + 1} ---\n{pytesseract.image_to_string(page)}")
    return _clean_ocr_text("\n".join(texts))


def _clean_ocr_text(raw: str) -> str:
    """Collapse excess whitespace / broken line noise typical of OCR output."""
    lines = [ln.strip() for ln in raw.splitlines()]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)
