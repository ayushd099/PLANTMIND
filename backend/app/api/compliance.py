"""
/api/compliance -- SOP/safety document vs. checklist scoring.
"""
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.document import Document
from app.models.compliance import ComplianceReport, ComplianceItemResult
from app.schemas.compliance import ComplianceReportOut, ComplianceRunRequest, ChecklistOut
from app.services import compliance_service, document_processor

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/compliance", tags=["Compliance Intelligence"])


@router.get("/checklists", response_model=list[ChecklistOut])
def get_checklists():
    return compliance_service.list_checklists()


@router.post("/evaluate", response_model=ComplianceReportOut)
def evaluate(payload: ComplianceRunRequest, db: Session = Depends(get_db)):
    doc = db.get(Document, payload.document_id)
    if not doc:
        raise HTTPException(404, "Document not found")

    # Re-extract text from the stored file (kept simple; MVP does not cache full text in DB).
    try:
        doc_type = document_processor.detect_doc_type(doc.filename)
        text, _, _ = document_processor.extract_text(Path(doc.stored_path), doc_type)
    except Exception as exc:
        raise HTTPException(500, f"Could not read document text: {exc}")

    try:
        result = compliance_service.evaluate_document(text, payload.checklist_name)
    except FileNotFoundError as exc:
        raise HTTPException(400, str(exc))

    report = ComplianceReport(
        document_id=doc.id,
        checklist_name=result["checklist_name"],
        compliance_score=result["compliance_score"],
        total_items=result["total_items"],
        items_present=result["items_present"],
        items_missing=result["items_missing"],
        ai_summary=result["ai_summary"],
    )
    db.add(report)
    db.flush()  # assign report.id before creating child rows

    for item in result["items"]:
        db.add(ComplianceItemResult(
            report_id=report.id,
            category=item["category"],
            requirement=item["requirement"],
            is_present=item["is_present"],
            confidence=item["confidence"],
            evidence_snippet=item["evidence_snippet"],
            severity_if_missing=item["severity_if_missing"],
        ))

    db.commit()
    db.refresh(report)
    return ComplianceReportOut.model_validate(report)


@router.get("/reports", response_model=list[ComplianceReportOut])
def list_reports(db: Session = Depends(get_db)):
    reports = db.query(ComplianceReport).order_by(ComplianceReport.created_at.desc()).all()
    return [ComplianceReportOut.model_validate(r) for r in reports]


@router.get("/reports/{report_id}", response_model=ComplianceReportOut)
def get_report(report_id: str, db: Session = Depends(get_db)):
    report = db.get(ComplianceReport, report_id)
    if not report:
        raise HTTPException(404, "Report not found")
    return ComplianceReportOut.model_validate(report)
