# DPDP Privacy Sentinel — Architecture

> **Version:** Phase 1 (Core) + Phase 2 (Edge Gateway)
> **Last Updated:** 2026-08-21

---

## 1. System Overview

DPDP Privacy Sentinel is a real-time compliance monitoring system for India's Digital Personal Data Protection Act (DPDP, 2023). It inspects application telemetry at the edge, processes it through a deterministic compliance pipeline, and surfaces violations with grounded remediation guidance.

```
Application / Test Application
        │
        ▼
┌─────────────────────────┐
│  Raspberry Pi Edge      │
│  Privacy Gateway        │
│  ┌───────────────────┐  │
│  │ Collector         │  │
│  │ Normalizer        │  │
│  │ PII Pre-Filter    │  │
│  │ Redactor          │  │
│  │ Local Buffer      │  │
│  │ Secure Transport  │  │
│  └───────────────────┘  │
└────────────┬────────────┘
             │ HTTPS
             ▼
┌─────────────────────────┐
│  FastAPI Gateway        │
│  POST /events/ingest    │
└────────────┬────────────┘
             │ XADD
             ▼
┌─────────────────────────┐
│  Redis Streams          │
│  privacy_events_stream  │
└────────────┬────────────┘
             │ XREADGROUP
             ▼
┌─────────────────────────┐
│  Stream Worker          │
│  (Consumer Group)       │
└────────────┬────────────┘
             │
     ┌───────┼───────┐
     ▼       ▼       ▼
┌────────┐ ┌──────┐ ┌──────────┐
│PII     │ │Purpose│ │Retention │
│Detector│ │Engine │ │Auditor   │
└───┬────┘ └──┬───┘ └────┬─────┘
    └─────────┼──────────┘
              ▼
┌─────────────────────────┐
│  Compliance Engine      │
│  (Source of Truth)      │
└────────────┬────────────┘
        ┌────┴────┐
        ▼         ▼
┌──────────┐ ┌──────────┐
│PostgreSQL│ │Redis     │
│(persist) │ │Pub/Sub   │
└──────────┘ └────┬─────┘
                  ▼
           ┌──────────┐
           │WebSocket │
           │/ws/live  │
           └────┬─────┘
                ▼
         ┌──────────┐
         │React     │
         │Dashboard │
         └──────────┘
```

---

## 2. Technology Stack

| Layer | Technology | Justification |
|:---|:---|:---|
| **Backend** | Python 3.12, FastAPI | Async, high-performance, Pydantic validation |
| **Database** | PostgreSQL 16 | Partitioned tables, JSONB, ACID transactions |
| **Stream Queue** | Redis Streams | Lightweight, consumer groups, at-least-once delivery |
| **Real-time** | Redis Pub/Sub + WebSocket | Sub-millisecond broadcast to dashboard |
| **PII Detection** | Microsoft Presidio + custom recognizers | Extensible, 7 Indian PII types, Verhoeff validation |
| **Frontend** | React 18, TypeScript, Tailwind, Recharts | Interactive dashboard with live updates |
| **Edge** | Python (lightweight), SQLite buffer | Runs on Raspberry Pi 4B, minimal dependencies |
| **Infrastructure** | Docker Compose | Single-command development environment |

---

## 3. Core Components

### 3.1 PII Detector

- 7 custom recognizers for Indian PII: Aadhaar (Verhoeff), PAN, Phone, IFSC, Bank Account, Passport, Email
- Confidence threshold: 0.50
- Source: [`pii_detector.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/pii_detector.py)

### 3.2 Purpose Engine

- 4 purpose policies: `otp_authentication`, `payment_processing`, `kyc_verification`, `customer_support`
- Set-difference detection: excess PII types trigger violations
- Severity: MEDIUM (single excess) → HIGH (Aadhaar or 3+ excess)
- Source: [`purpose_engine.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/purpose_engine.py)

### 3.3 Retention Auditor

- Age-based retention check with configurable policy days
- Erasure verification across multiple storage locations
- Severity: MEDIUM (≤2× overdue) → HIGH (>2× overdue)
- Source: [`retention_auditor.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/retention_auditor.py)

### 3.4 Compliance Engine

- Orchestrates PII + Purpose + Retention checks
- Routes events by `event_type`: `api_request`, `error_log`, `retention_check`, `erasure_check`
- Deterministic — no LLM involvement in detection
- Source: [`compliance_engine.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/compliance_engine.py)

### 3.5 Remediation Advisor

