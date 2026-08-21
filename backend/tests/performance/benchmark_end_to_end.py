"""
Full End-to-End Pipeline Performance Benchmark for DPDP Privacy Sentinel.

===============================================================================
END-TO-END BENCHMARK METHODOLOGY & ARCHITECTURE SPECIFICATION
===============================================================================

1. Architecture Overview:
   ----------------------
   The DPDP Privacy Sentinel is an asynchronous compliance monitoring pipeline:
   
     [ Client / Agent ]
             |
             v  (HTTP POST /api/v1/events/ingest)
     [ FastAPI Ingestion API ]
             |
             v  (XADD to Redis Stream: 'privacy-events-stream')
     [ Redis Streams Queue ]
             |
             v  (XREADGROUP consumer: 'worker-*')
     [ Stream Consumer Worker (stream_consumer.py) ]
             |
             +---> [ ComplianceEngine ]
             |          |-- Presidio PII Analyzer (Indian + Global Recognizers)
             |          |-- PurposeEngine (Purpose compatibility matrix)
             |          `-- RetentionAuditor (Retention limits & Erasure rules)
             |
             v
     [ Database & PubSub Persistence ]
          |-- PostgreSQL: `privacy_events` & `compliance_incidents` tables
          `-- Redis PubSub: Broadcasts incident alert to WebSocket clients
             |
             v  (HTTP GET /api/v1/incidents?source_id=...)
     [ Incident Query / Polling API ]

2. Measurement Methodology:
   -------------------------
   - Step 1 (Generation): Generate synthetic privacy violation events (e.g., error log
     leaking PAN/Aadhaar/Email with unauthorized purpose) with unique correlation IDs.
   - Step 2 (Submission): POST event to `http://localhost:8000/api/v1/events/ingest`.
     Record precise timestamp T_submit = time.perf_counter().
   - Step 3 (Asynchronous Processing): The event is queued in Redis, consumed by the
     stream worker, evaluated by the ComplianceEngine, and stored in PostgreSQL.
   - Step 4 (Polling & Verification): Poll `http://localhost:8000/api/v1/incidents`
     filtering by the specific source_id/event_id at short intervals (e.g. 20ms) until
     the incident record appears in the database.
     Record precise timestamp T_detected = time.perf_counter().
   - Step 5 (Latency Calculation):
     End-to-End Latency per event = (T_detected - T_submit) * 1000.0 ms.
   - Step 6 (Statistical Aggregation):
     Using `statistics` module, compute Mean, Median (P50), P95, P99, Min, Max,
     and overall pipeline throughput (events processed per second).

3. Prerequisites:
   ---------------
   This benchmark tests the entire distributed system. Live backend services must be
   running:
       docker compose up -d postgres redis
       uvicorn app.main:app --host 0.0.0.0 --port 8000

Usage:
    Direct execution:
        python tests/performance/benchmark_end_to_end.py
    Pytest:
        pytest -m e2e tests/performance/benchmark_end_to_end.py -s
"""

import asyncio
import statistics
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx
import pytest


# Synthetic violation payload templates designed to trigger ComplianceIncidents
VIOLATION_PAYLOAD_TEMPLATES = [
    {
        "source_id_prefix": "e2e-payment-svc",
        "event_type": "error_log",
        "purpose_id": "PURPOSE_SYSTEM_LOGGING",
        "payload": {
            "error_msg": "Payment failure for account {account_id}",
            "customer_email": "e2e.user.{idx}@example-synthetic.org",
            "customer_pan": "ABCDE{idx:04d}K",
            "phone": "+91-98765{idx:05d}",
            "aadhaar": "2345 6789 {idx:04d}",
            "raw_stacktrace": "NullPointerException at PaymentProcessor.java:142 for PAN ABCDE{idx:04d}K"
        }
    },
    {
        "source_id_prefix": "e2e-auth-svc",
        "event_type": "api_call",
        "purpose_id": "PURPOSE_MARKETING",  # Incompatible purpose with KYC PII
        "payload": {
            "user_id": "usr_e2e_{idx:05d}",
            "passport_number": "Z{idx:07d}",
            "bank_account": "5010045{idx:05d}",
            "ifsc": "HDFC0001234",
            "contact_email": "kyc.test.{idx}@bank-synthetic.in"
        }
    },
    {
        "source_id_prefix": "e2e-analytics-svc",
        "event_type": "db_query",
        "purpose_id": "PURPOSE_ANALYTICS",
        "payload": {
            "query": "SELECT * FROM users WHERE aadhaar='3456 7890 {idx:04d}' AND email='analyst.{idx}@domain.com'",
            "rows_returned": 1
        }
    }
]


