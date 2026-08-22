# DPDPA Privacy Sentinel — App Walkthrough & Demo Guide

> **Purpose**: Step-by-step guide for the hackathon demo. Explains how the app works, what each screen does, and how to demonstrate DPDP compliance monitoring to judges.

---

## 🎯 What This App Does

**Privacy Sentinel** is a real-time DPDPA (Digital Personal Data Protection Act, 2023) compliance monitoring system. It ingests telemetry logs from any application (we use a **MERN Ecommerce** app as the demo source), detects PII leakage, purpose violations, and retention issues — then provides AI-powered remediation advice.

### The Core Flow

```
MERN Ecommerce App (logs) 
    → Raspberry Pi Edge Gateway (PII masking + HMAC signing)
        → FastAPI Cloud Backend (compliance engine + AI agent)
            → React Dashboard (real-time monitoring + alerts)
```

---

## 🏗️ Architecture Overview

### 1. Edge Layer — Raspberry Pi Gateway (`:8080`)
- **What it does**: Intercepts raw telemetry before it leaves the edge
- **PII Detection**: Regex-based detection of Aadhaar, PAN, Phone, Email
- **Masking**: Replaces PII with masked versions (`********8899`, `AB*****F`, `******3210`, `a***@gmail.com`)
- **Integrity**: Signs every event with HMAC-SHA256 before forwarding
- **Reliability**: Persistent HTTP client with connection pooling + retry-on-failure (3 attempts with backoff)
- **Logging**: Prints detailed before/after comparison in terminal
- **Endpoints**:
  - `POST /collect` — Receive, mask, sign, forward events
  - `POST /demo/redact` — Demo-only: show before/after without forwarding
  - `GET /health` — Health check
  - `GET /status` — Metrics (collected, forwarded, filtered counts)

### 2. Cloud Backend — FastAPI (`:8000`)
- **Event Ingestion**: `POST /api/v1/events/ingest` — Queues events into Redis Stream
- **Stream Consumer**: Background worker reads Redis Stream, runs compliance engine
- **Compliance Engine**: Deterministic rule evaluation across 3 pillars:
  - **PII Leakage** (DPDP Sec 8(5)): Detects raw PII in log payloads
  - **Purpose Limitation** (DPDP Sec 6(1)): Compares declared purpose vs actual PII collected
  - **Retention Violation** (DPDP Sec 8(7)): Checks data age against declared retention policy
- **AI Agent**: RAG pipeline (GPT-4o-mini + DPDP Knowledge Base) for explanations
- **Security**: AES-256-GCM field encryption, HMAC-SHA256 event signing
- **Storage**: PostgreSQL (events + incidents), Redis (streams + pub/sub)

### 3. Frontend Dashboard — React + Vite (`:5173`)
- **Dashboard**: Compliance score gauge, 3-pillar breakdown, live incident feed
- **Incidents**: Filterable table with severity/pillar/status columns
- **Incident Detail**: Full violation info, remediation steps, AI explanation button
- **Rules**: Compliance rule catalog with DPDP section references
- **AI Compliance Agent**: Full-page chatbot for DPDP legal questions
- **Masking Monitor**: Side-by-side before/after PII masking comparison
- **Live Ingest Panel**: Send events through Pi Gateway or direct backend

---

## 📱 Screen-by-Screen Walkthrough

### Screen 1: Dashboard (`/`)

**What judges see**: Overall compliance health at a glance.

| Component | Description |
|---|---|
| **Compliance Score Gauge** | 0-100% score based on clean event ratio + remediation rate |
| **KPI Cards** | Events processed, violations, open incidents, today's activity |
| **3 Compliance Pillars** | PII Leakage / Purpose Limitation / Retention — click to drill down |
| **PII Type Pie Chart** | Breakdown of detected PII types (Aadhaar, PAN, Phone, Email) |
| **Pillar Bar Chart** | Violations per compliance pillar |
| **Live Incident Feed** | Real-time scrolling feed of new violations (clickable) |
| **Live Ingest Panel** | Interactive: paste a log, choose gateway route, watch it get flagged |

**Demo action**: Click a preset log (e.g., "🔀 Mixed PII"), hit Ingest, watch the incident appear live.

---

### Screen 2: Incidents (`/incidents`)

