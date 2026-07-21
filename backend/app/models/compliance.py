"""
Models for compliance checklist definitions and generated compliance reports.
"""
import uuid
from datetime import datetime

from sqlalchemy import String, Integer, DateTime, Text, Float, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class ComplianceReport(Base):
    """One compliance run against an uploaded SOP/safety document."""
    __tablename__ = "compliance_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), nullable=False)
    checklist_name: Mapped[str] = mapped_column(String(120), default="general_industrial_safety")

    compliance_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    total_items: Mapped[int] = mapped_column(Integer, default=0)
    items_present: Mapped[int] = mapped_column(Integer, default=0)
    items_missing: Mapped[int] = mapped_column(Integer, default=0)

    ai_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    items: Mapped[list["ComplianceItemResult"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )


class ComplianceItemResult(Base):
    """Result for a single checklist item within a ComplianceReport."""
    __tablename__ = "compliance_item_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    report_id: Mapped[str] = mapped_column(ForeignKey("compliance_reports.id"), nullable=False)

    category: Mapped[str] = mapped_column(String(120))
    requirement: Mapped[str] = mapped_column(String(500))
    is_present: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_snippet: Mapped[str] = mapped_column(Text, default="")
    severity_if_missing: Mapped[str] = mapped_column(String(20), default="medium")

    report: Mapped["ComplianceReport"] = relationship(back_populates="items")
