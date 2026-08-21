import uuid
from datetime import datetime, timedelta

def get_base_event():
    return {
        "event_id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service_name": "data_lifecycle_manager",
        "environment": "production",
        "purpose_id": "compliance_audit",
        "metadata": {}
    }

def generate_retention_violation():
    event = get_base_event()
    event["event_type"] = "retention_check"
    event["payload"] = {
        "data_entity": "user_profile",
        "record_id": str(uuid.uuid4()),
        "created_at": (datetime.utcnow() - timedelta(days=400)).isoformat() + "Z",
        "retention_policy_days": 365,
        "status": "retained",
        "location": "s3://backups/user_profiles/"
    }
    return event

def generate_erasure_violation():
    event = get_base_event()
    event["event_type"] = "erasure_check"
    event["payload"] = {
        "request_id": str(uuid.uuid4()),
        "user_id": str(uuid.uuid4()),
        "erasure_status": {
            "primary_db": "deleted",
            "analytics_copy": "present",
            "redis_cache": "present",
            "backup_storage": "present"
        }
    }
    return event
