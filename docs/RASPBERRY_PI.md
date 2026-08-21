# DPDP Privacy Sentinel — Raspberry Pi Edge Privacy Gateway

> **Status:** Implementation Phase
> **Target Hardware:** Raspberry Pi 4B (4GB+ RAM recommended)
> **OS:** Raspberry Pi OS (64-bit) or Ubuntu Server 24.04

---

## 1. Why Raspberry Pi?

> *"We place a privacy-aware telemetry gateway at the edge so sensitive telemetry can be inspected, minimized, redacted, and buffered before it leaves the environment. Heavy compliance reasoning remains in the backend."*

The Raspberry Pi serves as a **genuine Edge Privacy Gateway** — not a prop. It provides:

1. **Data Minimization at Source** — PII is detected and redacted before transmission
2. **Network Resilience** — Events buffered locally during backend outage
3. **Privacy-by-Design** — Raw personal data never needs to leave the local environment
4. **Edge Processing** — Lightweight validation and normalization at the point of collection

---

## 2. Architecture

```
Application / Mobile App / IoT Device
        │
        │ HTTP POST /ingest
        ▼
┌────────────────────────────────┐
│   Raspberry Pi 4B              │
│                                │
│   ┌──────────┐  ┌───────────┐ │
│   │ Collector │→ │ Normalizer│ │
│   └──────────┘  └─────┬─────┘ │
│                       │       │
│               ┌───────▼──────┐│
│               │ PII Filter   ││
│               │ (regex)      ││
│               └───────┬──────┘│
│                       │       │
│               ┌───────▼──────┐│
│               │ Redactor     ││
│               │ (configurable)│
│               └───────┬──────┘│
│                       │       │
│               ┌───────▼──────┐│
│               │ Local Buffer ││
│               │ (SQLite)     ││
│               └───────┬──────┘│
│                       │       │
│               ┌───────▼──────┐│
│               │ Transport    ││
│               │ (HTTPS)      ││
│               └──────────────┘│
│                                │
│   ┌──────────┐  ┌───────────┐ │
│   │ Health   │  │ Metrics   │ │
│   │ /health  │  │ /metrics  │ │
│   └──────────┘  └───────────┘ │
└────────────────┬───────────────┘
                 │ HTTPS + API Token
                 ▼
         FastAPI Backend
         POST /api/v1/events/ingest
```

---

## 3. Project Structure

```
edge/
└── raspberry_pi_agent/
    ├── app/
    │   ├── main.py          # FastAPI app (collector endpoint + health)
    │   ├── config.py        # Pydantic Settings from .env
    │   ├── collector.py     # Receives telemetry, validates, timestamps
    │   ├── normalizer.py    # Normalizes event format
    │   ├── pii_filter.py    # Lightweight PII detection (regex only)
    │   ├── redactor.py      # Configurable PII redaction
    │   ├── buffer.py        # SQLite-backed durable queue
    │   ├── transport.py     # HTTPS sender with retry/backoff
    │   ├── health.py        # Health check endpoint data
    │   └── metrics.py       # Local metrics tracking
    │
    ├── tests/
    │   ├── test_normalizer.py
    │   ├── test_pii_filter.py
    │   ├── test_redactor.py
    │   ├── test_buffer.py
    │   ├── test_transport.py
    │   └── test_recovery.py
    │
    ├── requirements.txt
    ├── .env.example
    ├── systemd/
    │   └── dpdp-edge-gateway.service
    └── README.md
```

---

## 4. Redaction Modes

| Mode | Behavior | Use Case |
|:---|:---|:---|
| `PASS_METADATA_ONLY` | Only PII metadata sent, no raw values | Production (maximum privacy) |
| `REDACT_SENSITIVE_VALUES` | Values partially masked (e.g., `****3210`) | Default production mode |
| `PASS_THROUGH` | Raw values forwarded (for testing) | Controlled testing only |

---

## 5. Local Buffer (SQLite)

### Normal Operation
```
event → SQLite queue → HTTPS → backend → mark delivered → delete from queue
```

### Network Failure
```
event → SQLite queue → backend unavailable → retain event
```

### Recovery
```
network restored → retry with exponential backoff → backend ACK → delete from queue
```

### Properties
- Bounded queue (configurable max, default 10,000 events)
- Oldest events dropped if queue fills (logged)
- Event IDs preserved for idempotent delivery
- Survives process restart and reboot
- No busy-loop polling — configurable retry interval

---

## 6. Installation

### Prerequisites
```bash
sudo apt update && sudo apt install -y python3 python3-pip python3-venv
```

### Setup
```bash
cd edge/raspberry_pi_agent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your backend URL and API token
```

### Run Manually
```bash
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

---

## 7. systemd Service

### Install
```bash
sudo cp systemd/dpdp-edge-gateway.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable dpdp-edge-gateway
sudo systemctl start dpdp-edge-gateway
```

### Management
```bash
sudo systemctl status dpdp-edge-gateway    # Check status
sudo systemctl stop dpdp-edge-gateway      # Stop
sudo systemctl restart dpdp-edge-gateway   # Restart
journalctl -u dpdp-edge-gateway -f         # Follow logs
journalctl -u dpdp-edge-gateway --since "5 min ago"  # Recent logs
```

---

## 8. Configuration (.env)

```env
# Backend connection
BACKEND_URL=https://your-backend.example.com
API_TOKEN=your-secure-token-here

# Edge gateway settings
EDGE_PORT=8080
EDGE_HOST=0.0.0.0

# Redaction mode: PASS_METADATA_ONLY | REDACT_SENSITIVE_VALUES | PASS_THROUGH
REDACTION_MODE=REDACT_SENSITIVE_VALUES

# Buffer settings
MAX_QUEUE_SIZE=10000
RETRY_INTERVAL_SECONDS=5
MAX_RETRY_BACKOFF_SECONDS=300

# TLS
VERIFY_TLS=true
```

---

## 9. Health Endpoint

`GET /health`

```json
{
  "status": "healthy",
  "uptime_seconds": 3600,
  "queue_depth": 0,
  "backend_connected": true,
  "events_processed": 100,
  "events_failed": 0,
  "events_redacted": 85,
  "pii_detected_count": 42,
  "last_successful_send": "2026-08-21T14:30:00Z",
  "redaction_mode": "REDACT_SENSITIVE_VALUES",
  "version": "1.0.0"
}
```

---

## 10. Test Plan

| Test | Description | Expected |
|:---|:---|:---|
| A. Boot | Pi boots → gateway starts automatically | Service active |
| B. Normal telemetry | App → Pi → backend → dashboard | Event visible |
| C. PII detection | Synthetic PII sent → Pi detects + redacts | Redacted event forwarded |
| D. Network failure | Disconnect network → events buffered | Queue depth increases |
| E. Recovery | Reconnect → buffered events sent | Dashboard updates |
| F. Reboot | Power cycle Pi → service auto-starts | Buffered events safe |
| G. Backend failure | Backend down → Pi keeps buffering | No data loss |
| H. Duplicate delivery | Same event retried → backend idempotent | Single incident |
| I. Malformed event | Invalid input → Pi rejects | 422 error |
| J. Resources | Measure CPU/RAM/disk/temperature | Within limits |

---

*This document will be updated as the edge gateway is implemented and tested.*
