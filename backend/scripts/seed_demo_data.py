"""
One-shot demo seeder. Loads every file in data/sample_datasets/ through the
REAL application pipeline (same code path as a manual upload) so that after
running this script, the dashboard, copilot, maintenance, and compliance
modules are all pre-populated with realistic data.

Run from the backend/ folder (after installing requirements):
    python scripts/seed_demo_data.py

Safe to re-run: it skips files that were already ingested by filename.
"""
import sys
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal, init_db  # noqa: E402
from app.models.document import Document, DocumentChunk, DocumentCategory, ProcessingStatus  # noqa: E402
from app.services import document_processor, rag_service, maintenance_service, compliance_service  # noqa: E402

SAMPLE_DIR = BACKEND_DIR / "data" / "sample_datasets"


def _already_ingested(db, filename: str) -> bool:
    return db.query(Document).filter(Document.filename == filename).first() is not None


def ingest_file(db, path: Path, category: DocumentCategory):
    if _already_ingested(db, path.name):
        print(f"  - skip (already ingested): {path.name}")
        return

    doc_type = document_processor.detect_doc_type(path.name)
    size_kb = round(path.stat().st_size / 1024, 2)

    document = Document(
        filename=path.name,
        stored_path=str(path),
        doc_type=doc_type,
        category=category,
        status=ProcessingStatus.PROCESSING,
        file_size_kb=size_kb,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        raw_text, page_count, ocr_used = document_processor.extract_text(path, doc_type)
        document.page_count = page_count
        document.char_count = len(raw_text)
        document.ocr_used = ocr_used
        document.extracted_text_preview = raw_text[:500]

        if category == DocumentCategory.MAINTENANCE_LOG and doc_type.value == "csv":
            df = maintenance_service.parse_maintenance_csv(path)
            entries = maintenance_service.rows_to_entries(df, document.id)
            db.add_all(entries)
            document.chunk_count = 0
            print(f"  + ingested (maintenance log, {len(entries)} rows): {path.name}")
        else:
            chunks = document_processor.chunk_text(raw_text)
            if chunks:
                vector_ids = rag_service.index_document_chunks(document.id, path.name, chunks)
                for i, (chunk, vector_id) in enumerate(zip(chunks, vector_ids)):
                    db.add(DocumentChunk(document_id=document.id, vector_id=vector_id, chunk_index=i, content=chunk))
            document.chunk_count = len(chunks)
            print(f"  + ingested ({len(chunks)} chunks indexed): {path.name}")

        document.status = ProcessingStatus.INDEXED
        document.processed_at = datetime.utcnow()

    except Exception as exc:
        document.status = ProcessingStatus.FAILED
        document.error_message = str(exc)[:500]
        print(f"  ! FAILED to ingest {path.name}: {exc}")

    db.commit()
    return document


def run_maintenance_analysis(db):
    from app.models.maintenance import MaintenanceLogEntry, FailurePattern

    entries = db.query(MaintenanceLogEntry).all()
    if not entries:
        print("No maintenance log entries found, skipping pattern analysis.")
        return

    patterns = maintenance_service.detect_patterns(entries)
    print(f"Detected {len(patterns)} recurring failure patterns. Generating RCA (first 12)...")

    db.query(FailurePattern).delete()
    for i, pattern in enumerate(patterns):
        if i < 12:
            pattern = maintenance_service.enrich_pattern_with_ai(pattern)
        else:
            pattern["root_cause"], pattern["recommendation"] = maintenance_service.rule_based_rca(pattern)
            pattern["ai_generated"] = False

        db.add(FailurePattern(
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
        ))
    db.commit()
    print("Maintenance pattern analysis complete.")


def run_compliance_evaluation(db):
    from app.models.document import Document as DocModel
    from app.models.compliance import ComplianceReport, ComplianceItemResult

    sop_docs = db.query(DocModel).filter(DocModel.category == DocumentCategory.SOP_SAFETY).all()
    print(f"Running compliance evaluation on {len(sop_docs)} SOP/safety documents...")

    for doc in sop_docs:
        existing = db.query(ComplianceReport).filter(ComplianceReport.document_id == doc.id).first()
        if existing:
            continue
        text, _, _ = document_processor.extract_text(Path(doc.stored_path), document_processor.detect_doc_type(doc.filename))
        result = compliance_service.evaluate_document(text, "general_industrial_safety")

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
        db.flush()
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
        print(f"  - {doc.filename}: {result['compliance_score']}% ({result['items_present']}/{result['total_items']})")
    db.commit()
    print("Compliance evaluation complete.")


def main():
    if not SAMPLE_DIR.exists():
        print("Sample datasets not found. Run scripts/generate_datasets.py first.")
        sys.exit(1)

    init_db()
    db = SessionLocal()

    try:
        print("\n[1/4] Ingesting maintenance logs...")
        csv_path = SAMPLE_DIR / "maintenance_logs.csv"
        if csv_path.exists():
            ingest_file(db, csv_path, DocumentCategory.MAINTENANCE_LOG)

        print("\n[2/4] Ingesting SOP / safety documents...")
        for path in sorted((SAMPLE_DIR / "sops").glob("*.txt")):
            ingest_file(db, path, DocumentCategory.SOP_SAFETY)

        print("\n[3/4] Ingesting engineering / reference documents...")
        for path in sorted((SAMPLE_DIR / "engineering_docs").glob("*.txt")):
            ingest_file(db, path, DocumentCategory.ENGINEERING)

        print("\n[4/4] Running maintenance pattern analysis + compliance evaluation...")
        run_maintenance_analysis(db)
        run_compliance_evaluation(db)

        print("\nDemo data seeding complete. Start the API with `python run.py` and the")
        print("dashboard, copilot, maintenance, and compliance modules will all have data.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
