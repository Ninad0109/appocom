from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import uuid

class IncidentResponse(BaseModel):
    id: str
    rule_code: Optional[str] = None
    rule_title: Optional[str] = None
    event_id: str
    source_id: str
    pillar: str  # PII_LEAKAGE, PURPOSE_VIOLATION, RETENTION_VIOLATION
    severity: str
    status: str
    violation_summary: str
    pii_types_detected: list[str]
    redacted_snippet: Optional[str] = None
    remediation_advice: Optional[dict] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class IncidentUpdateRequest(BaseModel):
    status: Optional[str] = None  # OPEN, INVESTIGATING, REMEDIATED, FALSE_POSITIVE, RESOLVED
    assigned_to: Optional[str] = None

class IncidentListResponse(BaseModel):
    incidents: list[IncidentResponse]
    total: int
    page: int
    per_page: int
