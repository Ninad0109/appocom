"""
Purpose limitation engine that compares declared vs actual data collection.
"""
from dataclasses import dataclass

DEFAULT_PURPOSE_POLICIES = {
    "otp_authentication": {"description": "OTP-based user verification", "allowed_pii_types": {"IN_PHONE_NUMBER"}, "allowed_fields": {"phone_number"}},
    "payment_processing": {"description": "Process user payments", "allowed_pii_types": {"PERSON", "IN_PAN", "IN_BANK_ACCOUNT"}, "allowed_fields": {"name", "card_number", "billing_address", "pan"}},
    "kyc_verification": {"description": "KYC identity verification", "allowed_pii_types": {"IN_AADHAAR", "IN_PAN", "PERSON", "IN_PHONE_NUMBER", "EMAIL_ADDRESS"}, "allowed_fields": {"name", "aadhaar", "pan", "phone", "email", "address"}},
    "customer_support": {"description": "Handle customer queries", "allowed_pii_types": {"PERSON", "IN_PHONE_NUMBER", "EMAIL_ADDRESS"}, "allowed_fields": {"name", "phone", "email", "ticket_id"}},
}

@dataclass
class PurposeViolation:
    severity: str
    declared_purpose: str | None
    expected_pii: set[str]
    actual_pii: set[str]
    excess_pii: set[str]

class PurposeEngine:
    """
    Engine to evaluate purpose limitation compliance.
    """
    def __init__(self, purpose_policies: dict | None = None):
        self.policies = purpose_policies or DEFAULT_PURPOSE_POLICIES

    def evaluate(self, event_data: dict, purpose_id: str | None, detected_pii_types: list[str]) -> PurposeViolation | None:
        """
        Compare actual PII types against allowed PII types for the declared purpose.
        """
        actual_pii_set = set(detected_pii_types)
        
        if not purpose_id:
            return PurposeViolation(
                severity="HIGH",
                declared_purpose=None,
                expected_pii=set(),
                actual_pii=actual_pii_set,
                excess_pii=actual_pii_set
            )

        policy = self.policies.get(purpose_id)
        if not policy:
            return PurposeViolation(
                severity="HIGH",
                declared_purpose=purpose_id,
                expected_pii=set(),
                actual_pii=actual_pii_set,
                excess_pii=actual_pii_set
            )
            
        allowed_pii_types = set(policy.get("allowed_pii_types", []))
        excess_pii = actual_pii_set - allowed_pii_types
        
        if excess_pii:
            return PurposeViolation(
                severity="HIGH" if len(excess_pii) > 1 or "IN_AADHAAR" in excess_pii else "MEDIUM",
                declared_purpose=purpose_id,
                expected_pii=allowed_pii_types,
                actual_pii=actual_pii_set,
                excess_pii=excess_pii
            )
            
        return None
