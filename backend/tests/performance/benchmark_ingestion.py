"""
FastAPI Ingestion Endpoint Throughput Benchmark for DPDP Privacy Sentinel.

Benchmarks the throughput and latency of the /api/v1/events/ingest endpoint
using httpx.AsyncClient with ASGITransport(app=app) and an in-memory mock Redis.
Tests sequential and concurrent ingestion across workloads of 10, 100, and 1000 events.

Usage:
    Direct execution:
        python tests/performance/benchmark_ingestion.py
    Pytest:
        pytest -m benchmark tests/performance/benchmark_ingestion.py -s
"""

import asyncio
import statistics
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock

import httpx
from httpx import ASGITransport
import pytest

from app.main import app
from app.config import settings


# Synthetic ingestion event generators
SOURCES = ["payment-service", "user-profile-svc", "auth-gateway", "checkout-worker", "support-ticketing"]
PURPOSES = ["PURPOSE_PAYMENT_PROCESSING", "PURPOSE_USER_AUTHENTICATION", "PURPOSE_CUSTOMER_SUPPORT", "PURPOSE_ANALYTICS"]
EVENT_TYPES = ["api_call", "error_log", "db_query"]


def generate_synthetic_ingestion_payloads(count: int) -> List[Dict[str, Any]]:
    """Generate realistic synthetic ingestion event payloads."""
    payloads = []
    for i in range(count):
        idx = i + 1
        event = {
            "event_id": str(uuid.uuid4()),
            "source_id": SOURCES[i % len(SOURCES)],
            "event_type": EVENT_TYPES[i % len(EVENT_TYPES)],
            "purpose_id": PURPOSES[i % len(PURPOSES)],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": {
                "user_id": f"usr_test_{idx:06d}",
                "email": f"customer.test_{idx}@example-synthetic.org",
                "phone": f"+91-98765{idx % 100000:05d}",
                "pan": f"ABCDE{idx % 10000:04d}K",
                "transaction_amount": 100.0 + (i * 5.5),
                "currency": "INR",
                "session_id": f"sess_{uuid.uuid4().hex[:12]}",
                "status": "PROCESSED",
                "ip_address": f"192.168.1.{(idx % 250) + 1}",
            },
        }
        payloads.append(event)
    return payloads


def create_mock_redis():
    """Create high-performance AsyncMock Redis for testing ASGI pipeline overhead."""
    mock_redis = AsyncMock()
    mock_redis.xadd = AsyncMock(return_value="1700000000000-0")
    
    mock_pipe = AsyncMock()
    mock_pipe.xadd = MagicMock()
    mock_pipe.execute = AsyncMock(return_value=["1700000000000-0"])
    
    mock_redis.pipeline = MagicMock(return_value=mock_pipe)
    return mock_redis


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


async def benchmark_sequential_ingestion(
    client: httpx.AsyncClient,
    count: int,
    endpoint: str = f"{settings.API_PREFIX}/events/ingest",
) -> Dict[str, Any]:
    """Benchmark sequential ingestion requests."""
    events = generate_synthetic_ingestion_payloads(count)
    latencies_ms: List[float] = []

    # Warmup
    warmup_events = generate_synthetic_ingestion_payloads(5)
    for w in warmup_events:
        await client.post(endpoint, json=w)

    total_start = time.perf_counter()
    for ev in events:
        t0 = time.perf_counter()
        resp = await client.post(endpoint, json=ev)
        t1 = time.perf_counter()
        assert resp.status_code == 202, f"Expected 202, got {resp.status_code}"
        latencies_ms.append((t1 - t0) * 1000.0)
    total_end = time.perf_counter()

    total_duration_sec = total_end - total_start
    throughput_rps = count / total_duration_sec if total_duration_sec > 0 else 0.0

    return {
        "mode": "Sequential Single Ingestion",
        "event_count": count,
        "total_time_sec": total_duration_sec,
        "throughput_rps": throughput_rps,
        "mean_latency_ms": statistics.mean(latencies_ms),
        "median_latency_ms": statistics.median(latencies_ms),
        "p95_latency_ms": calculate_percentile(latencies_ms, 95.0),
        "p99_latency_ms": calculate_percentile(latencies_ms, 99.0),
        "min_latency_ms": min(latencies_ms),
        "max_latency_ms": max(latencies_ms),
        "latencies_ms": latencies_ms,
    }


