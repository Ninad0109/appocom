# DPDP Privacy Sentinel

> Real-time DPDP compliance monitoring for APIs, application logs, and data stores.

**Your privacy policy says one thing. Your application may be doing another.**

Monitor APIs, logs, and data stores in real time. Detect personal-data exposure, purpose violations, and retention failures before they become incidents.

---

## Three Core Pillars

| Pillar | What It Detects | DPDP Section |
|:---|:---|:---|
| 🧠 **Purpose & Minimization** | Unauthorized or excessive personal data collection | Section 4, 5, 6 |
| 🛡️ **PII Leakage** | Unmasked personal data in logs and telemetry | Section 8(5) |
| 🗑️ **Retention & Erasure** | Data retained beyond policy or surviving erasure requests | Section 8(7), 12(3) |

## Architecture

```text
APPLICATION (APIs, Logs, DB)
         │
         ▼
   INGESTION GATEWAY (FastAPI)
         │
         ▼
   Redis Streams (event buffer)
         │
         ▼
   COMPLIANCE ENGINE
   ├── PII Detector (Presidio + 7 Indian PII recognizers)
   ├── Purpose Engine (declared vs actual data comparison)
   └── Retention Auditor (TTL checks, erasure verification)
         │
         ▼
   VIOLATIONS → PostgreSQL + Redis Pub/Sub
         │
         ▼
   LIVE SENTINEL DASHBOARD (React + WebSocket)
         │
         ▼
   REMEDIATION ADVISOR (DPDP-mapped fix suggestions)
```

## Tech Stack

- **Backend**: Python 3.12, FastAPI, Microsoft Presidio, SQLAlchemy 2.0 (async)
- **Database**: PostgreSQL 16 (partitioned tables), Redis 7 (Streams + Pub/Sub)
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, Recharts
- **PII Detection**: 7 custom Indian recognizers (Aadhaar + Verhoeff, PAN, Phone, IFSC, Bank Account, Passport, Email)

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+
- Python 3.12+

### 1. Start infrastructure
```bash
docker-compose up -d postgres redis
```

### 2. Start the backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
uvicorn app.main:app --reload --port 8000
```

### 3. Start the frontend
```bash
cd frontend
npm install
npm run dev
```

### 4. Run the simulator
```bash
cd simulator
python -m simulator --scenario all --count 10 --interval 0.5
```

Open http://localhost:5173 to see the live dashboard.

## Simulator Scenarios

| Scenario | Pillar Tested | What Happens |
|:---|:---|:---|
| `otp` | Purpose Violation | OTP service collects email + Aadhaar (only phone allowed) |
| `payment` | PII Leakage | Error logs contain raw PAN, phone, email |
| `deletion` | Retention/Erasure | Data retained past policy, erasure incomplete |
| `all` | All three pillars | Runs all scenarios sequentially |

## API Endpoints

| Method | Endpoint | Description |
|:---|:---|:---|
| `POST` | `/api/v1/events/ingest` | Ingest event (202 Accepted) |
| `GET` | `/api/v1/incidents` | List incidents (filtered, paginated) |
| `GET` | `/api/v1/incidents/{id}` | Incident detail |
| `PATCH` | `/api/v1/incidents/{id}` | Update incident status |
| `GET` | `/api/v1/dashboard/stats` | Dashboard metrics |
| `GET` | `/api/v1/rules` | List compliance rules |
| `GET` | `/api/v1/remediation/{type}` | Get remediation advice |
| `WS` | `/ws/live` | Real-time event stream |

## License

MIT
