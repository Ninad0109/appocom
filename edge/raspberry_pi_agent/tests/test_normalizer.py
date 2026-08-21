import pytest
from app.normalizer import normalize_event

def test_normalize_valid_event():
    raw = {
        "source_id": "sensor-1",
        "event_type": "temp_reading",
        "payload": {"temp": 25.5}
    }
    
    normalized = normalize_event(raw)
    
    assert "event_id" in normalized
    assert "timestamp" in normalized
    assert "edge_metadata" in normalized
    assert "received_at" in normalized["edge_metadata"]
    assert normalized["source_id"] == "sensor-1"

def test_missing_required_fields():
    raw = {"event_type": "temp_reading"}
    with pytest.raises(ValueError, match="Missing required field: source_id"):
        normalize_event(raw)

def test_payload_defaulting():
    raw = {
        "source_id": "sensor-1",
        "event_type": "ping"
    }
    normalized = normalize_event(raw)
    assert normalized["payload"] == {}
