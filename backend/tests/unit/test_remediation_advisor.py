import pytest
from app.core.remediation_advisor import get_remediation

def test_remediation_known_types():
    """Test that all known violation types return correct templates with expected structure."""
    known_types = [
        "IN_AADHAAR",
        "IN_PAN",
        "IN_PHONE_NUMBER",
        "EMAIL_ADDRESS",
        "IN_BANK_ACCOUNT",
        "IN_IFSC",
        "IN_PASSPORT",
        "PURPOSE_VIOLATION",
        "RETENTION_VIOLATION",
        "ERASURE_VIOLATION"
    ]
    
    types_with_code_fix = {
        "IN_AADHAAR",
        "IN_PAN",
        "IN_PHONE_NUMBER",
        "EMAIL_ADDRESS",
        "IN_BANK_ACCOUNT"
    }

    for violation_type in known_types:
        remediation = get_remediation(violation_type)
        
        # Verify required keys
        assert "title" in remediation
        assert "risk" in remediation
        assert "dpdp_section" in remediation
        assert "penalty" in remediation
        assert "steps" in remediation
        
        # Verify steps is a non-empty list
        assert isinstance(remediation["steps"], list)
        assert len(remediation["steps"]) > 0
        
        # Verify code_fix exists if expected
        if violation_type in types_with_code_fix:
            assert "code_fix" in remediation
        else:
            assert "code_fix" not in remediation

def test_remediation_unknown_type():
    """Test that an unknown violation type returns the default template with 'Unknown' risk."""
    violation_type = "UNKNOWN_PII_TYPE"
    remediation = get_remediation(violation_type)
    
    assert remediation["title"] == f"Unhandled Violation: {violation_type}"
    assert remediation["risk"] == "Unknown"
    assert remediation["dpdp_section"] == "General Security Safeguards"
    assert remediation["penalty"] == "Unknown"
    assert "steps" in remediation
    assert isinstance(remediation["steps"], list)
    assert len(remediation["steps"]) > 0
    assert "code_fix" not in remediation
