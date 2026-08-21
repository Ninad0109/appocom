# DPDP Privacy Sentinel — Architecture

> **Version:** Phase 1 (Core) + Phase 2 (Edge Gateway) + Phase 3 (RAG AI Agent & Field Cryptography)
> **Last Updated:** 2026-08-22

---

## 1. System Overview

DPDP Privacy Sentinel is an autonomous, real-time compliance monitoring system for India's Digital Personal Data Protection Act (DPDP, 2023). It inspects application telemetry at the edge, processes it through a deterministic compliance pipeline, provides AI-driven RAG analysis, encrypts stored fields with AES-256-GCM, verifies signatures via HMAC-SHA256, and surfaces violations on a live sentinel dashboard.

```
Application / Edge Sensors / Judges Live Ingestion
        │
        ▼
┌──────────────────────────────────────────────┐
│  Raspberry Pi Edge Gateway (:8080)           │
│  ┌────────────────────────────────────────┐  │
│  │ Local PII Regex Filter & Redactor     │  │
│  │ HMAC-SHA256 Event Signer               │  │
│  │ Local Buffer & Async Forwarder         │  │
│  │ Status & Metric Reporter (/status)     │  │
│  └────────────────────────────────────────┘  │
└──────────────────────┬───────────────────────┘
                       │ HTTP/HTTPS (HMAC Signed)
                       ▼
┌──────────────────────────────────────────────┐
│  FastAPI Main Backend (:8000)                │
│  POST /api/v1/events/ingest                  │
└──────────────────────┬───────────────────────┘
                       │ XADD
                       ▼
┌──────────────────────────────────────────────┐
│  Redis Streams                               │
│  privacy_events_stream                       │
└──────────────────────┬───────────────────────┘
                       │ XREADGROUP
                       ▼
┌──────────────────────────────────────────────┐
│  Stream Worker (Consumer Group)              │
└──────────────────────┬───────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
┌──────────────┐┌──────────────┐┌──────────────┐
│ PII Detector ││Purpose Engine││ Retention    │
│ (7 Recogniz.)││(Minimization)││ Auditor      │
└───────┬──────┘└──────┬───────┘└──────┬───────┘
        └──────────────┼───────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│  Deterministic Compliance Engine             │
│  (Source of Truth)                           │
└──────────────┬──────────────────────┬────────┘
               │                      │
       ┌───────┴───────┐              ▼
       ▼               ▼      ┌─────────────────────────┐
┌─────────────┐ ┌────────────┐│ AI Compliance Agent     │
│ PostgreSQL  │ │ Redis      ││ (RAG + GPT-4o-mini      │
│ 16 + pgcrypto │ Pub/Sub    ││  Knowledge Base)        │
│(AES-256-GCM)│ └─────┬──────┘└─────────────────────────┘
└─────────────┘       ▼
               ┌─────────────┐
               │  WebSocket  │
               │  /ws/live   │
               └──────┬──────┘
                      ▼
┌──────────────────────────────────────────────┐
│  React Live Sentinel Dashboard (:5173)       │
│  • Circular Compliance Gauge (0-100%)        │
│  • 3-Pillars Declared vs Actual Status       │
│  • Live Interactive Ingest Panel             │
│  • Persistent Slide-Out AI Chat Drawer       │
│  • Rules Catalog & Dynamic Incidents Explorer│
└──────────────────────────────────────────────┘
```

---

## 2. Technology Stack

| Layer | Technology | Justification |
|:---|:---|:---|
| **Backend** | Python 3.12, FastAPI, Uvicorn | Async, high-performance, Pydantic validation |
| **Database** | PostgreSQL 16 + pgcrypto | Partitioned tables, JSONB, AES-256-GCM encryption |
| **Stream Queue** | Redis Streams | Lightweight, consumer groups, at-least-once delivery |
| **Real-time** | Redis Pub/Sub + WebSocket | Sub-millisecond broadcast to dashboard |
| **PII Detection** | Microsoft Presidio + Custom Recognizers | 7 Indian PII types, Verhoeff validation |
| **AI / RAG Layer** | OpenAI AsyncClient + aicredits.in (`gpt-4o-mini`) | DPDP knowledge base (15+ chunks), section citations |
| **Security** | `cryptography` (AES-256-GCM), `hmac` (HMAC-SHA256) | Field encryption and edge message integrity |
| **Frontend** | React 18, TypeScript, Tailwind v4, Recharts, TanStack Query | Modern dark UI, real-time sync, interactive live test panel |
| **Edge Gateway** | FastAPI, Uvicorn, Async httpx | Runs standalone on Raspberry Pi 4B (:8080) |
| **Infrastructure** | Docker Compose | Local and Pi container orchestration |

