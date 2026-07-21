"""
Core document-processing pipeline:
  1. Detect file type
  2. Extract raw text (native parsers first, OCR fallback for scans/images)
  3. Clean text
  4. Chunk text for embedding
Used by the /documents API to turn an uploaded file into indexed knowledge.
"""
import logging
import re
from pathlib import Path
from typing import List, Tuple

import pandas as pd
from pypdf import PdfReader
from docx import Document as DocxDocument

from app.core.config import settings
from app.models.document import DocumentType
from app.services import ocr_service

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}


def detect_doc_type(filename: str) -> DocumentType:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return DocumentType.PDF
    if ext == ".docx":
        return DocumentType.DOCX
    if ext in IMAGE_EXTENSIONS:
        return DocumentType.IMAGE
    if ext == ".csv":
        return DocumentType.CSV
    if ext == ".txt":
        return DocumentType.TXT
    raise ValueError(f"Unsupported file type: {ext}")


def extract_text(file_path: Path, doc_type: DocumentType) -> Tuple[str, int, bool]:
    """
    Returns (extracted_text, page_count, ocr_used)
    """
    if doc_type == DocumentType.PDF:
        return _extract_pdf(file_path)
    if doc_type == DocumentType.DOCX:
        return _extract_docx(file_path)
    if doc_type == DocumentType.IMAGE:
        text = ocr_service.extract_text_from_image(file_path)
        return text, 1, True
    if doc_type == DocumentType.CSV:
        return _extract_csv(file_path)
    if doc_type == DocumentType.TXT:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        return clean_text(text), 1, False
    raise ValueError(f"No extractor implemented for {doc_type}")


def _extract_pdf(file_path: Path) -> Tuple[str, int, bool]:
    reader = PdfReader(str(file_path))
    page_count = len(reader.pages)
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        text_parts.append(page_text)
    combined = "\n".join(text_parts)

    # Heuristic: if native extraction yielded very little text, this is
    # probably a scanned PDF -> fall back to OCR.
    if len(combined.strip()) < 40 * max(page_count, 1):
        logger.info("PDF %s looks scanned, falling back to OCR", file_path.name)
        ocr_text = ocr_service.extract_text_from_pdf_via_ocr(file_path)
        if len(ocr_text.strip()) > len(combined.strip()):
            return clean_text(ocr_text), page_count, True

    return clean_text(combined), page_count, False


def _extract_docx(file_path: Path) -> Tuple[str, int, bool]:
    doc = DocxDocument(str(file_path))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    text = "\n".join(parts)
    # DOCX has no page concept in python-docx; approximate 1 "page" per ~3000 chars
    approx_pages = max(1, len(text) // 3000)
    return clean_text(text), approx_pages, False


def _extract_csv(file_path: Path) -> Tuple[str, int, bool]:
    df = pd.read_csv(file_path)
    # Render as a compact, LLM-friendly textual table so it can be embedded/retrieved.
    lines = [f"CSV Document: {file_path.name}", f"Columns: {', '.join(df.columns.astype(str))}", ""]
    for _, row in df.iterrows():
        row_text = "; ".join(f"{col}={row[col]}" for col in df.columns)
        lines.append(row_text)
    text = "\n".join(lines)
    return clean_text(text), 1, False


def clean_text(raw: str) -> str:
    """Normalize whitespace and strip control characters from extracted text."""
    if not raw:
        return ""
    text = raw.replace("\x0c", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [ln.strip() for ln in text.split("\n")]
    return "\n".join(ln for ln in lines if ln != "").strip()


def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """
    Simple, dependency-light sliding-window chunker operating on characters,
    breaking on sentence/paragraph boundaries where possible so chunks read
    naturally and citations make sense to a human reviewer.
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP

    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    # Split into sentences first (cheap heuristic, no extra NLP dependency)
    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks: List[str] = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= chunk_size:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            # start new chunk, carrying overlap from the tail of the previous one
            tail = current[-overlap:] if overlap and current else ""
            current = f"{tail} {sentence}".strip()
    if current:
        chunks.append(current)

    return [c for c in chunks if c.strip()]
