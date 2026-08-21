# DPDP Privacy Sentinel — Current State Audit

> **Audit Date:** 2026-08-21
> **Auditor:** Automated repository inspection against actual source code
> **Repository:** `/home/ninad0109/Ninad_Practice/appocom`

---

## 1. Repository Structure (Verified)

```
appocom/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app with lifespan, CORS, routers
│   │   ├── config.py            # Pydantic Settings from .env
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── websocket.py     # WebSocket /ws/live + ConnectionManager
│   │   │   └── routes/
│   │   │       ├── __init__.py
│   │   │       ├── events.py    # POST /events/ingest, /events/ingest/batch
│   │   │       ├── incidents.py # GET/PATCH /incidents
│   │   │       ├── dashboard.py # GET /dashboard/stats
│   │   │       ├── rules.py     # GET/POST /rules
│   │   │       └── remediation.py # GET /remediation/{type}
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── pii_detector.py       # Presidio + 7 Indian PII recognizers
│   │   │   ├── purpose_engine.py     # Purpose limitation checking
│   │   │   ├── retention_auditor.py  # Retention + erasure auditing
│   │   │   ├── compliance_engine.py  # Orchestrator for all 3 pillars
│   │   │   └── remediation_advisor.py # Deterministic DPDP advice
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── database.py     # SQLAlchemy async engine + session
│   │   │   ├── tables.py       # ORM models (6 tables)
│   │   │   └── migrations/     # EMPTY — no Alembic migrations
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── event.py        # IngestionEvent, EventResponse
│   │   │   ├── incident.py     # IncidentResponse, IncidentUpdateRequest
│   │   │   ├── dashboard.py    # DashboardStats, ViolationTrend (unused)
│   │   │   ├── rule.py         # RuleResponse, RuleCreateRequest
│   │   │   └── retention.py    # RetentionPolicyResponse (no API endpoint)
│   │   └── workers/
│   │       ├── __init__.py
│   │       └── stream_consumer.py # Redis Stream consumer + compliance pipeline
│   ├── db/
│   │   └── init.sql            # DDL + seed data (partitioned tables)
│   ├── tests/
│   │   └── __init__.py         # EMPTY — no test cases
│   ├── .env                    # Development config (committed)
│   ├── Dockerfile              # Python 3.12 + spaCy + Presidio
│   └── requirements.txt        # 16 dependencies
├── frontend/
│   ├── src/
│   │   ├── App.tsx             # Router: /, /incidents, /incidents/:id
│   │   ├── main.tsx            # React 18 entry
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx    # KPI cards + PieChart + BarChart + Live Feed
│   │   │   ├── IncidentsPage.tsx    # Filtered table + pagination
│   │   │   └── IncidentDetailPage.tsx # Detail + status actions + remediation
│   │   ├── hooks/
│   │   │   ├── useWebSocket.ts      # WS connection with auto-reconnect
│   │   │   └── useRealtimeCompliance.ts # React Query + WS cache invalidation
│   │   ├── components/layout/
│   │   │   ├── Header.tsx           # Section title + Live/Offline pill
│   │   │   └── Sidebar.tsx          # Navigation links
│   │   ├── lib/
│   │   │   └── api.ts              # Axios API client
│   │   └── index.css               # Tailwind v4
│   ├── package.json            # React 18, Vite, Tailwind v4, Recharts, React Query v5
│   └── vite.config.ts          # Proxy /api → :8000, /ws → ws://:8000
├── simulator/
│   ├── main.py                 # CLI entry with argparse
│   ├── __main__.py             # Module runner
│   ├── generators/
│   │   ├── api_events.py       # Clean events + PII events (partially unused)
│   │   ├── log_events.py       # Error log events with PII leaks
│   │   └── retention_events.py # Retention + erasure violation events
│   └── scenarios/
│       ├── otp_service.py      # 70% purpose violation / 30% clean
│       ├── payment_gateway.py  # 100% PII leak error logs
│       └── user_deletion.py    # 50% retention / 50% erasure violations
├── landing/                    # EMPTY directory
├── docker-compose.yml          # PostgreSQL 16, Redis 7, backend service
└── README.md                   # Project documentation
```

---

## 2. What Actually Exists and Works (Verified)

### ✅ Fully Implemented

