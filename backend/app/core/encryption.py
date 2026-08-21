"""AES-256-GCM field-level encryption for PII data at rest."""

import base64
import os
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from app.config import settings


class FieldEncryptor:
    """Encrypts/decrypts individual fields using AES-256-GCM."""
    
    def __init__(self, key: str = None):
        raw_key = (key or settings.ENCRYPTION_KEY).encode('utf-8')
        self.key = raw_key[:32].ljust(32, b'\0')
        self.aesgcm = AESGCM(self.key)
    
    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext, return base64-encoded 'nonce:ciphertext'."""
        nonce = os.urandom(12)  # 96-bit nonce for GCM
        ciphertext = self.aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
        combined = nonce + ciphertext
        return base64.b64encode(combined).decode('utf-8')
    
    def decrypt(self, encrypted: str) -> str:
        """Decrypt base64-encoded 'nonce+ciphertext' back to plaintext."""
        combined = base64.b64decode(encrypted)
        nonce = combined[:12]
        ciphertext = combined[12:]
        plaintext = self.aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext.decode('utf-8')
    
    def encrypt_json(self, data: dict) -> str:
        """Encrypt a JSON-serializable dict."""
        return self.encrypt(json.dumps(data))
    
    def decrypt_json(self, encrypted: str) -> dict:
        """Decrypt back to a dict."""
        return json.loads(self.decrypt(encrypted))
    
    def encrypt_pii_fields(self, payload: dict, pii_fields: list[str] = None) -> dict:
        """Encrypt specific PII fields in a payload dict. Returns new dict with encrypted values."""
        if not pii_fields:
            return payload
        result = dict(payload)
        for field in pii_fields:
            if field in result and result[field]:
                result[field] = f"ENC:{self.encrypt(str(result[field]))}"
        return result
    
    def decrypt_pii_fields(self, payload: dict) -> dict:
        """Decrypt any ENC: prefixed fields in payload."""
        result = dict(payload)
        for key, value in result.items():
            if isinstance(value, str) and value.startswith("ENC:"):
                try:
                    result[key] = self.decrypt(value[4:])
                except Exception:
                    result[key] = "[DECRYPTION_FAILED]"
        return result


_encryptor = None

def get_encryptor() -> FieldEncryptor:
    global _encryptor
    if _encryptor is None:
        _encryptor = FieldEncryptor()
    return _encryptor