**What judges see**: Full incident management table.

- Filter by **Status** (Open/Investigating/Remediated/Resolved)
- Filter by **Severity** (Critical/High/Medium/Low)
- Filter by **Pillar** (PII Leakage/Purpose Violation/Retention)
- Shows PII types detected per incident
- Click any row to see full details

**Demo action**: Click a pillar card on Dashboard → auto-filters incidents by that pillar.

---

### Screen 3: Incident Detail (`/incidents/:id`)

**What judges see**: Deep dive into a single violation.

| Section | Content |
|---|---|
| **Overview** | Source, pillar, DPDP section, event ID, timestamps |
| **Detected PII** | Tags showing each PII type found |
| **Remediation** | Risk level, penalty (₹50 crore), step-by-step fix, code snippet |
| **Action Buttons** | Mark Investigating → Apply & Mark Remediated → Mark Resolved |
| **AI Explain** | Button to get GPT-4o-mini explanation with DPDP statutory references |

**Demo action**: Click "AI Explain Violation" → show judges the RAG-powered legal analysis. Then click "Apply & Mark Remediated" → watch compliance score recover on Dashboard.

---

### Screen 4: Rules (`/rules`)

**What judges see**: All active compliance rules with severity badges and DPDP section references.

- Search/filter rules
- Each card shows: rule code, title, description, severity, DPDP section

---

### Screen 5: AI Compliance Agent (`/ai-agent`)

**What judges see**: Full-page chatbot for DPDP legal questions.

- 4 suggested prompt cards (Aadhaar penalties, Purpose limitation, Erasure, Edge safeguards)
- Responses show **AI Grounded** vs **Deterministic Policy** badges
- Statutory reference citations below each answer
- Ask anything about DPDP Act 2023

**Demo action**: Ask "What are the penalties for Aadhaar leakage under DPDP?" → show the detailed answer with section references.

---

### Screen 6: Masking Monitor (`/masking`) ⭐ KEY DEMO PAGE

**What judges see**: Real-time side-by-side PII masking comparison.

| Left Column | Right Column |
|---|---|
| **Before — Raw Log** (PII highlighted in red) | **After — Masked Output** (masked values in green) |

- **Sample log buttons**: Pre-built MERN ecommerce log scenarios
- **Custom input**: Paste any log line to see instant masking
- **Auto Stream**: Continuous stream of realistic ecommerce logs
- **Entity tags**: Shows exactly which PII entities were detected (Aadhaar, PAN, Phone, Email)
- **Pi Gateway status**: Green indicator shows edge gateway is online

**Demo action**: Hit "Auto Stream" → judges watch a continuous feed of ecommerce logs being masked in real-time. Then paste a custom log with a judge's fake phone number → instant masking.

---

## 🎬 Complete Demo Instructions

### Pre-Demo Setup (5 min before judges arrive)

Open **4 terminal tabs/windows** on your laptop:

```
Tab 1: Docker + Backend
Tab 2: Frontend
Tab 3: Pi Log Viewer (SSH)
Tab 4: Log Simulator
```

#### Tab 1 — Docker + Backend
```bash
cd ~/Ninad_Practice/appocom

# Start Docker services
sg docker -c "docker compose up -d postgres redis"

# Wait 3 seconds, then start backend
cd backend && PYTHONPATH=. venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### Tab 2 — Frontend
```bash
cd ~/Ninad_Practice/appocom/frontend && npm run dev
```

#### Tab 3 — Pi Gateway Deploy + Live Logs
```bash
# Deploy latest gateway code to Pi
scp -o StrictHostKeyChecking=no -i ~/.ssh/id_pi \
  ~/Ninad_Practice/appocom/edge/raspberry_pi_agent/gateway.py \
  ninad@10.119.232.181:~/appocom/edge/raspberry_pi_agent/gateway.py

# Kill old gateway, start new one
ssh -o StrictHostKeyChecking=no -i ~/.ssh/id_pi ninad@10.119.232.181 \
  "killall uvicorn 2>/dev/null; sleep 1; cd ~/appocom/edge/raspberry_pi_agent && BACKEND_URL=http://10.119.232.25:8000 HMAC_SECRET=dpdp-hmac-secret-key-2026 nohup venv/bin/uvicorn gateway:app --host 0.0.0.0 --port 8080 > /tmp/gateway.log 2>&1 &"