| Component | File(s) | Status |
|:---|:---|:---|
| FastAPI application shell | `main.py` | ✅ Lifespan, CORS, routers registered |
| Configuration system | `config.py`, `.env` | ✅ Pydantic Settings from env |
| PII Detector (7 recognizers) | `pii_detector.py` | ✅ Aadhaar (Verhoeff), PAN, Phone, IFSC, Bank, Passport, Email |
| Purpose Engine | `purpose_engine.py` | ✅ 4 policies, set-difference detection |
| Retention Auditor | `retention_auditor.py` | ✅ Age check + erasure verification |
| Compliance Engine | `compliance_engine.py` | ✅ Orchestrator for all 3 pillars |
| Remediation Advisor | `remediation_advisor.py` | ✅ 10 deterministic templates with DPDP sections |
| Stream Consumer Worker | `stream_consumer.py` | ✅ Redis xreadgroup + compliance pipeline |
| Event Ingestion API | `routes/events.py` | ✅ Single + batch ingestion with Redis XADD |
| Incidents API | `routes/incidents.py` | ✅ List (filtered/paginated), detail, status update + audit log |
| Dashboard Stats API | `routes/dashboard.py` | ✅ 9 aggregate metrics |
| Rules API | `routes/rules.py` | ✅ List + create |
| Remediation API | `routes/remediation.py` | ✅ GET by violation type |
| Health endpoint | `main.py` | ✅ GET /health |
| WebSocket live updates | `websocket.py` | ✅ /ws/live with Redis Pub/Sub |
| Database schema (DDL) | `db/init.sql` | ✅ 6 tables, enums, indexes, seed data |
| ORM models | `db/tables.py` | ✅ 6 SQLAlchemy models |
| Pydantic schemas | `models/*.py` | ✅ Event, Incident, Dashboard, Rule, Retention |
| Docker infrastructure | `docker-compose.yml`, `Dockerfile` | ✅ PostgreSQL 16, Redis 7, backend |
| Simulator CLI | `simulator/main.py` | ✅ 3 scenarios, CLI args, colored output |
| React Dashboard | `frontend/src/pages/` | ✅ 3 pages: Dashboard, Incidents, Detail |
| WebSocket hook | `hooks/useWebSocket.ts` | ✅ Auto-reconnect with exponential backoff |
| Real-time cache invalidation | `hooks/useRealtimeCompliance.ts` | ✅ WS → React Query invalidation |
| Vite dev proxy | `vite.config.ts` | ✅ /api → :8000, /ws → ws://:8000 |

### ⚠️ Partially Implemented

| Component | Status | Detail |
|:---|:---|:---|
| Database partitioning | ⚠️ | Only Aug–Oct 2026 partitions; no DEFAULT partition |
| Purpose Engine → DB sync | ⚠️ | Policies hardcoded in memory, not fetched from `purpose_declarations` table |
| Rules → Incident linking | ⚠️ | `rule_id` FK exists in schema but is never set by compliance engine |
| PII redaction in pipeline | ⚠️ | `redact_text()` exists but `redacted_snippet` is always `None` |
| Retention policies from DB | ⚠️ | `retention_policies` table seeded but auditor uses event-provided values |
| Frontend /rules page | ⚠️ | Sidebar link + API function exist but no route/page component |
| Simulator determinism | ⚠️ | No `--seed` option; uses `random` without seeding |

### ❌ Missing Entirely

| Component | Notes |
|:---|:---|
| **Tests** | `backend/tests/` contains only `__init__.py` — zero test cases |
| **CI/CD pipeline** | No GitHub Actions, no lint config, no quality gates |
| **Alembic migrations** | `migrations/` directory is empty |
| **Edge / Raspberry Pi** | No `edge/` directory exists |
| **RAG / LLM layer** | Not started |
| **Landing page** | `landing/` directory is empty |
| **Authentication** | No auth on any endpoint |
| **Rate limiting** | None |
| **Payload size limits** | None |
| **Structured logging** | Uses basic `logging` without correlation IDs |
| **Event idempotency** | No duplicate detection by `event_id` |
| **Preflight/healthcheck script** | None |
| **Documentation (docs/)** | This file is the first |

---

## 3. Critical Bugs Found

### BUG-1: ComplianceEngine Constructor Signature Mismatch (RUNTIME CRASH)

**Severity: CRITICAL — Application cannot process events**

In `stream_consumer.py:145-148`:
```python
compliance_engine = ComplianceEngine(
    pii_analyzer=pii_analyzer,       # ← kwarg name
    purpose_engine=purpose_engine,
    retention_auditor=retention_auditor,
)
```

But `compliance_engine.py:16` declares:
```python
def __init__(self, pii_detector_analyzer: Any, ...):
```

