"""
/api/chat -- the Expert Knowledge Copilot (RAG chatbot).
"""
import json
import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.chat import ChatMessage
from app.schemas.chat import ChatRequest, ChatResponse, Citation, ChatHistoryResponse, ChatHistoryItem
from app.services import rag_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Expert Copilot"])


@router.post("/ask", response_model=ChatResponse)
def ask_question(payload: ChatRequest, db: Session = Depends(get_db)):
    result = rag_service.answer_question(payload.question)

    citations = [Citation(**c) for c in result["citations"]]

    db.add(ChatMessage(
        session_id=payload.session_id, role="user", content=payload.question,
    ))
    db.add(ChatMessage(
        session_id=payload.session_id,
        role="assistant",
        content=result["answer"],
        citations_json=json.dumps(result["citations"]),
        confidence=result["confidence"],
    ))
    db.commit()

    return ChatResponse(
        answer=result["answer"],
        citations=citations,
        confidence=result["confidence"],
        grounded=result["grounded"],
        session_id=payload.session_id,
    )


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
def get_history(session_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    messages = [
        ChatHistoryItem(
            role=r.role,
            content=r.content,
            citations=[Citation(**c) for c in json.loads(r.citations_json or "[]")],
            created_at=r.created_at,
        )
        for r in rows
    ]
    return ChatHistoryResponse(session_id=session_id, messages=messages)


@router.delete("/history/{session_id}")
def clear_history(session_id: str, db: Session = Depends(get_db)):
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    db.commit()
    return {"message": "History cleared"}
