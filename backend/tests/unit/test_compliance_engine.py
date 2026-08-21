import pytest
from datetime import datetime, timedelta, timezone
from app.core.compliance_engine import ComplianceEngine
from app.core.purpose_engine import PurposeEngine
from app.core.retention_auditor import RetentionAuditor
from app.core.pii_detector import create_pii_analyzer

@pytest.fixture(scope="module")
def pii_analyzer():
    """Fixture for real Presidio analyzer"""
    return create_pii_analyzer()

@pytest.fixture
def compliance_engine(pii_analyzer):
    purpose_engine = PurposeEngine()
    retention_auditor = RetentionAuditor()
    return ComplianceEngine(pii_analyzer, purpose_engine, retention_auditor)

@pytest.mark.asyncio
async def test_clean_event_no_violations(compliance_engine):
    """Event with no PII and valid purpose should return empty list."""
    event = {
        "source_id": "test_1",
        "event_type": "api_call",
        "purpose_id": "otp_authentication",
        "payload": {"username": "john_doe"}
    }
    incidents = await compliance_engine.evaluate(event)
    assert incidents == []

@pytest.mark.asyncio
async def test_event_with_allowed_pii_generates_leakage(compliance_engine):
    """Event with allowed PII for declared purpose still generates PII_LEAKAGE."""
    event = {
        "source_id": "test_2",
        "event_type": "api_call",
        "purpose_id": "otp_authentication",
        "payload": {"phone": "9876543210"}
    }
    incidents = await compliance_engine.evaluate(event)
    assert len(incidents) == 1
    assert incidents[0]["rule_code"] == "PII_001"
    assert incidents[0]["pillar"] == "PII_LEAKAGE"
    assert "IN_PHONE_NUMBER" in incidents[0]["pii_types_detected"]

@pytest.mark.asyncio
async def test_pii_leakage_multiple_types(compliance_engine):
    """Event with multiple PII types generates multiple PII_LEAKAGE incidents."""
    event = {
        "source_id": "test_3",
        "event_type": "api_call",
        "purpose_id": "kyc_verification",
        "payload": {"phone": "9876543210", "email": "test@example.com"}
    }
    incidents = await compliance_engine.evaluate(event)
    # 2 PII_LEAKAGE incidents
    pii_incidents = [i for i in incidents if i["pillar"] == "PII_LEAKAGE"]
    assert len(pii_incidents) == 2
    detected_types = {i["pii_types_detected"][0] for i in pii_incidents}
    assert detected_types == {"IN_PHONE_NUMBER", "EMAIL_ADDRESS"}

@pytest.mark.asyncio
async def test_purpose_violation_excess_pii(compliance_engine):
    """Event with phone for otp_authentication but also has email -> PURPOSE_VIOLATION."""
    event = {
        "source_id": "test_4",
        "event_type": "api_call",
        "purpose_id": "otp_authentication",
        "payload": {"phone": "9876543210", "email": "test@example.com"}
    }
    incidents = await compliance_engine.evaluate(event)
    # 2 PII Leakage + 1 Purpose Violation
    assert len(incidents) == 3
    purpose_incident = next(i for i in incidents if i["pillar"] == "PURPOSE_VIOLATION")
    assert purpose_incident["rule_code"] == "PUR_001"
    assert "EMAIL_ADDRESS" in purpose_incident["pii_types_detected"]

@pytest.mark.asyncio
async def test_purpose_violation_no_purpose_id(compliance_engine):
    """Event with no purpose_id but has PII -> PURPOSE_VIOLATION."""
    event = {
        "source_id": "test_5",
        "event_type": "api_call",
        "payload": {"phone": "9876543210"}
    }
    incidents = await compliance_engine.evaluate(event)
    purpose_incidents = [i for i in incidents if i["pillar"] == "PURPOSE_VIOLATION"]
    assert len(purpose_incidents) == 1
    assert "IN_PHONE_NUMBER" in purpose_incidents[0]["pii_types_detected"]

@pytest.mark.asyncio
async def test_purpose_violation_unknown_purpose(compliance_engine):
    """Event with unknown purpose -> PURPOSE_VIOLATION."""
    event = {
        "source_id": "test_6",
        "event_type": "api_call",
        "purpose_id": "unknown_purpose",
        "payload": {"phone": "9876543210"}
    }
    incidents = await compliance_engine.evaluate(event)
    purpose_incidents = [i for i in incidents if i["pillar"] == "PURPOSE_VIOLATION"]
    assert len(purpose_incidents) == 1

@pytest.mark.asyncio
async def test_retention_check_old_record(compliance_engine):
    """Event with event_type='retention_check', old record_created_at -> RETENTION_VIOLATION."""
    old_date = (datetime.now(timezone.utc) - timedelta(days=400)).isoformat()
    event = {
        "source_id": "test_7",
        "event_type": "retention_check",
        "record_created_at": old_date,
        "policy_retention_days": 365,
        "record_id": "rec_1"
    }
    incidents = await compliance_engine.evaluate(event)
    assert len(incidents) == 1
    assert incidents[0]["rule_code"] == "RET_001"
    assert incidents[0]["pillar"] == "RETENTION_VIOLATION"

@pytest.mark.asyncio
async def test_retention_check_fresh_record(compliance_engine):
    """Event with event_type='retention_check', fresh record -> no violation."""
    recent_date = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    event = {
        "source_id": "test_8",
        "event_type": "retention_check",
        "record_created_at": recent_date,
        "policy_retention_days": 365,
        "record_id": "rec_2"
    }
    incidents = await compliance_engine.evaluate(event)
    assert incidents == []

@pytest.mark.asyncio
async def test_erasure_check_data_present(compliance_engine):
    """Event with event_type='erasure_check', storage locations with data_present=True -> RETENTION_VIOLATION with ERA_001."""
    request_date = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    event = {
        "source_id": "test_9",
        "event_type": "erasure_check",
        "requested_at": request_date,
        "storage_locations": [
            {"name": "s3_bucket", "data_present": True},
            {"name": "rds_db", "data_present": False}
        ]
    }
    incidents = await compliance_engine.evaluate(event)
    assert len(incidents) == 1
    assert incidents[0]["rule_code"] == "ERA_001"
    assert incidents[0]["pillar"] == "RETENTION_VIOLATION"

@pytest.mark.asyncio
async def test_event_type_routing(compliance_engine):
    """Test that retention/erasure events skip purpose evaluation."""
    event = {
        "source_id": "test_10",
        "event_type": "retention_check",
        # Including PII payload but it shouldn't trigger purpose violation since event_type is retention_check
        "payload": {"phone": "9876543210"},
        "record_created_at": (datetime.now(timezone.utc) - timedelta(days=10)).isoformat(),
        "policy_retention_days": 365
    }
    incidents = await compliance_engine.evaluate(event)
    # Should only trigger PII_LEAKAGE, but NO purpose violation and NO retention violation
    assert len(incidents) == 1
    assert incidents[0]["pillar"] == "PII_LEAKAGE"

@pytest.mark.asyncio
async def test_severity_mapping(compliance_engine):
    """Verify severity comes from remediation_advisor.get_remediation().risk.upper()."""
    event = {
        "source_id": "test_11",
        "event_type": "api_call",
        "purpose_id": "otp_authentication",
        "payload": {"phone": "9876543210"}
    }
    incidents = await compliance_engine.evaluate(event)
    pii_incident = next(i for i in incidents if i["pillar"] == "PII_LEAKAGE")
    assert pii_incident["severity"] == "MEDIUM"  # IN_PHONE_NUMBER has Medium risk in remediation_advisor