- 10 deterministic templates covering all violation types
- Maps to DPDP Act sections (Section 4, 5, 6, 8, etc.)
- Source: [`remediation_advisor.py`](file:///home/ninad0109/Ninad_Practice/appocom/backend/app/core/remediation_advisor.py)

---

## 4. Data Flow

### 4.1 Event Lifecycle

```
1. Event submitted       → POST /api/v1/events/ingest → 202 Accepted
2. Event queued          → Redis XADD to privacy_events_stream
3. Event consumed        → XREADGROUP by compliance_workers group
4. Payload flattened     → Recursive key-value extraction for PII scanning
5. PII detected          → Presidio analyzer with 7 custom recognizers
6. Purpose checked       → Against declared purpose policies
7. Retention checked     → Against retention_policy_days
8. Findings generated    → list[dict] with pillar, severity, summary
9. Event persisted       → PostgreSQL privacy_events table
10. Incidents created    → PostgreSQL compliance_incidents table
11. Violations broadcast → Redis Pub/Sub "violations" channel
12. Dashboard updated    → WebSocket /ws/live → React Query invalidation
```

### 4.2 PII Data Exposure Map

| Stage | Raw PII Present? | Notes |
|:---|:---|:---|
| Edge (Pi) | Yes → Redacted | PII detected and redacted before transmission |
| Ingestion API | Depends on mode | Pass-through or redacted depending on Pi config |
| Redis Stream | ⚠️ Yes (transient) | Trimmed at ~1M entries |
| PostgreSQL `privacy_events.payload` | ⚠️ Yes (permanent) | Known concern — to be mitigated |
| ComplianceIncident | ✅ No | Only entity_type metadata stored |
| WebSocket broadcast | ✅ No | Only incident summary, no raw PII |
| Dashboard | ✅ No | Displays metadata only |

---

## 5. Security Boundaries

### Edge (Raspberry Pi)
- Telemetry collection and validation
- Lightweight PII detection (patterns only)
- Configurable redaction
- Local buffering during network failure
- HTTPS transport with API token authentication

### Cloud (Backend)
- Full compliance evaluation with all detectors
- Historical correlation and auditing
- Database persistence
- RAG explanations (Phase 3)
- Dashboard serving

---

## 6. Database Schema

| Table | Purpose | Key Columns |
|:---|:---|:---|
| `privacy_events` | Raw event storage | `id`, `event_type`, `source_id`, `payload` (JSONB), `created_at` |
| `compliance_incidents` | Violation records | `id`, `source_event_id`, `pillar`, `severity`, `status`, `pii_types_detected` |
| `compliance_rules` | DPDP rule definitions | `code`, `pillar`, `severity`, `description`, `dpdp_section` |
| `purpose_declarations` | Allowed PII per purpose | `purpose_id`, `allowed_pii_types[]` |
| `retention_policies` | Data retention limits | `data_category`, `max_retention_days` |
| `incident_audit_logs` | Status change history | `incident_id`, `action`, `old_status`, `new_status` |

---

## 7. API Surface

| Method | Endpoint | Purpose |
|:---|:---|:---|
| `GET` | `/health` | Service health check |
| `POST` | `/api/v1/events/ingest` | Single event ingestion |
| `POST` | `/api/v1/events/ingest/batch` | Batch event ingestion |
| `GET` | `/api/v1/incidents` | List incidents (filtered, paginated) |
| `GET` | `/api/v1/incidents/{id}` | Incident detail |
| `PATCH` | `/api/v1/incidents/{id}` | Update incident status |
| `GET` | `/api/v1/dashboard/stats` | Dashboard aggregates |
| `GET` | `/api/v1/rules` | List compliance rules |
| `POST` | `/api/v1/rules` | Create new rule |
| `GET` | `/api/v1/remediation/{type}` | Get remediation guidance |
| `WS` | `/ws/live` | Live violation stream |

---

## 8. Design Principles

1. **Deterministic compliance engine is source of truth** — LLM/RAG never overrides
2. **Edge privacy** — PII is minimized before leaving the environment
3. **At-least-once processing** — Redis Streams with consumer group ACK
4. **Idempotent consumers** — duplicate events should not create duplicate incidents
5. **Graceful degradation** — each component can fail without crashing the system
6. **Data minimization** — the privacy system itself must minimize PII storage

---

*This document reflects the implemented architecture. Planned features (RAG, Compliance Drift, Time Machine) are not included until implemented.*
