from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ComplianceItemResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category: str
    requirement: str
    is_present: bool
    confidence: float
    evidence_snippet: str
    severity_if_missing: str


class ComplianceReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    checklist_name: str
    compliance_score: float
    total_items: int
    items_present: int
    items_missing: int
    ai_summary: str
    created_at: datetime
    items: list[ComplianceItemResultOut]


class ComplianceRunRequest(BaseModel):
    document_id: str
    checklist_name: str = "general_industrial_safety"


class ChecklistOut(BaseModel):
    name: str
    display_name: str
    item_count: int
    categories: list[str]
