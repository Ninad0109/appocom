from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import uuid

class IngestionEvent(BaseModel):
    """Event received at the ingestion endpoint."""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_id: str  # e.g., 'payment-service', 'otp-service'
    event_type: str  # 'api_call', 'error_log', 'db_query', 'retention_check', 'erasure_check'
    purpose_id: Optional[str] = None  # declared purpose
    payload: dict  # the actual event data to scan
    timestamp: Optional[datetime] = None

class NormalizedEvent(BaseModel):
    """Event after normalization with extracted text."""
    event_id: str
    source_id: str
    event_type: str
    purpose_id: Optional[str] = None
    payload: dict
    payload_text: str  # flattened text for PII scanning
    timestamp: datetime

class EventResponse(BaseModel):
    status: str = "queued"
    event_id: str