---

## 3. Core Components

### 3.1 PII Detector
- 7 custom recognizers for Indian PII: Aadhaar (Verhoeff checksum), PAN, Phone Number, IFSC, Bank Account, Passport, Email.
- Confidence threshold: 0.50.
- Source: [`pii_detector.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/pii_detector.py)

### 3.2 Purpose Engine
- Declared purpose policies: `otp_authentication`, `service_delivery`, `payment_processing`, `kyc_verification`, `customer_support`, `marketing_analytics`.
- Evaluates declared vs. actual collection; flags unauthorized attributes as purpose violations.
- Source: [`purpose_engine.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/purpose_engine.py)

### 3.3 Retention & Erasure Auditor
- Verifies records against declared retention policies and identifies unfulfilled or overdue erasure requests.
- Source: [`retention_auditor.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/retention_auditor.py)

### 3.4 Deterministic Compliance Engine
- Orchestrates evaluations across all 3 pillars (Purpose Limitation, PII Leakage, Retention & Erasure).
- Acts as the immutable source of truth for compliance scores and incident creation.
- Source: [`compliance_engine.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/compliance_engine.py)

### 3.5 AI Compliance Agent & RAG Engine
- Embedded DPDP Act Knowledge Base with sections covering processing, purpose limitation, notice, erasure, penalties, and security rules.
- Generates comprehensive regulatory explanations, risk scores, and step-by-step remediation advice with graceful deterministic fallback.
- Sources: [`knowledge_base.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/ai/knowledge_base.py), [`rag_engine.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/ai/rag_engine.py), [`agent.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/ai/agent.py)

### 3.6 Cryptography & Integrity
- **AES-256-GCM Field Encryption:** Encrypts sensitive fields with authentication tags before storage.
- **HMAC-SHA256 Event Signing:** Edge gateway signs incoming events to verify authenticity and prevent tampering in transit.
- Sources: [`encryption.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/encryption.py), [`integrity.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/integrity.py)

---

## 4. API Surface

| Method | Endpoint | Purpose |
|:---|:---|:---|
| `GET` | `/health` | Service health check |
| `POST` | `/api/v1/events/ingest` | Ingest single event payload |
| `POST` | `/api/v1/events/ingest/batch` | Batch event ingestion |
| `GET` | `/api/v1/incidents` | List incidents (filtered by pillar/severity/status) |
| `GET` | `/api/v1/incidents/{id}` | Incident detail view with remediation advice |
| `PATCH` | `/api/v1/incidents/{id}` | Update incident status (`OPEN`, `INVESTIGATING`, `RESOLVED`) |
| `GET` | `/api/v1/dashboard/stats` | Aggregate compliance metrics & breakdown |
| `GET` | `/api/v1/rules` | Compliance rules catalog |
| `POST` | `/api/v1/rules` | Register new compliance rule |
| `GET` | `/api/v1/remediation/{type}` | Deterministic remediation guidance |
| `GET` | `/api/v1/ai/explain/{type}` | AI/RAG powered regulatory violation explanation |
| `POST` | `/api/v1/ai/chat` | Conversational DPDP compliance advisor |
| `GET` | `/api/v1/ai/health` | AI agent status |
| `POST` | `/api/v1/security/encrypt` | Encrypt plaintext via AES-256-GCM |
| `POST` | `/api/v1/security/decrypt` | Decrypt ciphertext via AES-256-GCM |
| `POST` | `/api/v1/security/sign` | Sign payload with HMAC-SHA256 |
| `POST` | `/api/v1/security/verify` | Verify HMAC-SHA256 signature |
| `GET` | `/api/v1/gateway/status` | Proxy health/status check of Raspberry Pi edge gateway |
| `WS` | `/ws/live` | WebSocket stream for live incident alerts |
