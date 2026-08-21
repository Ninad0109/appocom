# DPDP Privacy Sentinel — Failure Mode Documentation

> **Last Updated:** 2026-08-21

---

## 1. Redis Unavailable

| Aspect | Detail |
|:---|:---|
| **Detection** | `ConnectionError` / `ConnectionRefusedError` from `redis.asyncio` client |
| **Impact** | Events cannot be queued. `/events/ingest` returns 500 (currently unhandled). WebSocket broadcasts stop. |
| **Current Behavior** | FastAPI catches exception as unhandled → 500 Internal Server Error. No retry logic. |
| **Recovery** | Restart Redis → events resume. No automatic reconnection in event routes. Worker consumer has 2s backoff loop. |
| **User-Visible** | Ingestion fails silently. Dashboard stops updating. Live feed shows "Offline". |
| **Known Limitation** | Events submitted during Redis downtime are **lost** — no local buffer exists in the backend. |
| **Mitigation** | Add try/except in event routes → return 503 Service Unavailable. Add health check for Redis. |

---

## 2. PostgreSQL Unavailable

| Aspect | Detail |
|:---|:---|
| **Detection** | `OperationalError` / `InterfaceError` from SQLAlchemy async session |
| **Impact** | Incidents cannot be persisted. Dashboard stats queries fail. Incident API returns 500. |
| **Current Behavior** | Worker catches DB errors in `_save_event` and `_save_incident` with `logger.error` — event is XACK'd but incident may be lost. |
| **Recovery** | Restart PostgreSQL → new sessions auto-reconnect via SQLAlchemy pool. |
| **User-Visible** | Dashboard returns 500. Incidents page fails. |
| **Known Limitation** | If an event is processed and XACK'd but DB save fails, the compliance finding is **lost** — it will not be retried. |
| **Mitigation** | Move XACK to after successful DB persist. Add transaction retry logic. |

---

## 3. Backend Unavailable

| Aspect | Detail |
|:---|:---|
| **Detection** | Connection refused on port 8000 |
| **Impact** | All API calls fail. Dashboard cannot load. Simulator events fail to submit. |
| **Current Behavior** | Frontend shows empty state / loading spinner. WebSocket shows "Offline" pill. |
| **Recovery** | Restart backend. FastAPI lifespan re-initializes Redis, DB pool, consumer task. |
| **User-Visible** | Entire application is unavailable. |
| **Known Limitation** | No health check automation. No process supervisor in dev mode. |

---

## 4. Raspberry Pi Disconnected

| Aspect | Detail |
|:---|:---|
| **Detection** | HTTPS connection timeout / refused from Pi to backend |
| **Impact** | Events buffered locally on Pi in SQLite queue |
| **Current Behavior** | (Not yet implemented — Phase D) |
| **Expected Behavior** | Pi buffers events with bounded queue, retries with exponential backoff |
| **Recovery** | Reconnect network → Pi drains buffer → backend processes events |
| **User-Visible** | No new events from Pi until reconnection. Backend otherwise healthy. |
| **Known Limitation** | Bounded queue may drop oldest events if buffer fills during extended outage. |

---

## 5. Network Failure (Edge ↔ Cloud)

| Aspect | Detail |
|:---|:---|
| **Detection** | DNS resolution failure, TCP timeout, TLS handshake failure |
| **Impact** | Same as Pi Disconnected — events cannot reach backend |
| **Recovery** | Network restoration → Pi retry mechanism drains buffer |
| **User-Visible** | Events arrive delayed. Dashboard shows gap in timeline, then catches up. |
| **Known Limitation** | Event ordering may not be preserved after recovery if multiple events buffer. |

---

## 6. Malformed Event

| Aspect | Detail |
|:---|:---|
| **Detection** | Pydantic validation failure on `IngestionEvent` model |
| **Impact** | Event rejected at API layer |
| **Current Behavior** | FastAPI returns 422 Unprocessable Entity with validation details |
| **Recovery** | Fix client payload and resubmit |
| **User-Visible** | 422 response with field-level error messages |
| **Known Limitation** | Validation error details may expose internal schema structure |

---

## 7. Duplicate Event

