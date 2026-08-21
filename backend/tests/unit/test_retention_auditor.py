import pytest
from datetime import datetime, timezone, timedelta
from app.core.retention_auditor import RetentionAuditor, RetentionViolation, ErasureViolation

@pytest.fixture
def auditor():
    return RetentionAuditor()

@pytest.fixture
def now_utc():
    return datetime.now(timezone.utc)

def test_retention_compliance_under_limit(auditor, now_utc):
    """Record 10 days old with 30-day policy -> no violation."""
    created_at = now_utc - timedelta(days=10)
    assert auditor.audit_retention(created_at, 30, "rec_1", "user_data") is None

def test_retention_compliance_exact_boundary(auditor, now_utc):
    """Record at exact boundary (30 days old with 30-day policy) -> no violation."""
    # We use 30 days and some negligible seconds to ensure it's still exactly 30 days in actual_age_days
    # The code calculates age_delta.days, which floors the value.
    # So if it's exactly 30 days old, it's 30.
    created_at = now_utc - timedelta(days=30)
    assert auditor.audit_retention(created_at, 30, "rec_2", "user_data") is None

def test_retention_compliance_medium_violation(auditor, now_utc):
    """Record 31 days old with 30-day policy -> MEDIUM violation."""
    created_at = now_utc - timedelta(days=31)
    violation = auditor.audit_retention(created_at, 30, "rec_3", "user_data")
    assert violation is not None
    assert violation.severity == "MEDIUM"
    assert violation.record_id == "rec_3"
    assert violation.declared_retention_days == 30
    assert violation.actual_age_days == 31
    assert violation.overage_days == 1
    assert violation.data_category == "user_data"

def test_retention_compliance_high_violation(auditor, now_utc):
    """Record 97 days old with 30-day policy -> HIGH violation (overage > 30)."""
    created_at = now_utc - timedelta(days=97)
    violation = auditor.audit_retention(created_at, 30, "rec_4", "user_data")
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.actual_age_days == 97
    assert violation.overage_days == 67

def test_retention_edge_case_just_now(auditor, now_utc):
    """Record created just now -> no violation."""
    assert auditor.audit_retention(now_utc, 30, "rec_5", "user_data") is None

def test_retention_edge_case_future_timestamp(auditor, now_utc):
    """Future timestamp -> no violation (negative age)."""
    created_at = now_utc + timedelta(days=1)
    assert auditor.audit_retention(created_at, 30, "rec_6", "user_data") is None

def test_retention_edge_case_very_old(auditor, now_utc):
    """Very old record (1000 days, 30-day policy) -> HIGH violation."""
    created_at = now_utc - timedelta(days=1000)
    violation = auditor.audit_retention(created_at, 30, "rec_7", "user_data")
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.overage_days == 970

def test_retention_timezone_handling_naive(auditor):
    """Naive datetime falls back to local time and works correctly."""
    now_local = datetime.now()
    created_at = now_local - timedelta(days=31)
    violation = auditor.audit_retention(created_at, 30, "rec_8", "user_data")
    assert violation is not None
    assert violation.actual_age_days == 31

def test_erasure_compliance_all_deleted(auditor, now_utc):
    """All storage locations deleted (data_present=False) -> no violations."""
    storage_locations = [
        {"name": "s3", "data_present": False},
        {"name": "rds", "data_present": False}
    ]
    violations = auditor.audit_erasure("user_123", now_utc, storage_locations)
    assert len(violations) == 0

def test_erasure_compliance_one_deleted_one_not(auditor, now_utc):
    """One location still has data -> one ErasureViolation."""
    storage_locations = [
        {"name": "s3", "data_present": False},
        {"name": "rds", "data_present": True}
    ]
    violations = auditor.audit_erasure("user_123", now_utc, storage_locations)
    assert len(violations) == 1
    assert violations[0].storage_layer == "rds"

def test_erasure_compliance_multiple_locations_present(auditor, now_utc):
    """Multiple locations still have data -> multiple violations."""
    storage_locations = [
        {"name": "s3", "data_present": True},
        {"name": "rds", "data_present": True},
        {"name": "redis", "data_present": False}
    ]
    violations = auditor.audit_erasure("user_123", now_utc, storage_locations)
    assert len(violations) == 2
    assert {v.storage_layer for v in violations} == {"s3", "rds"}

def test_erasure_edge_case_empty_locations(auditor, now_utc):
    """Empty storage_locations list -> no violations."""
    assert len(auditor.audit_erasure("user_123", now_utc, [])) == 0

def test_erasure_edge_case_missing_name(auditor, now_utc):
    """Storage location without 'name' key -> uses 'unknown'."""
    storage_locations = [{"data_present": True}]
    violations = auditor.audit_erasure("user_123", now_utc, storage_locations)
    assert len(violations) == 1
    assert violations[0].storage_layer == "unknown"

def test_erasure_edge_case_missing_data_present(auditor, now_utc):
    """Storage location without 'data_present' key -> no violation."""
    storage_locations = [{"name": "s3"}]
    assert len(auditor.audit_erasure("user_123", now_utc, storage_locations)) == 0

def test_erasure_violation_fields(auditor, now_utc):
    """Verify all fields in ErasureViolation are correctly set."""
    requested_at = now_utc - timedelta(days=5)
    storage_locations = [{"name": "mongo", "data_present": True}]
    violations = auditor.audit_erasure("user_456", requested_at, storage_locations)
    
    assert len(violations) == 1
    v = violations[0]
    assert v.storage_layer == "mongo"
    assert v.principal_id == "user_456"
    assert v.requested_at == requested_at
    assert v.days_since_request == 5

def test_erasure_timezone_handling_naive(auditor):
    """Naive datetime in audit_erasure falls back to local time."""
    now_local = datetime.now()
    requested_at = now_local - timedelta(days=10)
    storage_locations = [{"name": "db", "data_present": True}]
    violations = auditor.audit_erasure("user_789", requested_at, storage_locations)
    
    assert len(violations) == 1
    assert violations[0].days_since_request == 10
