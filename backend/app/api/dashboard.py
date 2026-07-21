"""
/api/dashboard -- aggregated stats for the frontend home screen.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.document import Document
from app.models.maintenance import MaintenanceLogEntry, FailurePattern
from app.models.compliance import ComplianceReport
from app.models.chat import ChatMessage
from app.schemas.dashboard import DashboardStats

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    documents = db.query(Document).all()
    by_category: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for d in documents:
        by_category[d.category] = by_category.get(d.category, 0) + 1
        by_status[d.status] = by_status.get(d.status, 0) + 1

    total_chunks = db.query(func.count(Document.id)).scalar() and sum(d.chunk_count for d in documents)
    chat_queries = db.query(ChatMessage).filter(ChatMessage.role == "user").count()
    maintenance_entries = db.query(MaintenanceLogEntry).count()
    patterns = db.query(FailurePattern).all()
    reports = db.query(ComplianceReport).all()
    avg_score = round(sum(r.compliance_score for r in reports) / len(reports), 1) if reports else 0.0

    return DashboardStats(
        total_documents=len(documents),
        documents_indexed=by_status.get("indexed", 0),
        total_chunks=total_chunks or 0,
        total_chat_queries=chat_queries,
        maintenance_entries=maintenance_entries,
        failure_patterns=len(patterns),
        critical_patterns=len([p for p in patterns if p.severity == "critical"]),
        compliance_reports=len(reports),
        avg_compliance_score=avg_score,
        documents_by_category=by_category,
        documents_by_status=by_status,
    )
