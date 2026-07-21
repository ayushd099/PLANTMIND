from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class MaintenanceLogEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    equipment_id: str
    equipment_name: str
    log_date: date
    failure_type: str
    description: str
    technician: str
    downtime_hours: float
    action_taken: str


class FailurePatternOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    equipment_id: str
    equipment_name: str
    failure_type: str
    occurrence_count: int
    total_downtime_hours: float
    avg_days_between_failures: float
    severity: str
    root_cause: str
    recommendation: str
    ai_generated: bool
    first_seen: Optional[date] = None
    last_seen: Optional[date] = None


class MaintenanceAnalysisResponse(BaseModel):
    document_id: str
    rows_ingested: int
    equipment_analyzed: int
    patterns_detected: int
    patterns: list[FailurePatternOut]


class MaintenanceSummaryResponse(BaseModel):
    total_log_entries: int
    total_equipment: int
    total_patterns: int
    critical_patterns: int
    total_downtime_hours: float
    patterns: list[FailurePatternOut]
