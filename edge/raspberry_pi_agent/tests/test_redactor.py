import pytest
from app.redactor import redact_payload

def test_pass_through():
    payload = {"email": "test@example.com"}
    findings = [{"field": "email", "value": "test@example.com", "pii_type": "EMAIL"}]
    
    redacted, report = redact_payload(payload, findings, "PASS_THROUGH")
    
    assert redacted["email"] == "test@example.com"
    assert report["redacted"] is False

def test_pass_metadata_only():
    payload = {"email": "test@example.com"}
    findings = [{"field": "email", "value": "test@example.com", "pii_type": "EMAIL"}]
    
    redacted, report = redact_payload(payload, findings, "PASS_METADATA_ONLY")
    
    assert redacted["email"] == "<REDACTED>"
    assert report["redacted"] is True

def test_redact_sensitive_values():
    payload = {"phone": "9876543210"}
    findings = [{"field": "phone", "value": "9876543210", "pii_type": "PHONE"}]
    
    redacted, report = redact_payload(payload, findings, "REDACT_SENSITIVE_VALUES")
    
    assert redacted["phone"] == "******3210"
    assert report["redacted"] is True

def test_nested_redaction():
    payload = {"user": {"contact": {"email": "test@example.com"}}}
    findings = [{"field": "user.contact.email", "value": "test@example.com", "pii_type": "EMAIL"}]
    
    redacted, _ = redact_payload(payload, findings, "PASS_METADATA_ONLY")
    assert redacted["user"]["contact"]["email"] == "<REDACTED>"
