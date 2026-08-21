import threading

class Metrics:
    def __init__(self):
        self._lock = threading.Lock()
        self._counters = {
            "events_received": 0,
            "events_processed": 0,
            "events_failed": 0,
            "pii_detections": 0,
            "redactions": 0,
            "sends_success": 0,
            "sends_failed": 0
        }
        
    def increment(self, name: str, value: int = 1):
        with self._lock:
            if name in self._counters:
                self._counters[name] += value
                
    def get(self, name: str) -> int:
        with self._lock:
            return self._counters.get(name, 0)
            
    def get_all(self) -> dict:
        with self._lock:
            return dict(self._counters)

metrics = Metrics()
