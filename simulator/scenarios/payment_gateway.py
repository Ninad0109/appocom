from simulator.generators.log_events import generate_error_log_with_pii

def generate_events(count):
    events = []
    for _ in range(count):
        event = generate_error_log_with_pii()
        event["service_name"] = "payment_gateway"
        events.append(event)
    return events