async def benchmark_concurrent_ingestion(
    client: httpx.AsyncClient,
    count: int,
    concurrency: int = 20,
    endpoint: str = f"{settings.API_PREFIX}/events/ingest",
) -> Dict[str, Any]:
    """Benchmark concurrent ingestion requests using an async worker pool."""
    events = generate_synthetic_ingestion_payloads(count)
    latencies_ms: List[float] = []
    sem = asyncio.Semaphore(concurrency)

    async def send_single(ev: Dict[str, Any]):
        async with sem:
            t0 = time.perf_counter()
            resp = await client.post(endpoint, json=ev)
            t1 = time.perf_counter()
            assert resp.status_code == 202
            latencies_ms.append((t1 - t0) * 1000.0)

    total_start = time.perf_counter()
    await asyncio.gather(*(send_single(ev) for ev in events))
    total_end = time.perf_counter()

    total_duration_sec = total_end - total_start
    throughput_rps = count / total_duration_sec if total_duration_sec > 0 else 0.0

    return {
        "mode": f"Concurrent Ingestion (workers={concurrency})",
        "event_count": count,
        "total_time_sec": total_duration_sec,
        "throughput_rps": throughput_rps,
        "mean_latency_ms": statistics.mean(latencies_ms),
        "median_latency_ms": statistics.median(latencies_ms),
        "p95_latency_ms": calculate_percentile(latencies_ms, 95.0),
        "p99_latency_ms": calculate_percentile(latencies_ms, 99.0),
        "min_latency_ms": min(latencies_ms),
        "max_latency_ms": max(latencies_ms),
        "latencies_ms": latencies_ms,
    }


async def benchmark_batch_ingestion(
    client: httpx.AsyncClient,
    batch_size: int,
    endpoint: str = f"{settings.API_PREFIX}/events/ingest/batch",
) -> Dict[str, Any]:
    """Benchmark the dedicated /api/v1/events/ingest/batch endpoint."""
    events = generate_synthetic_ingestion_payloads(batch_size)

    total_start = time.perf_counter()
    resp = await client.post(endpoint, json=events)
    total_end = time.perf_counter()

    assert resp.status_code == 202
    total_duration_sec = total_end - total_start
    batch_latency_ms = total_duration_sec * 1000.0
    effective_eps = batch_size / total_duration_sec if total_duration_sec > 0 else 0.0

    return {
        "mode": "Batch Endpoint Ingestion",
        "event_count": batch_size,
        "total_time_sec": total_duration_sec,
        "batch_latency_ms": batch_latency_ms,
        "effective_throughput_eps": effective_eps,
        "per_item_latency_ms": batch_latency_ms / batch_size if batch_size > 0 else 0.0,
    }


def format_ingestion_markdown_table(results: List[Dict[str, Any]]) -> str:
    """Format ingestion benchmark results as Markdown table."""
    lines = [
        "### FastAPI Ingestion Endpoint Throughput Benchmark",
        "",
        "| Ingestion Mode | Batch Size | Total Time (s) | Throughput (req/s) | Mean Latency (ms) | Median Latency (ms) | P95 Latency (ms) | P99 Latency (ms) |",
        "|:---------------|:-----------|:---------------|:-------------------|:------------------|:--------------------|:-----------------|:-----------------|",
    ]
    for r in results:
        lines.append(
            f"| {r['mode']:<28} "
            f"| {r['event_count']:<10} "
            f"| {r['total_time_sec']:.4f} s{' '*3} "
            f"| {r['throughput_rps']:>11.2f} req/s{' '*2} "
            f"| {r['mean_latency_ms']:>8.2f} ms{' '*5} "
            f"| {r['median_latency_ms']:>9.2f} ms{' '*6} "
            f"| {r['p95_latency_ms']:>8.2f} ms{' '*5} "
            f"| {r['p99_latency_ms']:>8.2f} ms |"
        )
    return "\n".join(lines)


