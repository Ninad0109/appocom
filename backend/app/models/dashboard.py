from pydantic import BaseModel

class DashboardStats(BaseModel):
    compliance_score: float  # 0-100 percentage
    total_events: int
    total_violations: int
    open_incidents: int
    critical_incidents: int
    pii_type_breakdown: dict[str, int]  # e.g. {"IN_AADHAAR": 5, "IN_PAN": 3}
    pillar_breakdown: dict[str, int]    # e.g. {"PII_LEAKAGE": 10, "PURPOSE_VIOLATION": 3}
    violations_today: int
    events_today: int

class ViolationTrend(BaseModel):
    timestamp: str  # ISO format hour bucket
    count: int
    severity: str
