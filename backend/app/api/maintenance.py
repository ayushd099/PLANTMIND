"""
/api/maintenance -- recurring-failure detection + AI-assisted RCA.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.document import Document
from app.models.maintenance import MaintenanceLogEntry, FailurePattern
from app.schemas.maintenance import (
    MaintenanceAnalysisResponse, MaintenanceSummaryResponse,
    FailurePatternOut, MaintenanceLogEntryOut,
)
from app.services import maintenance_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/maintenance", tags=["Maintenance Intelligence"])

# Cap how many patterns get an (optionally) AI-generated RCA per analysis run,
# to keep a hackathon demo fast and within free-tier API rate limits.
MAX_AI_ENRICHED_PATTERNS = 8


@router.post("/analyze/{document_id}", response_model=MaintenanceAnalysisResponse)
def analyze_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(404, "Document not found")

    entries = db.query(MaintenanceLogEntry).filter(
        MaintenanceLogEntry.document_id == document_id
    ).all()
    if not entries:
        raise HTTPException(400, "No maintenance log rows found for this document. Upload a CSV with category=maintenance_log first.")

    raw_patterns = maintenance_service.detect_patterns(entries)

    # Clear any previous analysis for these equipment/failure-type pairs so re-running doesn't duplicate.
    equipment_ids = {p["equipment_id"] for p in raw_patterns}
    if equipment_ids:
        db.query(FailurePattern).filter(FailurePattern.equipment_id.in_(equipment_ids)).delete(
            synchronize_session=False
        )

    saved_patterns = []
    for i, pattern in enumerate(raw_patterns):
        if i < MAX_AI_ENRICHED_PATTERNS:
            pattern = maintenance_service.enrich_pattern_with_ai(pattern)
        else:
            pattern["root_cause"], pattern["recommendation"] = maintenance_service.rule_based_rca(pattern)
            pattern["ai_generated"] = False

        fp = FailurePattern(
            equipment_id=pattern["equipment_id"],
            equipment_name=pattern["equipment_name"],
            failure_type=pattern["failure_type"],
            occurrence_count=pattern["occurrence_count"],
            total_downtime_hours=pattern["total_downtime_hours"],
            avg_days_between_failures=pattern["avg_days_between_failures"],
            severity=pattern["severity"],
            root_cause=pattern["root_cause"],
            recommendation=pattern["recommendation"],
            ai_generated=pattern["ai_generated"],
            first_seen=pattern["first_seen"],
            last_seen=pattern["last_seen"],
        )
        db.add(fp)
        saved_patterns.append(fp)

    db.commit()
    for fp in saved_patterns:
        db.refresh(fp)

    return MaintenanceAnalysisResponse(
        document_id=document_id,
        rows_ingested=len(entries),
        equipment_analyzed=len({e.equipment_id for e in entries}),
        patterns_detected=len(saved_patterns),
        patterns=[FailurePatternOut.model_validate(p) for p in saved_patterns],
    )


@router.get("/summary", response_model=MaintenanceSummaryResponse)
def get_summary(db: Session = Depends(get_db)):
    entries = db.query(MaintenanceLogEntry).all()
    patterns = db.query(FailurePattern).order_by(FailurePattern.occurrence_count.desc()).all()

    return MaintenanceSummaryResponse(
        total_log_entries=len(entries),
        total_equipment=len({e.equipment_id for e in entries}),
        total_patterns=len(patterns),
        critical_patterns=len([p for p in patterns if p.severity == "critical"]),
        total_downtime_hours=round(sum(e.downtime_hours for e in entries), 1),
        patterns=[FailurePatternOut.model_validate(p) for p in patterns],
    )


@router.get("/patterns", response_model=list[FailurePatternOut])
def list_patterns(severity: str | None = None, db: Session = Depends(get_db)):
    query = db.query(FailurePattern)
    if severity:
        query = query.filter(FailurePattern.severity == severity)
    patterns = query.order_by(FailurePattern.occurrence_count.desc()).all()
    return [FailurePatternOut.model_validate(p) for p in patterns]


@router.get("/logs", response_model=list[MaintenanceLogEntryOut])
def list_logs(equipment_id: str | None = None, limit: int = 200, db: Session = Depends(get_db)):
    query = db.query(MaintenanceLogEntry)
    if equipment_id:
        query = query.filter(MaintenanceLogEntry.equipment_id == equipment_id)
    entries = query.order_by(MaintenanceLogEntry.log_date.desc()).limit(limit).all()
    return [MaintenanceLogEntryOut.model_validate(e) for e in entries]
