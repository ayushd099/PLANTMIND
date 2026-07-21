from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    doc_type: str
    category: str
    status: str
    file_size_kb: float
    page_count: int
    char_count: int
    chunk_count: int
    ocr_used: bool
    extracted_text_preview: str
    error_message: str
    uploaded_at: datetime
    processed_at: Optional[datetime] = None


class DocumentUploadResponse(BaseModel):
    document: DocumentOut
    message: str


class DocumentListResponse(BaseModel):
    total: int
    documents: list[DocumentOut]
