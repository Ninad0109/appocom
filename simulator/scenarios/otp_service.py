import random
from simulator.generators.api_events import get_base_event, generate_clean_event

def generate_events(count):
    events = []
    for _ in range(count):
        if random.random() < 0.7:
            # Violating event
            event = get_base_event()
            event["service_name"] = "otp_service"
            event["purpose_id"] = "otp_authentication"
            event["payload"] = {
                "action": "send_otp",
                "phone_number": "9876543210",
                "email": "user@example.com",
                "aadhaar_hash": "2234 5678 1234",
                "location": {"lat": 19.0760, "lon": 72.8777}
            }
            events.append(event)
        else:
            # Clean event
            event = get_base_event()
            event["service_name"] = "otp_service"
            event["purpose_id"] = "otp_authentication"
            event["payload"] = {
                "action": "send_otp",
                "phone_number": "9876543210"
            }
            events.append(event)
    return events
