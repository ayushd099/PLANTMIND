"""
/api/documents
Handles upload + processing (extract -> clean -> chunk -> embed/index) for
PDF, DOCX, image, and CSV files, plus listing/retrieval/deletion.
"""
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.document import Document, DocumentChunk, DocumentCategory, ProcessingStatus
from app.models.maintenance import MaintenanceLogEntry
from app.schemas.document import DocumentOut, DocumentUploadResponse, DocumentListResponse
from app.services import document_processor, rag_service, maintenance_service
from app.utils.file_utils import save_upload

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(default=DocumentCategory.GENERAL.value),
    db: Session = Depends(get_db),
):
    try:
        category_enum = DocumentCategory(category)
    except ValueError:
        raise HTTPException(400, f"Invalid category '{category}'")

    try:
        stored_path, size_kb = await save_upload(file)
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    try:
        doc_type = document_processor.detect_doc_type(file.filename)
    except ValueError as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(400, str(exc))

    document = Document(
        filename=file.filename,
        stored_path=str(stored_path),
        doc_type=doc_type,
        category=category_enum,
        status=ProcessingStatus.PROCESSING,
        file_size_kb=size_kb,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # --- Synchronous processing pipeline (fine for hackathon-scale files) ---
    try:
        raw_text, page_count, ocr_used = document_processor.extract_text(stored_path, doc_type)

        document.page_count = page_count
        document.char_count = len(raw_text)
        document.ocr_used = ocr_used
        document.extracted_text_preview = raw_text[:500]

        if category_enum == DocumentCategory.MAINTENANCE_LOG and doc_type.value == "csv":
            # Structured path: parse into MaintenanceLogEntry rows instead of (or in addition to) RAG chunks.
            df = maintenance_service.parse_maintenance_csv(stored_path)
            entries = maintenance_service.rows_to_entries(df, document.id)
            db.add_all(entries)
            document.chunk_count = 0
        else:
            chunks = document_processor.chunk_text(raw_text)
            if chunks:
                vector_ids = rag_service.index_document_chunks(document.id, file.filename, chunks)
                for i, (chunk, vector_id) in enumerate(zip(chunks, vector_ids)):
                    db.add(DocumentChunk(
                        document_id=document.id,
                        vector_id=vector_id,  # global position assigned by the TF-IDF corpus store
                        chunk_index=i,
                        content=chunk,
                    ))
            document.chunk_count = len(chunks)

        document.status = ProcessingStatus.INDEXED
        document.processed_at = datetime.utcnow()
        message = "Document processed and indexed successfully."

    except Exception as exc:
        logger.exception("Processing failed for %s", file.filename)
        document.status = ProcessingStatus.FAILED
        document.error_message = str(exc)[:500]
        message = f"Upload saved, but processing failed: {exc}"

    db.commit()
    db.refresh(document)

    return DocumentUploadResponse(document=DocumentOut.model_validate(document), message=message)


@router.get("", response_model=DocumentListResponse)
def list_documents(category: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Document)
    if category:
        query = query.filter(Document.category == category)
    docs = query.order_by(Document.uploaded_at.desc()).all()
    return DocumentListResponse(total=len(docs), documents=[DocumentOut.model_validate(d) for d in docs])


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return DocumentOut.model_validate(doc)


@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(404, "Document not found")

    from pathlib import Path
    Path(doc.stored_path).unlink(missing_ok=True)

    db.query(MaintenanceLogEntry).filter(MaintenanceLogEntry.document_id == document_id).delete()
    db.delete(doc)  # cascades to DocumentChunk rows
    db.commit()

    # Remove this document's chunks from the TF-IDF corpus and rebuild the index
    # (cheap for a hackathon-scale corpus, unlike incremental deletes from FAISS).
    rag_service.remove_document_chunks(document_id)

    return {"message": "Document deleted"}
