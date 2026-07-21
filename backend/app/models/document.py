"""
Models for uploaded documents and their processed text chunks.
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import String, Integer, DateTime, Text, Enum, ForeignKey, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class DocumentType(str, enum.Enum):
    PDF = "pdf"
    DOCX = "docx"
    IMAGE = "image"
    CSV = "csv"
    TXT = "txt"


class DocumentCategory(str, enum.Enum):
    GENERAL = "general"
    MAINTENANCE_LOG = "maintenance_log"
    SOP_SAFETY = "sop_safety"
    ENGINEERING = "engineering"
    INSPECTION = "inspection"


class ProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    doc_type: Mapped[str] = mapped_column(Enum(DocumentType), nullable=False)
    category: Mapped[str] = mapped_column(Enum(DocumentCategory), default=DocumentCategory.GENERAL)
    status: Mapped[str] = mapped_column(Enum(ProcessingStatus), default=ProcessingStatus.PENDING)

    file_size_kb: Mapped[float] = mapped_column(Float, default=0.0)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    char_count: Mapped[int] = mapped_column(Integer, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    ocr_used: Mapped[bool] = mapped_column(default=False)

    extracted_text_preview: Mapped[str] = mapped_column(Text, default="")
    error_message: Mapped[str] = mapped_column(Text, default="")

    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class DocumentChunk(Base):
    """
    One row per text chunk that was indexed for retrieval (see rag_service).

    `vector_id` records the position this chunk was assigned in the TF-IDF
    corpus store (see rag_service._CorpusStore.add) at the time it was indexed.
    It is informational/traceability metadata only -- the actual retrieval
    search never queries this table by vector_id, it works entirely against
    the independently persisted TF-IDF corpus (backend/data/search_index/).

    IMPORTANT: this value is NOT guaranteed to stay globally unique forever
    (e.g. it can be reassigned after a document delete causes the corpus to
    be rebuilt), so it intentionally has no unique constraint. Do not rely on
    it for lookups -- use `document_id` + `chunk_index` instead.
    """
    __tablename__ = "document_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), nullable=False)
    vector_id: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    document: Mapped["Document"] = relationship(back_populates="chunks")
