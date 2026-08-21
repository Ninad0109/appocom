"""Remediation advice API route."""

from fastapi import APIRouter, HTTPException

from app.core.remediation_advisor import get_remediation

router = APIRouter()


@router.get(
    "/remediation/{violation_type}",
    summary="Get remediation advice for a violation type",
)
async def get_remediation_advice(violation_type: str):
    """
    Get deterministic remediation advice for a specific violation type.

    Supported types: IN_AADHAAR, IN_PAN, IN_PHONE_NUMBER, EMAIL_ADDRESS,
    IN_BANK_ACCOUNT, IN_IFSC, IN_PASSPORT, PURPOSE_VIOLATION,
    RETENTION_VIOLATION, ERASURE_VIOLATION
    """
    advice = get_remediation(violation_type)
    if not advice:
        raise HTTPException(
            status_code=404,
            detail=f"No remediation template for violation type: {violation_type}",
        )
    return advice