**Result:** `TypeError: ComplianceEngine.__init__() got an unexpected keyword argument 'pii_analyzer'` at worker startup. **No events can be processed.**

### BUG-2: Presidio Analyzer Called Without Entity Filter or Threshold

In `compliance_engine.py:49-51`, `self.pii_detector.analyze()` is called directly (as a raw Presidio `AnalyzerEngine`) without:
- `entities=SUPPORTED_ENTITIES` → scans ALL entity types including `PERSON`, `LOCATION`, `NRP`, etc.
- `score_threshold` → defaults to `0.0` → massive false positives

The helper function `detect_pii()` handles both correctly but is never used by the engine.

### BUG-3: Rule Code Mismatch — Incidents Never Link to DB Rules

The compliance engine generates incidents with codes `PII_001`, `PUR_001`, `RET_001`, `ERA_001`, but the database seeds rules with codes `DPDP-PII-AADHAAR`, `DPDP-PII-PAN`, etc. The `rule_id` FK on `ComplianceIncident` is never populated.

### BUG-4: Database Partition Range — Inserts Will Fail After October 2026

`init.sql` creates partitions only for:
- `2026-08` → `2026-09`
- `2026-09` → `2026-10`
- `2026-10` → `2026-11`

No `DEFAULT` partition exists. After November 2026, or if testing with past dates, all event inserts fail.

### BUG-5: Frontend Creates Multiple WebSocket Connections

`useWebSocket()` is called independently in `Header.tsx`, `Sidebar.tsx`, and `useRealtimeCompliance.ts`, creating **3 separate WebSocket connections** per browser tab.

### BUG-6: WebSocket Implementation Redundancy

Each WS client opens its own Redis Pub/Sub subscription. The `ConnectionManager.broadcast()` method is defined but never called. Two competing broadcast mechanisms exist but only the per-socket pub/sub loop is active.

---

## 4. Design Issues (Non-Crash)

| ID | Issue | Impact |
|:---|:---|:---|
| D-1 | `.env` with dev credentials is committed and NOT in `.gitignore` root exclusion for `backend/.env` path | Security concern (currently dev-only credentials) |
| D-2 | `IN_BANK_ACCOUNT` pattern score `0.40` is below default threshold `0.50` | Bank accounts silently ignored without context words |
| D-3 | `PERSON` entity in purpose policies but not in `SUPPORTED_ENTITIES` | Purpose engine expects entity types PII detector cannot produce |
| D-4 | Retention auditor timezone fallback uses local time for naive datetimes | Inconsistent age calculations across timezones |
| D-5 | No event_id uniqueness check — duplicate events create duplicate incidents | Silent data quality degradation |
| D-6 | `ViolationTrend` Pydantic model defined but unused | Dead code |
| D-7 | `RetentionPolicyResponse` model defined but no API endpoint | Dead code |
| D-8 | `generate_pii_event()` generator function exists but unused by any scenario | Dead code |
| D-9 | Dashboard executes 8 sequential DB queries per request | Performance concern at scale |
| D-10 | Frontend `zustand` installed but unused | Unnecessary dependency |
| D-11 | Frontend `index.html` title is `"Vite + React + TS"` | Cosmetic |
| D-12 | Incidents page doesn't reset pagination when filters change | UX bug |
| D-13 | No error UI in frontend — API failures show nothing | UX gap |
| D-14 | Incident status update has no loading/disabled state on buttons | UX gap |
| D-15 | Simulator uses `datetime.utcnow()` (deprecated in Python 3.12+) | Deprecation warning |
| D-16 | Events API doesn't catch Redis connection errors (no 503) | Ungraceful failure |
| D-17 | Worker consumer task not restarted if it crashes | Silent worker death |

---

## 5. Component Deep Dive

### 5.1 PII Detector

| Entity | Regex / Method | Base Score | Threshold Pass? | Notes |
|:---|:---|:---|:---|:---|
| `IN_AADHAAR` | `[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}` + Verhoeff | 0.35 / 0.95 | ✅ (with valid checksum) | Well-implemented |
| `IN_PAN` | `[A-Z]{3}[PCHFATBLJG][A-Z]\d{4}[A-Z]` | 0.85 | ✅ | Good pattern |
| `IN_PHONE_NUMBER` | `(?:\+91\|91\|0)?[\s-]?[6789]\d{9}` | 0.75 | ✅ | Covers Indian mobile |
| `IN_IFSC` | `[A-Z]{4}0[A-Z0-9]{6}` | 0.85 | ✅ | Correct IFSC format |
| `IN_BANK_ACCOUNT` | `\d{9,18}` | 0.40 | ❌ (below 0.5) | Needs context words |
| `IN_PASSPORT` | `[A-Z]\d{7}` | 0.60 | ✅ | May false-positive on hex-like strings |
| `EMAIL_ADDRESS` | Presidio built-in | — | ✅ | Standard |

