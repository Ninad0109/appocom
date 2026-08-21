"""
Deterministic remediation advice templates (no LLM).
"""

def get_remediation(violation_type: str, **kwargs) -> dict:
    """
    Returns remediation advice for a given violation type.
    """
    templates = {
        "IN_AADHAAR": {
            "title": "Aadhaar Number Exposure",
            "risk": "High",
            "dpdp_section": "Sec 8(5)",
            "penalty": "up to ₹250 crore",
            "steps": [
                "Identify the source of Aadhaar collection.",
                "Ensure Aadhaar data is masked to the last 4 digits before storing or logging.",
                "Verify consent specifically allows Aadhaar collection."
            ],
            "code_fix": "Before: logger.info(f'User Aadhaar: {aadhaar}')\\nAfter: logger.info(f'User Aadhaar: ****{aadhaar[-4:]}')"
        },
        "IN_PAN": {
            "title": "PAN Number Exposure",
            "risk": "High",
            "dpdp_section": "Sec 8(5)",
            "penalty": "up to ₹250 crore",
            "steps": [
                "Mask the middle characters of the PAN.",
                "Store encrypted at rest if full PAN is required for processing."
            ],
            "code_fix": "Before: logger.info(f'PAN: {pan}')\\nAfter: logger.info(f'PAN: {pan[:2]}******{pan[-2:]}')"
        },
        "IN_PHONE_NUMBER": {
            "title": "Phone Number Exposure",
            "risk": "Medium",
            "dpdp_section": "Sec 8(5)",
            "penalty": "Depends on context",
            "steps": [
                "Mask middle digits of phone numbers in logs and views."
            ],
            "code_fix": "Before: log(phone)\\nAfter: log(f'{phone[:2]}****{phone[-4:]}')"
        },
        "EMAIL_ADDRESS": {
            "title": "Email Address Exposure",
            "risk": "Medium",
            "dpdp_section": "Sec 8(5)",
            "penalty": "Depends on context",
            "steps": [
                "Mask the local part of the email address."
            ],
            "code_fix": "Before: log(email)\\nAfter: name, domain = email.split('@'); log(f'{name[:1]}***@{domain}')"
        },
        "IN_BANK_ACCOUNT": {
            "title": "Bank Account Number Exposure",
            "risk": "High",
            "dpdp_section": "Sec 8(5)",
            "penalty": "up to ₹250 crore",
            "steps": [
                "Mask bank account to the last 4 digits."
            ],
            "code_fix": "Before: store(account_no)\\nAfter: store(f'****{account_no[-4:]}')"
        },
        "IN_IFSC": {
            "title": "IFSC Code Exposure",
            "risk": "Low",
            "dpdp_section": "N/A",
            "penalty": "None directly, but indicates financial context",
            "steps": [
                "Review if logging IFSC is necessary."
            ]
        },
        "IN_PASSPORT": {
            "title": "Passport Number Exposure",
            "risk": "High",
            "dpdp_section": "Sec 8(5)",
            "penalty": "up to ₹250 crore",
            "steps": [
                "Mask middle digits of passport numbers."
            ]
        },
        "PURPOSE_VIOLATION": {
            "title": "Purpose Limitation Violation",
            "risk": "High",
            "dpdp_section": "Sec 6(1)",
            "penalty": "up to ₹50 crore",
            "steps": [
                "Remove undeclared fields from data collection.",
                "Update the consent notice to include new purposes if required."
            ]
        },
        "RETENTION_VIOLATION": {
            "title": "Data Retention Violation",
            "risk": "High",
            "dpdp_section": "Sec 8(7)",
            "penalty": "up to ₹250 crore",
            "steps": [
                "Implement TTL pruning on database records."
            ]
        },
        "ERASURE_VIOLATION": {
            "title": "Data Erasure Violation",
            "risk": "High",
            "dpdp_section": "Sec 12(3)",
            "penalty": "up to ₹250 crore",
            "steps": [
                "Propagate deletion requests to all storage layers."
            ]
        }
    }
    
    default_template = {
        "title": f"Unhandled Violation: {violation_type}",
        "risk": "Unknown",
        "dpdp_section": "General Security Safeguards",
        "penalty": "Unknown",
        "steps": ["Review and apply appropriate security measures."]
    }

    return templates.get(violation_type, default_template)
