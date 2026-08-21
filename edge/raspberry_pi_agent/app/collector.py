from .normalizer import normalize_event
from .pii_filter import detect_pii_in_payload
from .redactor import redact_payload
from .metrics import metrics
from .config import settings
import logging

logger = logging.getLogger(__name__)

async def process_event(raw_event: dict) -> dict:
    metrics.increment("events_received")
    
    try:
        # 1. Normalize
        event = normalize_event(raw_event)
        
        # 2. PII Detection
        payload = event.get("payload", {})
        findings = detect_pii_in_payload(payload)
        
        # 3. Redaction
        redacted_payload, report = redact_payload(
            payload, 
            findings, 
            settings.REDACTION_MODE
        )
        
        # Update event with redacted payload and metadata
        event["payload"] = redacted_payload
        event["edge_metadata"]["redaction_mode"] = settings.REDACTION_MODE
        event["edge_metadata"]["pii_pre_scan"] = report
        
        if report["pii_detected"]:
            metrics.increment("pii_detections", len(findings))
        if report["redacted"]:
            metrics.increment("redactions")
            
        metrics.increment("events_processed")
        return event
        
    except Exception as e:
        logger.error(f"Failed to process event: {str(e)}")
        metrics.increment("events_failed")
        raise
