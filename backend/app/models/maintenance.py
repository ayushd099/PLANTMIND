"""
Models for maintenance log rows and detected failure patterns.
"""
import uuid
from datetime import datetime, date

from sqlalchemy import String, Integer, DateTime, Text, Float, Date, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class MaintenanceLogEntry(Base):
    """One row from an uploaded maintenance-log CSV/Excel."""
    __tablename__ = "maintenance_log_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), nullable=True)

    equipment_id: Mapped[str] = mapped_column(String(50), index=True)
    equipment_name: Mapped[str] = mapped_column(String(255))
    log_date: Mapped[date] = mapped_column(Date)
    failure_type: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    technician: Mapped[str] = mapped_column(String(100), default="")
    downtime_hours: Mapped[float] = mapped_column(Float, default=0.0)
    action_taken: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FailurePattern(Base):
    """A detected recurring-failure pattern for one piece of equipment."""
    __tablename__ = "failure_patterns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    equipment_id: Mapped[str] = mapped_column(String(50), index=True)
    equipment_name: Mapped[str] = mapped_column(String(255))
    failure_type: Mapped[str] = mapped_column(String(255))

    occurrence_count: Mapped[int] = mapped_column(Integer, default=0)
    total_downtime_hours: Mapped[float] = mapped_column(Float, default=0.0)
    avg_days_between_failures: Mapped[float] = mapped_column(Float, default=0.0)
    severity: Mapped[str] = mapped_column(String(20), default="low")  # low / medium / high / critical

    root_cause: Mapped[str] = mapped_column(Text, default="")
    recommendation: Mapped[str] = mapped_column(Text, default="")
    ai_generated: Mapped[bool] = mapped_column(default=False)

    first_seen: Mapped[date] = mapped_column(Date, nullable=True)
    last_seen: Mapped[date] = mapped_column(Date, nullable=True)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
