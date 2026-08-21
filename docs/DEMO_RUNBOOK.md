# DPDP Privacy Sentinel — Demo Runbook

> **Duration:** 3–5 minutes
> **Last Updated:** 2026-08-21

---

## Pre-Demo Checklist

```bash
# Run preflight check
./scripts/preflight.sh

# Expected: PREFLIGHT PASSED
```

If preflight fails, fix reported issues before proceeding.

---

## Demo Mode (No Raspberry Pi Required)

Use this when venue networking is unreliable or Pi is unavailable.

### Step 1: Start Infrastructure (30s)

```bash
docker compose up -d
# Wait for PostgreSQL + Redis to be ready
sleep 5
```

### Step 2: Start Backend (10s)

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Step 3: Start Frontend (10s)

```bash
cd frontend
npm run dev
```

### Step 4: Open Dashboard

Open browser: **http://localhost:5173**

Show:
- Empty dashboard (clean state)
- Live/Offline status indicator
- KPI cards at zero

---

## Demo Scenario Sequence

### Scenario 1: Clean Compliant Event (30s)

**Narration:** *"First, let's see what happens when an application correctly handles personal data."*

```bash
cd simulator
python -m simulator --scenario otp --count 1
```

**Show on dashboard:**
- Event appears in Live Feed
- If compliant → no incident created
- KPI: events processed count increases

---

### Scenario 2: Purpose Violation (45s)

**Narration:** *"Now watch what happens when an application collects phone numbers for marketing — but it declared the purpose as OTP authentication."*

```bash
# Send a purpose violation event directly
curl -X POST http://localhost:8000/api/v1/events/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "source_id": "demo-app-001",
    "event_type": "api_request",
    "payload": {
      "endpoint": "/api/marketing/campaign",
      "user_phone": "9876543210",
      "action": "send_promotional_sms"
    },
    "purpose_id": "otp_authentication"
  }'
```

**Show on dashboard:**
- 🔴 New incident appears in Live Feed
- Navigate to Incidents page → show PURPOSE VIOLATION
- Click incident → show:
  - Pillar: PURPOSE LIMITATION
  - Severity: MEDIUM or HIGH
  - Excess PII: IN_PHONE_NUMBER
  - DPDP Section reference
- Click Remediation → show specific guidance

**Key Point:** *"The system detected that phone numbers were used for marketing, violating the declared OTP purpose. This is a Section 5 DPDP violation."*

---

### Scenario 3: PII Leakage in Logs (45s)

**Narration:** *"One of the most common privacy violations — PII accidentally leaked into application logs."*

```bash
curl -X POST http://localhost:8000/api/v1/events/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "source_id": "payment-service",
    "event_type": "error_log",
    "payload": {
      "level": "ERROR",
      "message": "Payment failed for user phone=9876543210 PAN=ABCPE1234F email=testuser@example.com",
      "stack_trace": "PaymentError at line 42"
    }
  }'
```

**Show on dashboard:**
- 🔴 PII EXPOSURE incident
- Multiple PII types detected: Phone, PAN, Email
- Show PII breakdown pie chart updating

**Key Point:** *"The system found three types of personal data in an error log — phone, PAN card, and email. These should never appear in logs."*

---

### Scenario 4: Retention Violation (30s)

**Narration:** *"Organizations must delete personal data after the declared retention period. Let's see what happens when data is kept too long."*

```bash
curl -X POST http://localhost:8000/api/v1/events/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "source_id": "data-warehouse",
    "event_type": "retention_check",
    "payload": {
      "record_id": "user-profile-12345",
      "data_category": "user_profiles",
      "created_at": "2026-05-15T00:00:00Z"
    },
    "retention_policy_days": 30
  }'
```

**Show on dashboard:**
- 🔴 RETENTION VIOLATION
- Show: data is ~97 days old but policy says 30 days
- Severity: HIGH (>2× overdue)

**Key Point:** *"This user profile should have been deleted 67 days ago. Under DPDP Section 8, this is a violation."*

---

### Scenario 5: Erasure Failure (30s)

**Narration:** *"A user requested their data be deleted. The primary database complied, but the analytics backup still has their data."*

```bash
curl -X POST http://localhost:8000/api/v1/events/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "source_id": "deletion-service",
    "event_type": "erasure_check",
    "payload": {
      "principal_id": "user-67890",
      "deletion_requested_at": "2026-07-01T00:00:00Z",
      "storage_locations": [
        {"name": "primary_db", "data_present": false},
        {"name": "analytics_warehouse", "data_present": true},
        {"name": "backup_s3", "data_present": true}
      ]
    }
  }'
```

**Show on dashboard:**
- 🔴 ERASURE FAILURE incident
- Show: primary DB deleted, but analytics + backup still have data
- This is incomplete erasure

**Key Point:** *"The right to erasure under DPDP Section 12 requires deletion across ALL storage locations. Two systems still retain this user's data."*

---

## Full Hardware Demo (With Raspberry Pi)

### Step 1: Show Pi Setup (15s)

**Narration:** *"We place a privacy-aware gateway at the edge — before personal data ever leaves the application environment."*

Show terminal on Pi:
```bash
sudo systemctl status dpdp-edge-gateway
```

Show health:
```bash
curl http://pi-ip:8080/health
```

### Step 2: Send Telemetry Through Pi (30s)

```bash
# From application machine
curl -X POST http://pi-ip:8080/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "source_id": "mobile-app",
    "event_type": "api_request",
    "payload": {
      "endpoint": "/api/profile",
      "phone": "9876543210",
      "email": "user@example.com"
    },
    "purpose_id": "otp_authentication"
  }'
```

### Step 3: Show Redaction (15s)

**Show Pi logs:**
```bash
journalctl -u dpdp-edge-gateway --since "1 min ago" --no-pager
```

**Key Point:** *"Notice the Pi detected phone and email PII, and redacted the values before forwarding. The backend received ********3210 instead of the raw number."*

### Step 4: Show Network Failure Recovery (30s)

1. **Disconnect Pi from network** (pull cable or disable WiFi)
2. Send another event to Pi → show it's buffered locally
3. Show Pi health: `queue_depth: 1, backend_connected: false`
4. **Reconnect network**
5. Show buffered event automatically transmitted
6. Show dashboard updates with the delayed event

**Key Point:** *"The edge gateway buffers events during network failure and retransmits them when connectivity is restored. No data is lost."*

---

## Closing Summary (30s)

Show dashboard with all incidents:
- **Purpose violation** — Section 5
- **PII leakage** — Section 4
- **Retention violation** — Section 8
- **Erasure failure** — Section 12

**Narration:** *"DPDP Privacy Sentinel provides real-time, deterministic compliance monitoring across four pillars of the DPDP Act. The edge gateway ensures privacy at the source, and the compliance engine provides actionable remediation — not just alerts."*

---

## Troubleshooting During Demo

| Problem | Quick Fix |
|:---|:---|
| Dashboard not loading | Check `npm run dev` is running, check CORS |
| No incidents appearing | Check backend logs for worker errors |
| WebSocket shows "Offline" | Refresh page, check backend is running |
| Redis connection error | `docker compose restart redis` |
| PostgreSQL error | `docker compose restart db` |
| Pi not connecting | Check `PI_URL` in `.env`, check HTTPS cert |
| Simulator errors | Check backend URL in simulator config |

---

*Practice this demo at least twice before the actual presentation.*
