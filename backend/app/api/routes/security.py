from fastapi import APIRouter
from pydantic import BaseModel
from app.core.encryption import get_encryptor
from app.core.integrity import get_signer

router = APIRouter(prefix="/security", tags=["Security"])

class EncryptRequest(BaseModel):
    plaintext: str

class SignRequest(BaseModel):
    event_data: dict

@router.post("/encrypt")
async def encrypt_field(request: EncryptRequest):
    enc = get_encryptor()
    encrypted = enc.encrypt(request.plaintext)
    return {"encrypted": encrypted, "algorithm": "AES-256-GCM"}

@router.post("/decrypt")
async def decrypt_field(request: EncryptRequest):
    enc = get_encryptor()
    decrypted = enc.decrypt(request.plaintext)
    return {"decrypted": decrypted}

@router.post("/sign")
async def sign_event(request: SignRequest):
    signer = get_signer()
    signed = signer.sign_with_timestamp(request.event_data)
    return {"signed_event": signed, "algorithm": "HMAC-SHA256"}

@router.post("/verify")
async def verify_event(request: SignRequest):
    signer = get_signer()
    valid, reason = signer.verify_signed(request.event_data)
    return {"valid": valid, "reason": reason, "algorithm": "HMAC-SHA256"}

@router.get("/info")
async def security_info():
    return {
        "encryption": {"algorithm": "AES-256-GCM", "key_size": 256, "purpose": "Field-level PII encryption at rest"},
        "integrity": {"algorithm": "HMAC-SHA256", "purpose": "Event tamper detection"},
        "transport": {"protocol": "TLS 1.3", "purpose": "Encryption in transit"}
    }