# Watch live logs (keep this visible during demo)
ssh -o StrictHostKeyChecking=no -i ~/.ssh/id_pi ninad@10.119.232.181 "tail -f /tmp/gateway.log"
```

#### Tab 4 — Log Simulator (start when demo begins)
```bash
cd ~/Ninad_Practice/appocom
python3 scripts/ecommerce_log_simulator.py --gateway http://10.119.232.181:8080/collect --interval 3
```

#### Verify Everything Works
```bash
# Quick health checks
curl -s http://localhost:8000/api/v1/dashboard/stats | python3 -m json.tool | head -5
curl -s http://10.119.232.181:8080/health
```

Open browser: http://localhost:5173/ — Dashboard should load.

---

### Demo Script: The 5-Minute Walkthrough

#### Opening (30 seconds)

**Say this:**
> "We built **Privacy Sentinel** — a real-time DPDP Act compliance monitoring system. It sits between your application and your cloud. Every log, every telemetry event passes through our edge gateway running on a Raspberry Pi, where PII is detected, masked, and signed before it touches the internet."

**Show:** Point to the architecture diagram:
```
App Logs → [Pi Edge Gateway] → mask PII → sign HMAC → [Cloud Backend] → compliance engine → [Dashboard]
```

---

#### Part 1: Live Masking Monitor (1.5 min) ⭐ START HERE

1. **Navigate to** `/masking` (Masking Monitor in sidebar)
2. **Click "Auto Stream"** — watch realistic MERN ecommerce logs flow in
3. **Point out to judges:**
   - Left side (red highlights): Raw log with email, phone, Aadhaar, PAN in plain text
   - Right side (green highlights): Same log with PII masked
   - Entity tags at bottom: Shows exactly what was found and how it was masked
4. **Interactive moment:** Ask a judge: "Give me a fake phone number or email"
   - Type it into the custom input → hit "Mask" → instant redaction
5. **Key line:**
   > "All of this masking happens on the Raspberry Pi at the edge. The raw PII never reaches our cloud."

---

#### Part 2: Pi Terminal (30 seconds)

1. **Switch to Tab 3** (SSH terminal with `tail -f /tmp/gateway.log`)
2. **Show the live terminal output:**
   ```
   📥 EDGE TELEMETRY RECEIVED | Source: [order-service] | Purpose: [service_delivery]
      RAW INPUT:      {"log_message": "Order created: email=aarav@gmail.com phone=9876543210"}
   🛡️  REDACTION APPLIED: 2 PII element(s) intercepted & masked at perimeter:
      [1] IN_PHONE_NUMBER  : 9876543210  ──►  ******3210
      [2] EMAIL_ADDRESS    : aarav@gmail.com  ──►  a***@gmail.com
   🔒 MASKED OUTPUT:   {"log_message": "Order created: email=a***@gmail.com phone=******3210"}
   🔐 HMAC-SHA256:     840d987e75f5... (Verified at perimeter)
   🚀 FORWARDING:      http://10.119.232.25:8000/api/v1/events/ingest
   ```
3. **Key line:**
   > "This is the actual Raspberry Pi terminal — you can see every entity detected, the raw value, and the masked output. Then it's HMAC-signed and forwarded to our cloud compliance engine."

---

#### Part 3: Compliance Dashboard (1 min)

1. **Navigate to** `/` (Dashboard)
2. **Point out:**
   - **Compliance Score gauge** (0-100%) — explain it weighs clean stream ratio + remediation rate
   - **3 Compliance Pillars** — PII Leakage, Purpose Limitation, Retention
   - **Live Incident Feed** — incidents appearing in real-time as simulator runs
   - **PII Type Breakdown** pie chart — shows Aadhaar, PAN, Phone, Email distribution
3. **Click a pillar card** → auto-navigates to filtered incidents
4. **Key line:**
   > "The compliance engine evaluates every event against 3 pillars of DPDP: Is PII leaking? Is the declared purpose matching actual collection? Is data being retained too long?"

---

#### Part 4: Incident Detail + AI Agent (1.5 min)

1. **Click any incident** → Incident Detail page
2. **Show:**
   - Source service, pillar, severity, DPDP section reference
   - Detected PII types tags
   - Remediation advice with risk level, penalty (up to ₹250 crore), steps to fix
3. **Click "AI Explain Violation"** → wait for response
   - Show the AI explanation with statutory references
   - Point out the "AI Grounded" badge
4. **Click "Apply & Mark Remediated"**
   - Go back to Dashboard → compliance score should improve
5. **Key line:**
   > "The deterministic engine is the source of truth for detection. The AI agent provides legal context — it's grounded in our DPDP knowledge base, not just hallucinating legal advice."

---

#### Part 5: AI Compliance Agent (30 seconds)

1. **Navigate to** `/ai-agent`
2. **Click a suggested prompt** (e.g., "What are the penalties for Aadhaar leakage?")
3. **Show** the detailed response with DPDP section references
4. **Key line:**
   > "Teams can ask the AI agent any DPDP compliance question. It searches our embedded knowledge base of the Act and its 2025 Rules before generating a response."

---

#### Closing (15 seconds)

> "To summarize: Privacy Sentinel gives you real-time compliance monitoring, edge-based PII masking on a Raspberry Pi, deterministic violation detection, and AI-powered remediation — all built for the Digital Personal Data Protection Act 2023."

---

### Troubleshooting During Demo

| Problem | Quick Fix |
|---|---|
| Pi gateway not responding | `ssh -i ~/.ssh/id_pi ninad@10.119.232.181 "cd ~/appocom/edge/raspberry_pi_agent && killall uvicorn; BACKEND_URL=http://10.119.232.25:8000 HMAC_SECRET=dpdp-hmac-secret-key-2026 nohup venv/bin/uvicorn gateway:app --host 0.0.0.0 --port 8080 > /tmp/gateway.log 2>&1 &"` |
| Masking Monitor shows "Pi Gateway offline" | Check Pi IP hasn't changed: `ssh -i ~/.ssh/id_pi ninad@10.119.232.181 "hostname -I"` |
| Backend not responding | Check Docker: `sg docker -c "docker ps"` — restart if needed |
| Simulator stopped | It auto-reconnects now with backoff. Just restart: `python3 scripts/ecommerce_log_simulator.py --gateway http://10.119.232.181:8080/collect --interval 3` |
| Compliance score stuck at 0 | Ingest some clean events: `python3 scripts/ecommerce_log_simulator.py --count 10 --interval 0.5` |
| SSH connection refused | Try IP directly: `10.119.232.181` instead of `master-pi.local` |
| Frontend not loading | `cd frontend && npm run dev` — check port 5173 isn't in use |
| Logs stopped on Pi terminal | The `tail -f` SSH session may have dropped. Reconnect: `ssh -i ~/.ssh/id_pi ninad@10.119.232.181 "tail -f /tmp/gateway.log"` |
| Gateway crashed silently | Check: `ssh -i ~/.ssh/id_pi ninad@10.119.232.181 "pgrep -a uvicorn"` — if empty, restart gateway |

