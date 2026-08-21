from pydantic import BaseModel
from typing import Optional

class RetentionPolicyResponse(BaseModel):
    id: str
    data_category: str
    purpose_id: Optional[str] = None
    retention_days: int
    legal_basis: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True
