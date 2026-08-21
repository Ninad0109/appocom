import uuid
from datetime import datetime, timezone

def normalize_event(raw_event: dict) -> dict:
    if not isinstance(raw_event, dict):
        raise ValueError("raw_event must be a dictionary")
        
    # Validate required basic fields
    if "source_id" not in raw_event:
        raise ValueError("Missing required field: source_id")
    if "event_type" not in raw_event:
        raise ValueError("Missing required field: event_type")
    if "payload" not in raw_event:
        raw_event["payload"] = {}
        
    normalized = dict(raw_event)
    
    # Ensure event_id
    if "event_id" not in normalized:
        normalized["event_id"] = str(uuid.uuid4())
        
    # Ensure timestamp
    if "timestamp" not in normalized:
        normalized["timestamp"] = datetime.now(timezone.utc).isoformat()
        
    # Add edge_metadata
    if "edge_metadata" not in normalized:
        normalized["edge_metadata"] = {}
        
    normalized["edge_metadata"]["received_at"] = datetime.now(timezone.utc).isoformat()
    
    return normalized