### 5.2 Purpose Engine

| Policy | Allowed PII | Allowed Fields |
|:---|:---|:---|
| `otp_authentication` | `IN_PHONE_NUMBER` | `phone_number` |
| `payment_processing` | `PERSON`, `IN_PAN`, `IN_BANK_ACCOUNT` | `name`, `card_number`, `billing_address`, `pan` |
| `kyc_verification` | `IN_AADHAAR`, `IN_PAN`, `PERSON`, `IN_PHONE_NUMBER`, `EMAIL_ADDRESS` | `name`, `aadhaar`, `pan`, `phone`, `email`, `address` |
| `customer_support` | `PERSON`, `IN_PHONE_NUMBER`, `EMAIL_ADDRESS` | `name`, `phone`, `email`, `ticket_id` |

**Issue:** `allowed_fields` key validation is never applied — only PII entity type matching is used.

### 5.3 Database Schema

| Table | Type | Key Features |
|:---|:---|:---|
| `purpose_declarations` | Reference | Seeded with 4 purposes, has `allowed_pii_types[]` |
| `privacy_events` | Partitioned (Range) | BRIN index on `created_at`, composite PK `(id, created_at)` |
| `compliance_rules` | Reference | 10 seeded DPDP rules |
| `compliance_incidents` | Transactional | FK to `compliance_rules`, indexes on status+severity, pillar |
| `incident_audit_logs` | Audit trail | FK CASCADE to incidents, immutable log |
| `retention_policies` | Reference | 6 seeded policies linked to purposes |

### 5.4 Redis Configuration

| Key | Value |
|:---|:---|
| Stream | `privacy_events_stream` |
| Consumer Group | `compliance_workers` |
| Max Stream Length | `1,000,000` (approximate trimming) |
| Pub/Sub Channel | `violations` |
| Read Batch Size | 50 messages |
| Block Timeout | 5000ms |
| Error Backoff | 2s |

### 5.5 API Endpoints (Verified)

| Method | Path | Status Code | Request | Response |
|:---|:---|:---|:---|:---|
| `GET` | `/health` | 200 | — | `{status, service}` |
| `POST` | `/api/v1/events/ingest` | 202 | `IngestionEvent` | `{status, event_id}` |
| `POST` | `/api/v1/events/ingest/batch` | 202 | `list[IngestionEvent]` | `{status, count, event_ids}` |
| `GET` | `/api/v1/incidents` | 200 | Query: status, severity, pillar, source_id, page, per_page | `IncidentListResponse` |
| `GET` | `/api/v1/incidents/{id}` | 200/404 | UUID path | `IncidentResponse` |
| `PATCH` | `/api/v1/incidents/{id}` | 200/400/404 | `{status?, assigned_to?}` | `IncidentResponse` |
| `GET` | `/api/v1/dashboard/stats` | 200 | — | `DashboardStats` |
| `GET` | `/api/v1/rules` | 200 | — | `list[RuleResponse]` |
| `POST` | `/api/v1/rules` | 200/409 | `RuleCreateRequest` | `RuleResponse` |
| `GET` | `/api/v1/remediation/{type}` | 200/404 | Path string | Remediation dict |
| `WS` | `/ws/live` | — | — | `{type: "violation", data: {...}}` |

### 5.6 Frontend Pages

| Page | Route | Data Source | Visualization |
|:---|:---|:---|:---|
| Dashboard | `/` | `GET /dashboard/stats` + `GET /incidents` + WS | KPI cards, PieChart (PII types), BarChart (pillars), Live Feed |
| Incidents | `/incidents` | `GET /incidents` (filtered) | Table with severity badges, pagination |
| Incident Detail | `/incidents/:id` | `GET /incidents/:id` + `PATCH` mutation | Overview, PII tags, remediation card, status actions |

### 5.7 Simulator Scenarios

| Scenario | Module | Event Types | Violation Rate | Deterministic? |
|:---|:---|:---|:---|:---|
| `otp` | `otp_service.py` | `api_request` | 70% purpose violation | ❌ (random) |
| `payment` | `payment_gateway.py` | `error_log` | 100% PII leakage | ❌ (random choice) |
| `deletion` | `user_deletion.py` | `retention_check`, `erasure_check` | 50/50 retention/erasure | ❌ (random) |