| Aspect | Detail |
|:---|:---|
| **Detection** | Same `event_id` submitted multiple times |
| **Impact** | Multiple compliance checks → potentially duplicate incidents |
| **Current Behavior** | No deduplication — each submission creates a new DB record and may trigger a new incident |
| **Recovery** | Manual incident deduplication |
| **User-Visible** | Duplicate incidents in dashboard |
| **Known Limitation** | **Critical gap** — no `event_id` uniqueness constraint or check exists |
| **Mitigation** | Add `event_id` uniqueness check in event route or worker. Add DB unique constraint. |

---

## 8. PII Detector Uncertainty

| Aspect | Detail |
|:---|:---|
| **Detection** | Low confidence scores from Presidio (below threshold) |
| **Impact** | PII may go undetected (false negative) or non-PII flagged (false positive) |
| **Current Behavior** | Threshold at 0.50 filters low-confidence matches. `IN_BANK_ACCOUNT` base score 0.40 means bank accounts without context words are missed. |
| **Recovery** | N/A — inherent to pattern-based detection |
| **User-Visible** | Missed PII = no incident created. False positive = spurious incident. |
| **Known Limitation** | Regex-based PII detection has inherent precision/recall tradeoffs. Bank account detection is weak without context. |

---

## 9. Missing Purpose Policy

| Aspect | Detail |
|:---|:---|
| **Detection** | `purpose_id` not found in `PURPOSE_POLICIES` dictionary |
| **Impact** | Purpose check skipped — no violation even if data misuse occurs |
| **Current Behavior** | `PurposeEngine.evaluate()` returns `None` for unknown purposes |
| **Recovery** | Add the purpose to `PURPOSE_POLICIES` or `purpose_declarations` table |
| **User-Visible** | No purpose violation generated for events with unknown purposes |
| **Known Limitation** | Fail-open by design — unknown purpose = no violation. Should arguably be fail-closed. |

---

## 10. Missing Retention Configuration

| Aspect | Detail |
|:---|:---|
| **Detection** | Event has no `retention_policy_days` field |
| **Impact** | Retention audit skipped for the event |
| **Current Behavior** | Worker checks `if event_data.get("retention_policy_days")` — skips if missing |
| **Recovery** | Ensure events include `retention_policy_days` or look up from `retention_policies` table |
| **User-Visible** | No retention violation detected even if data is over-retained |
| **Known Limitation** | Retention policies are event-provided, not organization-enforced |

---

## 11. RAG / LLM Unavailable

| Aspect | Detail |
|:---|:---|
| **Detection** | API timeout or error from LLM provider |
| **Impact** | Grounded explanations unavailable — deterministic compliance engine unaffected |
| **Current Behavior** | Not yet implemented |
| **Expected Behavior** | Graceful degradation — compliance findings shown without AI explanation |
| **Recovery** | LLM service restoration → explanations resume |
| **User-Visible** | "AI explanation unavailable" placeholder |
| **Known Limitation** | RAG is supplementary — must never block core compliance detection |

---

## 12. Worker Crash

| Aspect | Detail |
|:---|:---|
| **Detection** | `asyncio.Task` exception in consumer loop |
| **Impact** | Stream processing stops — events accumulate in Redis Stream |
| **Current Behavior** | Worker has try/except with 2s backoff in main loop, but if the task itself crashes, `main.py` lifespan does **not** restart it |
| **Recovery** | Restart backend process |
| **User-Visible** | Events ingested (202) but never processed. Dashboard stale. |
| **Known Limitation** | No automatic task restart. No health check for worker liveness. |
| **Mitigation** | Add task restart logic in lifespan. Add worker health metric. |

---

## Summary Matrix

| Failure | Detected? | Auto-Recovery? | Data Loss Risk? | Documented? |
|:---|:---|:---|:---|:---|
| Redis down | Partial | No | **Yes** (events lost) | ✅ |
| PostgreSQL down | Partial | Partial (pool reconnect) | **Yes** (incidents lost if XACK'd first) | ✅ |
| Backend down | Yes (conn refused) | No | No (events not accepted) | ✅ |
| Pi disconnected | Yes (timeout) | Yes (buffer+retry) | Bounded (queue limit) | ✅ |
| Malformed event | Yes (422) | N/A | No | ✅ |
| Duplicate event | **No** | **No** | No (data quality issue) | ✅ |
| PII uncertainty | Partial (threshold) | N/A | N/A | ✅ |
| Missing policy | **No** (fail-open) | N/A | N/A | ✅ |
| Worker crash | **No** | **No** | **Yes** | ✅ |

*This document reflects the current implementation state. Items marked as "Not yet implemented" refer to planned Phase D/E features.*
