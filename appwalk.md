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

### Screen 6: Masking Monitor (`/masking`) ⭐ NEW

**What judges see**: Real-time side-by-side PII masking comparison.

| Left Column | Right Column |
|---|---|
| **Before — Raw Log** (PII highlighted in red) | **After — Masked Output** (masked values in green) |

- **Sample log buttons**: Pre-built MERN ecommerce log scenarios
- **Custom input**: Paste any log line to see instant masking
- **Auto Stream**: Continuous stream of realistic ecommerce logs
- **Entity tags**: Shows exactly which PII entities were detected (Aadhaar, PAN, Phone, Email)

**Demo action**: Hit "Auto Stream" → judges watch a continuous feed of ecommerce logs being masked in real-time. Then paste a custom log with a judge's fake phone number → instant masking.

---

## 🎬 Recommended Demo Script (5 minutes)

### Opening (30s)
> "We built a real-time DPDP compliance monitoring agent. It sits between your application and your cloud — every log, every telemetry event passes through our edge gateway on a Raspberry Pi."

### Part 1: Live Masking (1 min)
1. Open **Masking Monitor** page
2. Hit **Auto Stream** — continuous ecommerce logs flowing
3. Point out: "See the raw log on the left with exposed Aadhaar, PAN, phone? On the right, everything is masked at the edge before it leaves the device."
4. Ask a judge to type a fake phone number or email → paste it → instant masking

### Part 2: Compliance Dashboard (1 min)
1. Switch to **Dashboard**
2. Show compliance score, 3 pillars, live incident feed
3. Click a pillar → drill into filtered incidents

### Part 3: Incident Resolution (1 min)
1. Click an incident → show full violation details
2. Click **"AI Explain Violation"** → show RAG-powered legal analysis
3. Click **"Apply & Mark Remediated"** → show compliance score recovery

### Part 4: AI Agent (30s)
1. Open **AI Compliance Agent**
2. Ask: "What security safeguards are required under DPDP Section 8(5)?"
3. Show statutory references in the response

### Part 5: Terminal Demo (1 min)
1. Show SSH terminal with `tail -f /tmp/gateway.log` on Raspberry Pi
2. Send an event → watch the detailed redaction table appear in real-time
3. Explain: "This is the edge gateway running on a Raspberry Pi — PII never leaves the device unmasked."

---

## 🚀 Quick Start Commands

### Start Everything
```bash
# 1. Docker (PostgreSQL + Redis)
sg docker -c "docker compose up -d postgres redis"

# 2. Init DB (first time only)
sg docker -c "docker exec -i appocom-postgres psql -U postgres -d appocom" < backend/db/init.sql

# 3. Backend
cd backend && PYTHONPATH=. venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

# 4. Frontend
cd frontend && npm run dev

# 5. Pi Gateway (SSH)
ssh -i ~/.ssh/id_pi ninad@10.119.232.181 "cd ~/appocom/edge/raspberry_pi_agent && BACKEND_URL=http://10.119.232.25:8000 HMAC_SECRET=dpdp-hmac-secret-key-2026 nohup venv/bin/uvicorn gateway:app --host 0.0.0.0 --port 8080 > /tmp/gateway.log 2>&1 &"

# 6. Watch Pi logs
ssh -i ~/.ssh/id_pi ninad@10.119.232.181 "tail -f /tmp/gateway.log"

# 7. Start ecommerce log simulator
python3 scripts/ecommerce_log_simulator.py --gateway http://10.119.232.181:8080/collect --interval 3
```

### Stop Everything
```bash
pkill -f uvicorn; pkill -f vite
sg docker -c "docker compose down"
ssh -i ~/.ssh/id_pi ninad@10.119.232.181 "killall uvicorn"
```

---

## 📋 DPDP Compliance Checks for the MERN Ecommerce App

Based on analysis of [AnantDuhan/MERN-Ecommerce](https://github.com/AnantDuhan/MERN-Ecommerce):

### ✅ What's Compliant
- Passwords encrypted with **bcryptjs** (salt rounds: 12)
- JWT tokens signed with secret key
- Password reset tokens hashed with SHA256
- httpOnly cookies prevent XSS
- Stripe handles PCI-compliant payment processing
- S3/SES use HTTPS (encrypted in transit)

### ❌ DPDP Violations Detected by Our System
1. **PII Leakage in Logs** (Sec 8(5)): `console.log()` statements expose emails, phone numbers, and user names in plain text
2. **Purpose Violation** (Sec 6(1)): Marketing analytics collecting phone numbers declared only for OTP authentication
3. **No Field-Level Encryption** (Sec 8(5)): WhatsApp numbers, shipping addresses stored in MongoDB without encryption
4. **Retention Policy Absent** (Sec 8(7)): No data expiry or automatic deletion configured
5. **Excessive PII in Error Logs**: Stack traces contain user emails and Aadhaar numbers

### 🛡️ How Privacy Sentinel Fixes It
| Issue | Our Solution |
|---|---|
| PII in logs | Edge gateway masks PII before it reaches cloud storage |
| Purpose violations | Purpose engine compares declared vs actual PII collected |
| No encryption | AES-256-GCM field encryption for sensitive data at rest |
| Missing retention | Retention auditor flags data exceeding declared retention period |
| Error log exposure | All telemetry passes through masking pipeline before persistence |