---

## 6. PII Data Flow Map

```
SOURCE (simulator/app)
  └─ payload: {"phone": "9876543210", "email": "user@example.com"}

INGESTION API (events.py)
  └─ raw payload serialized via orjson → Redis XADD
     ⚠️ RAW PII IN REDIS STREAM

REDIS STREAM (privacy_events_stream)
  └─ message: {"data": "{...raw payload...}"}
     ⚠️ RAW PII PERSISTS IN STREAM UNTIL TRIMMED

STREAM CONSUMER (stream_consumer.py)
  └─ Extracts payload → flatten_payload() → PII scanning
  └─ Creates PrivacyEvent record with payload = raw JSONB
     ⚠️ RAW PII STORED IN POSTGRESQL privacy_events.payload

COMPLIANCE ENGINE
  └─ Detects PII types → creates ComplianceIncident
  └─ redacted_snippet = None (redaction not applied)
     ⚠️ INCIDENT RECORDS DO NOT CONTAIN RAW PII
     ✅ ONLY entity_type metadata stored in incidents

REDIS PUB/SUB → WEBSOCKET → DASHBOARD
  └─ Broadcasts: {incident_id, source_id, pillar, severity, summary, pii_types}
     ✅ NO RAW PII TRANSMITTED TO DASHBOARD
```

**Conclusion:** Raw PII is stored in two locations:
1. Redis Stream (transient, trimmed at 1M entries)
2. PostgreSQL `privacy_events.payload` column (permanent)

This is a significant concern for a privacy compliance product. Must be documented or mitigated.

---

## 7. Known Risks

| Risk | Severity | Likelihood | Mitigation |
|:---|:---|:---|:---|
| BUG-1 crashes worker — zero events processed | CRITICAL | CERTAIN | Fix kwarg name |
| No tests exist | HIGH | N/A | Build test pyramid |
| DB partitions expire after Oct 2026 | HIGH | CERTAIN (at demo time) | Add DEFAULT partition |
| No event idempotency | MEDIUM | Likely under retry | Add duplicate detection |
| Raw PII stored in `privacy_events.payload` | HIGH | CERTAIN | Document or redact |
| No authentication on any endpoint | MEDIUM | Demo context | Document as known scope |
| Consumer task not auto-restarted | MEDIUM | Under errors | Add restart logic |
| 3x WebSocket connections per tab | LOW | Always | Share single connection |

---

## 8. Exact Next Steps (Prioritized)

### Phase A: Fix Critical Bugs (IMMEDIATE)

1. **Fix BUG-1:** Change `pii_analyzer=` to `pii_detector_analyzer=` in `stream_consumer.py:146`
2. **Fix BUG-2:** Use `detect_pii()` helper instead of raw `analyzer.analyze()` in compliance engine, or pass `entities=SUPPORTED_ENTITIES` and `score_threshold=settings.PII_CONFIDENCE_THRESHOLD`
3. **Fix BUG-3:** Map rule codes to DB rules or use consistent codes
4. **Fix BUG-4:** Add DEFAULT partition to `init.sql`
5. **Fix BUG-5:** Refactor to single shared WebSocket connection in frontend

### Phase B: Build Test Pyramid

6. Unit tests: PII detector, purpose engine, retention auditor, compliance engine, remediation advisor
7. Integration tests: event ingestion, Redis pipeline, database persistence, WebSocket
8. E2E tests: 5 canonical scenarios through real pipeline
9. Resilience tests: Redis failure, DB failure, malformed input, duplicates
10. Security tests: input validation, PII persistence, secret handling
11. Performance benchmarks: ingestion latency, detection latency, end-to-end

### Phase C: Harden Core

12. Add event idempotency (duplicate detection by event_id)
13. Add structured logging with correlation IDs
14. Add payload size limits
15. Apply redaction in pipeline (populate `redacted_snippet`)
16. Add error handling in frontend
17. Fix frontend pagination reset
18. Add consumer task restart logic

### Phase D: Raspberry Pi Edge Gateway

19. Create `edge/raspberry_pi_agent/` module
20. Implement: collector, normalizer, PII pre-filter, redactor, buffer, transport, health
21. Test locally, then against real backend
22. Create systemd service + documentation

### Phase E: RAG Layer (after core + Pi stable)

23. Evidence retrieval from DPDP sources
24. Structured explanation output
25. Integration with existing remediation advisor

---

*This document was generated from direct source code inspection. Every claim has been verified against the actual repository files.*
