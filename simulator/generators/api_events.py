import uuid
import time
import random
from datetime import datetime

def get_base_event():
    return {
        "event_id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service_name": "api_gateway",
        "event_type": "api_request",
        "environment": "production",
        "metadata": {
            "source_ip": f"192.168.1.{random.randint(1, 255)}",
            "user_agent": "Simulator/1.0"
        }
    }

def generate_clean_event():
    event = get_base_event()
    event["payload"] = {
        "action": "health_check",
        "status": "ok",
        "metrics": {"cpu": random.randint(10, 90), "mem": random.randint(10, 90)}
    }
    event["purpose_id"] = "system_monitoring"
    return event

def generate_pii_event(pii_type):
    event = get_base_event()
    event["payload"] = {
        "action": "user_update",
        "user_id": str(uuid.uuid4())
    }
    
    if pii_type == "IN_AADHAAR":
        event["payload"]["aadhaar_number"] = "2234 5678 1234"
    elif pii_type == "IN_PAN":
        event["payload"]["pan_card"] = "ABCPD1234E"
    elif pii_type == "IN_PHONE_NUMBER":
        event["payload"]["mobile"] = "9876543210"
    elif pii_type == "EMAIL_ADDRESS":
        event["payload"]["email"] = "user@example.com"
    elif pii_type == "IN_BANK_ACCOUNT":
        event["payload"]["account_no"] = "1234567890123"
    elif pii_type == "IN_PASSPORT":
        event["payload"]["passport"] = "A1234567"
        
    event["purpose_id"] = "profile_management"
    return event
