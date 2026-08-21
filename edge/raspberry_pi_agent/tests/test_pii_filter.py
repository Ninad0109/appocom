import pytest
from app.pii_filter import detect_pii, detect_pii_in_payload

def test_detect_email():
    text = "Contact me at user@example.com for more info."
    findings = detect_pii(text)
    assert len(findings) == 1
    assert findings[0]["pii_type"] == "EMAIL"
    assert findings[0]["value"] == "user@example.com"

def test_detect_phone():
    text = "Call +919876543210 or 9876543210."
    findings = detect_pii(text)
    assert len(findings) == 2
    assert findings[0]["pii_type"] == "PHONE"
    assert findings[0]["value"] == "+919876543210"
    assert findings[1]["pii_type"] == "PHONE"
    assert findings[1]["value"] == "9876543210"

def test_detect_pan():
    text = "My PAN is ABCDE1234F."
    findings = detect_pii(text)
    assert len(findings) == 1
    assert findings[0]["pii_type"] == "PAN"
    assert findings[0]["value"] == "ABCDE1234F"

def test_detect_pii_in_payload():
    payload = {
        "user_info": {
            "contact_email": "test@test.com",
            "mobile": "9876543210",
            "name": "John Doe",
            "id": 123
        },
        "notes": "Here is PAN ABCDE1234F"
    }
    findings = detect_pii_in_payload(payload)
    
    # mobile field triggers suspicious field
    # email field triggers suspicious field
    # contact_email matches email regex
    # mobile matches phone regex
    # notes matches PAN regex
    
    types = [f["pii_type"] for f in findings]
    assert "SUSPICIOUS_FIELD" in types
    assert "EMAIL" in types
    assert "PHONE" in types
    assert "PAN" in types
