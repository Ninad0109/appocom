from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class RuleResponse(BaseModel):
    id: str
    rule_code: str
    title: str
    description: Optional[str] = None
    framework: str
    target_entities: list[str]
    severity: str
    action: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class RuleCreateRequest(BaseModel):
    rule_code: str
    title: str
    description: Optional[str] = None
    framework: str = "DPDP_2023"
    target_entities: list[str] = []
    severity: str = "HIGH"
    action: str = "ALERT"
    conditions: dict = {}