def generate_synthetic_violation_event(
    index: int,
    run_id: str,
) -> Dict[str, Any]:
    """Generate a synthetic privacy event guaranteed to trigger compliance incident."""
    tmpl = VIOLATION_PAYLOAD_TEMPLATES[index % len(VIOLATION_PAYLOAD_TEMPLATES)]
    source_id = f"{tmpl['source_id_prefix']}-{run_id}"
    event_id = str(uuid.uuid4())
    
    idx_mod = (index + 1) % 9000 + 1000
    account_id = f"ACC{idx_mod:08d}"

    payload = {}
    for k, v in tmpl["payload"].items():
        if isinstance(v, str):
            payload[k] = v.format(idx=idx_mod, account_id=account_id)
        else:
            payload[k] = v

    return {
        "event_id": event_id,
        "source_id": source_id,
        "event_type": tmpl["event_type"],
        "purpose_id": tmpl["purpose_id"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
    }


def calculate_percentile(data: List[float], p: float) -> float:
    """Calculate the p-th percentile of a list of floats (p in 0..100)."""
    if not data:
        return 0.0
    if len(data) == 1:
        return data[0]
    sorted_data = sorted(data)
    k = (len(sorted_data) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_data) - 1)
    weight = k - f
    return sorted_data[f] * (1.0 - weight) + sorted_data[c] * weight


async def check_service_health(base_url: str = "http://localhost:8000") -> bool:
    """Check if the DPDP Sentinel backend is running and healthy."""
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{base_url}/health")
            return resp.status_code == 200
    except (httpx.ConnectError, httpx.TimeoutException, Exception):
        return False


async def poll_for_incident(
    client: httpx.AsyncClient,
    base_url: str,
    source_id: str,
    event_id: str,
    timeout_sec: float = 15.0,
    poll_interval_sec: float = 0.05,
) -> Optional[Dict[str, Any]]:
    """Poll the incidents API until the incident for the given event is indexed."""
    url = f"{base_url}/api/v1/incidents"
    start_poll = time.perf_counter()

    while (time.perf_counter() - start_poll) < timeout_sec:
        try:
            resp = await client.get(url, params={"source_id": source_id, "per_page": 50})
            if resp.status_code == 200:
                data = resp.json()
                incidents = data.get("incidents", [])
                for inc in incidents:
                    if inc.get("event_id") == event_id or inc.get("source_id") == source_id:
                        return inc
        except Exception:
            pass
        await asyncio.sleep(poll_interval_sec)

    return None


async def run_e2e_benchmark_flow(
    base_url: str = "http://localhost:8000",
    event_count: int = 10,
    concurrency: int = 5,
    timeout_sec: float = 20.0,
) -> Dict[str, Any]:
    """
    Execute full end-to-end latency benchmark.
    
    Tracks:
        - Submission time (T_sub)
        - DB Incident creation time (T_det)
        - E2E Latencies for all events
        - Percentiles (Median, P95, P99)
        - Overall pipeline throughput
    """
    run_id = uuid.uuid4().hex[:8]
    events = [generate_synthetic_violation_event(i, run_id) for i in range(event_count)]

    latencies_ms: List[float] = []
    unresolved_count = 0
    sem = asyncio.Semaphore(concurrency)

    print(f"\n[E2E] Dispatching {event_count} violation events to {base_url} (run_id={run_id})...")

    async with httpx.AsyncClient(timeout=30.0) as client:
        async def process_single_event(event_dict: Dict[str, Any]):
            nonlocal unresolved_count
            event_id = event_dict["event_id"]
            source_id = event_dict["source_id"]

            async with sem:
                t_sub = time.perf_counter()
                
                # Ingest event
                ingest_resp = await client.post(
                    f"{base_url}/api/v1/events/ingest",
                    json=event_dict,
                )
                assert ingest_resp.status_code == 202, f"Ingestion failed with status {ingest_resp.status_code}"

                # Poll for incident record in PostgreSQL via Incidents API
                incident = await poll_for_incident(
                    client=client,
                    base_url=base_url,
                    source_id=source_id,
                    event_id=event_id,
                    timeout_sec=timeout_sec,
                )
                t_det = time.perf_counter()

                if incident:
                    e2e_ms = (t_det - t_sub) * 1000.0
                    latencies_ms.append(e2e_ms)
                else:
                    unresolved_count += 1

        total_wall_start = time.perf_counter()
        await asyncio.gather(*(process_single_event(ev) for ev in events))
        total_wall_end = time.perf_counter()

    total_duration_sec = total_wall_end - total_wall_start
    resolved_count = len(latencies_ms)
    throughput_eps = resolved_count / total_duration_sec if total_duration_sec > 0 else 0.0

    if not latencies_ms:
        return {
            "event_count": event_count,
            "resolved_count": 0,
            "unresolved_count": unresolved_count,
            "total_time_sec": total_duration_sec,
            "throughput_eps": 0.0,
            "mean_latency_ms": 0.0,
            "median_latency_ms": 0.0,
            "p95_latency_ms": 0.0,
            "p99_latency_ms": 0.0,
            "min_latency_ms": 0.0,
            "max_latency_ms": 0.0,
            "latencies_ms": [],
        }

    return {
        "event_count": event_count,
        "resolved_count": resolved_count,
        "unresolved_count": unresolved_count,
        "total_time_sec": total_duration_sec,
        "throughput_eps": throughput_eps,
        "mean_latency_ms": statistics.mean(latencies_ms),
        "median_latency_ms": statistics.median(latencies_ms),
        "p95_latency_ms": calculate_percentile(latencies_ms, 95.0),
        "p99_latency_ms": calculate_percentile(latencies_ms, 99.0),
        "min_latency_ms": min(latencies_ms),
        "max_latency_ms": max(latencies_ms),
        "latencies_ms": latencies_ms,
    }


