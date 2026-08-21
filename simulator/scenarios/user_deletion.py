import random
from simulator.generators.retention_events import generate_retention_violation, generate_erasure_violation

def generate_events(count):
    events = []
    for _ in range(count):
        if random.random() < 0.5:
            event = generate_retention_violation()
        else:
            event = generate_erasure_violation()
        event["service_name"] = "user_management"
        events.append(event)
    return events
