import time
from .metrics import metrics

class HealthStatus:
    def __init__(self):
        self.start_time = time.time()
        self.queue_depth = 0
        self.backend_connected = False
        self.last_successful_send = None
        self.redaction_mode = "UNKNOWN"
        self.version = "1.0.0"

health_status = HealthStatus()

def update_queue_depth(depth: int):
    health_status.queue_depth = depth

def update_backend_status(connected: bool):
    health_status.backend_connected = connected

def record_send_success():
    health_status.last_successful_send = time.time()
    update_backend_status(True)

def get_health() -> dict:
    return {
        "status": "healthy" if health_status.backend_connected or health_status.queue_depth < 9000 else "degraded",
        "uptime_seconds": int(time.time() - health_status.start_time),
        "queue_depth": health_status.queue_depth,
        "backend_connected": health_status.backend_connected,
        "events_processed": metrics.get("events_processed"),
        "events_failed": metrics.get("events_failed"),
        "events_redacted": metrics.get("redactions"),
        "pii_detected_count": metrics.get("pii_detections"),
        "last_successful_send": health_status.last_successful_send,
        "redaction_mode": health_status.redaction_mode,
        "version": health_status.version
    }
