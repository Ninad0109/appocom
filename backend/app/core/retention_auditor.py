"""
Retention & erasure audit engine.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class RetentionViolation:
    severity: str
    record_id: str
    declared_retention_days: int
    actual_age_days: int
    overage_days: int
    data_category: str

@dataclass
class ErasureViolation:
    storage_layer: str
    principal_id: str
    requested_at: datetime
    days_since_request: int

class RetentionAuditor:
    """
    Auditor for data retention and erasure policies.
    """
    def audit_retention(self, record_created_at: datetime, policy_retention_days: int, record_id: str, data_category: str) -> RetentionViolation | None:
        """
        Check if data age exceeds retention policy.
        """
        now = datetime.now(timezone.utc)
        if record_created_at.tzinfo is None:
            now = datetime.now()
            
        age_delta = now - record_created_at
        actual_age_days = age_delta.days
        
        if actual_age_days > policy_retention_days:
            overage_days = actual_age_days - policy_retention_days
            severity = "HIGH" if overage_days > 30 else "MEDIUM"
            return RetentionViolation(
                severity=severity,
                record_id=record_id,
                declared_retention_days=policy_retention_days,
                actual_age_days=actual_age_days,
                overage_days=overage_days,
                data_category=data_category
            )
        return None

    def audit_erasure(self, principal_id: str, requested_at: datetime, storage_locations: list[dict]) -> list[ErasureViolation]:
        """
        Check each storage location's `data_present` field for erasure requests.
        """
        violations = []
        now = datetime.now(timezone.utc)
        if requested_at.tzinfo is None:
            now = datetime.now()
            
        days_since_request = (now - requested_at).days
        
        for location in storage_locations:
            if location.get("data_present"):
                violations.append(
                    ErasureViolation(
                        storage_layer=location.get("name", "unknown"),
                        principal_id=principal_id,
                        requested_at=requested_at,
                        days_since_request=days_since_request
                    )
                )
        return violations
