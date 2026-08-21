import pytest
from app.core.purpose_engine import PurposeEngine, PurposeViolation

@pytest.fixture
def engine():
    return PurposeEngine()

def test_compliant_cases_no_violation(engine):
    """Test that compliant cases return no violations."""
    # phone for otp_authentication
    assert engine.evaluate({}, "otp_authentication", ["IN_PHONE_NUMBER"]) is None
    
    # PAN for payment_processing
    assert engine.evaluate({}, "payment_processing", ["IN_PAN"]) is None
    
    # Aadhaar for kyc_verification
    assert engine.evaluate({}, "kyc_verification", ["IN_AADHAAR"]) is None
    
    # Empty detected_pii_types
    assert engine.evaluate({}, "otp_authentication", []) is None

def test_purpose_violation_medium_severity(engine):
    """Test single excess non-Aadhaar PII returns MEDIUM severity."""
    # phone + email for otp_authentication
    violation = engine.evaluate({}, "otp_authentication", ["IN_PHONE_NUMBER", "EMAIL_ADDRESS"])
    assert violation is not None
    assert violation.severity == "MEDIUM"
    assert violation.excess_pii == {"EMAIL_ADDRESS"}
    assert violation.declared_purpose == "otp_authentication"

def test_purpose_violation_high_severity_aadhaar(engine):
    """Test single excess Aadhaar PII returns HIGH severity."""
    # Aadhaar for otp_authentication
    violation = engine.evaluate({}, "otp_authentication", ["IN_AADHAAR"])
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.excess_pii == {"IN_AADHAAR"}

def test_purpose_violation_high_severity_multiple_excess(engine):
    """Test multiple excess PII types return HIGH severity."""
    # IN_PHONE_NUMBER + EMAIL_ADDRESS + IN_AADHAAR for otp_authentication
    violation = engine.evaluate({}, "otp_authentication", ["IN_PHONE_NUMBER", "EMAIL_ADDRESS", "IN_AADHAAR"])
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.excess_pii == {"EMAIL_ADDRESS", "IN_AADHAAR"}

def test_missing_purpose_id(engine):
    """Test missing purpose_id returns HIGH violation with all detected PII as excess."""
    violation = engine.evaluate({}, None, ["IN_PHONE_NUMBER"])
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.declared_purpose is None
    assert violation.expected_pii == set()
    assert violation.actual_pii == {"IN_PHONE_NUMBER"}
    assert violation.excess_pii == {"IN_PHONE_NUMBER"}

def test_unknown_purpose_id(engine):
    """Test unknown purpose_id returns HIGH violation with all detected PII as excess."""
    violation = engine.evaluate({}, "some_unknown_purpose", ["IN_PAN"])
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.declared_purpose == "some_unknown_purpose"
    assert violation.expected_pii == set()
    assert violation.actual_pii == {"IN_PAN"}
    assert violation.excess_pii == {"IN_PAN"}

def test_custom_policies():
    """Test that custom policies work correctly."""
    custom_policies = {
        "custom_purpose": {
            "allowed_pii_types": {"CUSTOM_PII"},
        }
    }
    custom_engine = PurposeEngine(custom_policies)
    
    assert custom_engine.evaluate({}, "custom_purpose", ["CUSTOM_PII"]) is None
    
    violation = custom_engine.evaluate({}, "custom_purpose", ["OTHER_PII"])
    assert violation is not None
    assert violation.excess_pii == {"OTHER_PII"}

def test_edge_case_empty_pii_with_none_purpose(engine):
    """Test that empty detected PII with None purpose still returns a violation."""
    violation = engine.evaluate({}, None, [])
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.declared_purpose is None
    assert violation.expected_pii == set()
    assert violation.actual_pii == set()
    assert violation.excess_pii == set()

def test_edge_case_empty_pii_with_unknown_purpose(engine):
    """Test that empty detected PII with unknown purpose returns a violation."""
    violation = engine.evaluate({}, "unknown", [])
    assert violation is not None
    assert violation.severity == "HIGH"
    assert violation.declared_purpose == "unknown"
    assert violation.expected_pii == set()
    assert violation.actual_pii == set()
    assert violation.excess_pii == set()