---

### Judge Q&A Preparation

| Question | Answer |
|---|---|
| "Why Raspberry Pi?" | Edge computing — PII is masked before it leaves the organization's network. DPDP Section 8(5) requires "reasonable security safeguards" — processing at the perimeter is the strongest safeguard. |
| "Why not just use Presidio/NER?" | We use deterministic regex for Indian PII (Aadhaar with Verhoeff checksum, PAN format, Indian phone patterns). ML-based NER has false negatives on structured data like IDs. |
| "How does the compliance score work?" | Weighted: 50% clean stream ratio (events without PII / total) + 50% remediation rate (remediated incidents / total). Open incidents apply a penalty. Score recovers as incidents are resolved. |
| "What's the AI doing vs deterministic?" | Deterministic engine detects violations (ground truth). AI agent provides legal explanations, cites DPDP sections, suggests remediation steps. AI never overrides the deterministic engine. |
| "How do you handle false positives?" | 12-digit numbers that aren't Aadhaar: we use pattern context (field names, surrounding text). PAN has strict 5L4D1L format. Phone numbers must start with 6-9 (India-specific). |
| "What happens if the Pi goes down?" | Events can be sent directly to the backend (fallback route in the dashboard). The Pi is an additional security layer, not a single point of failure. |
| "Is this production-ready?" | This is a compliance monitoring agent, not a WAF. In production, you'd add: rate limiting, mutual TLS between Pi and cloud, persistent event queuing on Pi (SQLite), and alerting integrations. |
| "Why not just encrypt everything?" | Encryption protects data at rest. Masking prevents PII from appearing in logs/monitoring at all. Both are needed — we do AES-256-GCM for storage AND masking for telemetry. |
| "What Indian PII types do you detect?" | Aadhaar (12 digits), PAN (5L4D1L), Indian phone (10 digits starting 6-9, optional +91), and email addresses. Extensible with regex patterns. |