def format_e2e_markdown_table(results: List[Dict[str, Any]]) -> str:
    """Format End-to-End benchmark results for BENCHMARKS.md."""
    lines = [
        "### End-to-End Pipeline Latency Benchmark (Event Submission → Incident Indexing)",
        "",
        "| Event Count | Resolved | Total Time (s) | Throughput (ev/s) | Mean Latency (ms) | Median Latency (ms) | P95 Latency (ms) | P99 Latency (ms) |",
        "|:------------|:---------|:---------------|:------------------|:------------------|:--------------------|:-----------------|:-----------------|",
    ]
    for r in results:
        lines.append(
            f"| {r['event_count']:<11} "
            f"| {r['resolved_count']}/{r['event_count']:<7} "
            f"| {r['total_time_sec']:.4f} s{' '*3} "
            f"| {r['throughput_eps']:>12.2f} ev/s{' '*2} "
            f"| {r['mean_latency_ms']:>8.2f} ms{' '*5} "
            f"| {r['median_latency_ms']:>9.2f} ms{' '*6} "
            f"| {r['p95_latency_ms']:>8.2f} ms{' '*5} "
            f"| {r['p99_latency_ms']:>8.2f} ms |"
        )
    return "\n".join(lines)


async def main():
    """Run E2E benchmark directly via CLI."""
    base_url = "http://localhost:8000"
    print("=" * 80)
    print("DPDP PRIVACY SENTINEL - END-TO-END PIPELINE BENCHMARK")
    print("=" * 80)
    print(f"Target Service URL: {base_url}")
    print("Checking backend health...")

    healthy = await check_service_health(base_url)
    if not healthy:
        print("\n[WARNING] Backend service is NOT reachable at http://localhost:8000/health.")
        print("To run the full live End-to-End benchmark:")
        print("  1. Start database & Redis: docker compose up -d postgres redis")
        print("  2. Start FastAPI application: uvicorn app.main:app --host 0.0.0.0 --port 8000")
        print("  3. Re-run this benchmark: python tests/performance/benchmark_end_to_end.py\n")
        return

    print("Backend service is healthy and ready. Running E2E benchmarks...")
    test_sizes = [10, 50, 100]
    results = []

    for size in test_sizes:
        res = await run_e2e_benchmark_flow(base_url=base_url, event_count=size, concurrency=10)
        results.append(res)
        print(
            f"  -> Count: {size} | Resolved: {res['resolved_count']}/{size} | "
            f"Total: {res['total_time_sec']:.4f}s | "
            f"Median: {res['median_latency_ms']:.2f}ms | "
            f"P95: {res['p95_latency_ms']:.2f}ms | "
            f"P99: {res['p99_latency_ms']:.2f}ms"
        )

    print("\n" + "=" * 80)
    print("STRUCTURED RESULTS (FOR BENCHMARKS.md):")
    print("=" * 80)
    print(format_e2e_markdown_table(results))
    print("=" * 80)


# ============================================================================
# Pytest Integration
# ============================================================================

@pytest.mark.e2e
@pytest.mark.asyncio
class TestEndToEndPipelineBenchmark:
    """Pytest test suite for Live End-to-End Pipeline Performance."""

    @pytest.fixture
    def verify_backend_online(self):
        """Skip test if live backend services are not running."""
        try:
            with httpx.Client(timeout=2.0) as client:
                resp = client.get("http://localhost:8000/health")
                if resp.status_code != 200:
                    pytest.skip("DPDP Sentinel backend returned non-200 on /health")
        except Exception:
            pytest.skip(
                "Live DPDP Sentinel backend is not running at http://localhost:8000. "
                "Start with `uvicorn app.main:app --port 8000` to execute live E2E benchmarks."
            )

    async def test_e2e_pipeline_latency_benchmark(self, verify_backend_online):
        """Execute end-to-end ingestion-to-incident benchmark against running services."""
        res = await run_e2e_benchmark_flow(
            base_url="http://localhost:8000",
            event_count=10,
            concurrency=5,
            timeout_sec=15.0,
        )

        assert res["resolved_count"] == res["event_count"], (
            f"Only {res['resolved_count']}/{res['event_count']} incidents resolved within timeout"
        )
        assert res["median_latency_ms"] < 2000.0, "E2E Median latency SLA breached (> 2.0s)"
        print(
            f"\n[E2E Results] Resolved: {res['resolved_count']}/{res['event_count']}, "
            f"Median: {res['median_latency_ms']:.2f}ms, "
            f"P95: {res['p95_latency_ms']:.2f}ms, "
            f"Throughput: {res['throughput_eps']:.2f} ev/s"
        )


if __name__ == "__main__":
    asyncio.run(main())
