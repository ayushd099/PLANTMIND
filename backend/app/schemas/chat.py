from datetime import datetime

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    snippet: str
    relevance_score: float


class ChatRequest(BaseModel):
    session_id: str = Field(default="default")
    question: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: float
    grounded: bool  # False if no relevant chunks were found (answer withheld / hedged)
    session_id: str


class ChatHistoryItem(BaseModel):
    role: str
    content: str
    citations: list[Citation] = []
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: list[ChatHistoryItem]
