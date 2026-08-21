import uuid
import random
from datetime import datetime

def get_base_event():
    return {
        "event_id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service_name": "payment_service",
        "event_type": "application_log",
        "environment": "production",
        "metadata": {
            "host": f"node-{random.randint(1, 10)}.internal"
        }
    }

def generate_error_log_with_pii():
    event = get_base_event()
    event["event_type"] = "error_log"
    event["purpose_id"] = "debugging"
    
    logs = [
        "Payment failed for user phone=9876543210 email=user@gmail.com PAN=ABCPD1234E",
        "Authentication error: aadhaar=2234 5678 1234 not found in database",
        "DEBUG: Processing request for account=12345678901234 ifsc=SBIN0001234",
        "Connection reset by peer while syncing passport=A1234567 user@example.com"
    ]
    
    event["payload"] = {
        "log_level": "ERROR",
        "message": random.choice(logs),
        "trace_id": str(uuid.uuid4())
    }
    return event