---

## 🚀 Quick Start Commands

### Start Everything (Copy-Paste Ready)
```bash
# 1. Docker (PostgreSQL + Redis)
sg docker -c "docker compose up -d postgres redis"

# 2. Backend (new terminal)
cd ~/Ninad_Practice/appocom/backend && PYTHONPATH=. venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

# 3. Frontend (new terminal)
cd ~/Ninad_Practice/appocom/frontend && npm run dev

# 4. Deploy & start Pi Gateway
scp -o StrictHostKeyChecking=no -i ~/.ssh/id_pi ~/Ninad_Practice/appocom/edge/raspberry_pi_agent/gateway.py ninad@10.119.232.181:~/appocom/edge/raspberry_pi_agent/gateway.py
ssh -o StrictHostKeyChecking=no -i ~/.ssh/id_pi ninad@10.119.232.181 "killall uvicorn 2>/dev/null; sleep 1; cd ~/appocom/edge/raspberry_pi_agent && BACKEND_URL=http://10.119.232.25:8000 HMAC_SECRET=dpdp-hmac-secret-key-2026 nohup venv/bin/uvicorn gateway:app --host 0.0.0.0 --port 8080 > /tmp/gateway.log 2>&1 &"

# 5. Watch Pi logs (new terminal — keep visible during demo)
ssh -o StrictHostKeyChecking=no -i ~/.ssh/id_pi ninad@10.119.232.181 "tail -f /tmp/gateway.log"

# 6. Start ecommerce log simulator (new terminal)
cd ~/Ninad_Practice/appocom && python3 scripts/ecommerce_log_simulator.py --gateway http://10.119.232.181:8080/collect --interval 3
```

### Stop Everything
```bash
pkill -f uvicorn; pkill -f vite
sg docker -c "docker compose down"
ssh -o StrictHostKeyChecking=no -i ~/.ssh/id_pi ninad@10.119.232.181 "killall uvicorn 2>/dev/null"
```

---

## 📋 DPDP Compliance Analysis: MERN Ecommerce App

Based on analysis of [AnantDuhan/MERN-Ecommerce](https://github.com/AnantDuhan/MERN-Ecommerce):

### ✅ What's Compliant
| Control | Implementation |
|---|---|
| Password storage | bcryptjs with salt rounds 12 |
| Session tokens | JWT signed with secret key |
| Reset tokens | SHA256 hashed before storage |
| Cookie security | httpOnly flag set |
| Payment data | Stripe handles PCI compliance |
| Transport | S3/SES use HTTPS |

### ❌ DPDP Violations Detected by Our System
| # | Violation | DPDP Section | Severity |
|---|---|---|---|
| 1 | PII in `console.log()` — emails, phones, names in plain text | Sec 8(5) | Critical |
| 2 | Marketing analytics collecting phone numbers declared for OTP only | Sec 6(1) | High |
| 3 | No field-level encryption on WhatsApp, addresses in MongoDB | Sec 8(5) | High |
| 4 | No data retention policy or automatic deletion | Sec 8(7) | Medium |
| 5 | Stack traces expose user emails and Aadhaar in error logs | Sec 8(5) | Critical |

### 🛡️ How Privacy Sentinel Fixes Each
| Violation | Our Solution |
|---|---|
| PII in logs | Edge gateway masks PII (Aadhaar, PAN, Phone, Email) before cloud storage |
| Purpose violations | Purpose engine compares declared purpose vs actual PII fields collected |
| No field encryption | AES-256-GCM field encryption for sensitive columns at rest |
| Missing retention | Retention auditor flags data exceeding declared retention period |
| Error log exposure | All telemetry passes through masking pipeline — errors included |
