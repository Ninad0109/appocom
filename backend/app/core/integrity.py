"""HMAC-SHA256 event integrity verification."""

import hashlib
import hmac
import json
import time
from app.config import settings


class EventSigner:
    """Signs and verifies events using HMAC-SHA256."""
    
    def __init__(self, secret: str = None):
        self.secret = (secret or settings.HMAC_SECRET).encode('utf-8')
    
    def sign(self, event_data: dict) -> str:
        """Generate HMAC-SHA256 signature for event data."""
        canonical = json.dumps(event_data, sort_keys=True, separators=(',', ':'))
        signature = hmac.new(self.secret, canonical.encode('utf-8'), hashlib.sha256).hexdigest()
        return signature
    
    def verify(self, event_data: dict, signature: str) -> bool:
        """Verify event signature."""
        expected = self.sign(event_data)
        return hmac.compare_digest(expected, signature)
    
    def sign_with_timestamp(self, event_data: dict) -> dict:
        """Sign event and add signature + timestamp to the data."""
        signed_data = dict(event_data)
        signed_data['_signed_at'] = time.time()
        signed_data['_signature'] = self.sign({k: v for k, v in signed_data.items() if not k.startswith('_signature')})
        return signed_data
    
    def verify_signed(self, signed_data: dict, max_age_seconds: int = 300) -> tuple[bool, str]:
        """Verify a signed event. Returns (valid, reason)."""
        if '_signature' not in signed_data:
            return False, "No signature present"
        
        signature = signed_data['_signature']
        data_without_sig = {k: v for k, v in signed_data.items() if k != '_signature'}
        
        if not self.verify(data_without_sig, signature):
            return False, "Signature verification failed - event may have been tampered with"
        
        if '_signed_at' in signed_data:
            age = time.time() - signed_data['_signed_at']
            if age > max_age_seconds:
                return False, f"Event signature expired ({age:.0f}s old, max {max_age_seconds}s)"
        
        return True, "Valid"


_signer = None

def get_signer() -> EventSigner:
    global _signer
    if _signer is None:
        _signer = EventSigner()
    return _signer
