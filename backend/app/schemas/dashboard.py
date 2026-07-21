from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_documents: int
    documents_indexed: int
    total_chunks: int
    total_chat_queries: int
    maintenance_entries: int
    failure_patterns: int
    critical_patterns: int
    compliance_reports: int
    avg_compliance_score: float
    documents_by_category: dict[str, int]
    documents_by_status: dict[str, int]