async def run_all_ingestion_benchmarks(sizes: List[int] = None) -> List[Dict[str, Any]]:
    """Run full ingestion benchmark suite across batch sizes (default: 10, 100, 1000)."""
    if sizes is None:
        sizes = [10, 100, 1000]

    # Inject mock Redis into app.state
    mock_redis = create_mock_redis()
    app.state.redis = mock_redis

    transport = ASGITransport(app=app)
    results = []

    print("=" * 80)
    print("DPDP PRIVACY SENTINEL - FASTAPI INGESTION BENCHMARK SUITE")
    print("=" * 80)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Sequential Benchmark
        print("\n--- Sequential Ingestion Benchmark ---")
        for count in sizes:
            print(f"Running sequential ingestion for {count} events...")
            res = await benchmark_sequential_ingestion(client, count)
            results.append(res)
            print(
                f"  -> Total: {res['total_time_sec']:.4f}s | "
                f"Throughput: {res['throughput_rps']:.2f} req/s | "
                f"Median: {res['median_latency_ms']:.2f}ms | "
                f"P95: {res['p95_latency_ms']:.2f}ms | "
                f"P99: {res['p99_latency_ms']:.2f}ms"
            )

        # Concurrent Benchmark
        print("\n--- Concurrent Ingestion Benchmark (Concurrency=25) ---")
        for count in sizes:
            print(f"Running concurrent ingestion for {count} events...")
            res_conc = await benchmark_concurrent_ingestion(client, count, concurrency=25)
            results.append(res_conc)
            print(
                f"  -> Total: {res_conc['total_time_sec']:.4f}s | "
                f"Throughput: {res_conc['throughput_rps']:.2f} req/s | "
                f"Median: {res_conc['median_latency_ms']:.2f}ms | "
                f"P95: {res_conc['p95_latency_ms']:.2f}ms | "
                f"P99: {res_conc['p99_latency_ms']:.2f}ms"
            )

        # Batch API Endpoint Benchmark
        print("\n--- Batch Ingestion Endpoint (/api/v1/events/ingest/batch) ---")
        for count in sizes:
            res_batch = await benchmark_batch_ingestion(client, count)
            print(
                f"  -> Batch size {count}: Total time = {res_batch['batch_latency_ms']:.2f}ms | "
                f"Effective throughput = {res_batch['effective_throughput_eps']:.2f} events/s | "
                f"Per-item = {res_batch['per_item_latency_ms']:.4f}ms"
            )

    print("\n" + "=" * 80)
    print("STRUCTURED RESULTS (FOR BENCHMARKS.md):")
    print("=" * 80)
    print(format_ingestion_markdown_table(results))
    print("=" * 80)

    return results


# ============================================================================
# Pytest Integration
# ============================================================================

@pytest.mark.benchmark
@pytest.mark.asyncio
class TestIngestionBenchmark:
    """Pytest suite for Ingestion Endpoint performance benchmarks."""

    @pytest.fixture(autouse=True)
    def setup_app_state(self):
        """Configure mock Redis in app state."""
        app.state.redis = create_mock_redis()

    @pytest.mark.parametrize("event_count", [10, 100, 1000])
    async def test_sequential_ingestion_benchmark(self, event_count):
        """Measure sequential ingestion endpoint throughput and latency."""
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res = await benchmark_sequential_ingestion(client, event_count)

            print(
                f"\n[Sequential {event_count}] Duration: {res['total_time_sec']:.4f}s, "
                f"RPS: {res['throughput_rps']:.2f}, "
                f"Median: {res['median_latency_ms']:.2f}ms, "
                f"P95: {res['p95_latency_ms']:.2f}ms, "
                f"P99: {res['p99_latency_ms']:.2f}ms"
            )

            assert res["total_time_sec"] > 0
            assert res["throughput_rps"] > 50.0, "Throughput below minimum expectation"
            assert res["median_latency_ms"] < 100.0, "Median latency exceeds acceptable SLA"
            assert len(res["latencies_ms"]) == event_count

    @pytest.mark.parametrize("event_count", [10, 100, 1000])
    async def test_concurrent_ingestion_benchmark(self, event_count):
        """Measure concurrent ingestion endpoint throughput."""
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res = await benchmark_concurrent_ingestion(client, event_count, concurrency=20)

            print(
                f"\n[Concurrent {event_count}] Duration: {res['total_time_sec']:.4f}s, "
                f"RPS: {res['throughput_rps']:.2f}, "
                f"Median: {res['median_latency_ms']:.2f}ms"
            )

            assert res["total_time_sec"] > 0
            assert res["throughput_rps"] > 100.0
            assert len(res["latencies_ms"]) == event_count


if __name__ == "__main__":
    asyncio.run(run_all_ingestion_benchmarks([10, 100, 1000]))
