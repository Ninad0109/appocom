"""
PII Detection Speed Benchmark for DPDP Privacy Sentinel.

Measures the latency, throughput, and percentile distribution (mean, median, p95, p99)
of Microsoft Presidio analyzer with custom Indian PII recognizers across varying workloads
(10, 100, 1000 events).

Usage:
    Direct execution:
        python tests/performance/benchmark_detection.py
    Pytest:
        pytest -m benchmark tests/performance/benchmark_detection.py -s
"""

import time
import statistics
from typing import Any, Dict, List
import pytest

from app.core.pii_detector import create_pii_analyzer, detect_pii

# Diverse synthetic test templates spanning all supported Indian & global PII categories
SYNTHETIC_TEMPLATES = [
    # Aadhaar + Email
    "Customer verification request for user test_{idx}@example-fintech.in with UIDAI Aadhaar 2345 6789 0123 submitted.",
    # PAN + Phone
    "Account update: Customer PAN ABCPE{idx:04d}K linked with mobile +91-98765{idx:05d} for transactional alerts.",
    # Bank Account + IFSC
    "Disbursement order to bank account {idx:012d} with IFSC code HDFC0001234 branch Mumbai Central.",
    # Passport
    "International travel validation completed for passport number Z{idx:07d} expiry checked.",
    # Multi-PII complex payload
    "KYC Dossier: FullName Synthetic User {idx}, Email syn.user{idx}@secure-bank.org, Phone 98234{idx:05d}, PAN ABCPB{idx:04d}R, IFSC SBIN0004567, Aadhaar 3456 7890 1234.",
    # Clean log / non-PII
    "System log [{idx}]: GET /api/v1/health status=200 duration_ms=4.2 trace_id=8f2e{idx:04x}-a10b-4c5d.",
    # Error log with embedded PAN
    "Database error in service checkout-worker: Failed query on table users where pan='XYZPK{idx:04d}M' timeout after 30s.",
    # Transaction memo with bank account & phone
    "IMPS Transaction Ref #TXN-{idx:08d} credited to a/c 5010045{idx:05d} contact phone 919876543210.",
    # OTP delivery log with phone & email
    "Notification sent: OTP delivered to user.name.{idx}@sample-mail.co.in and SMS to +91 87654{idx:05d}.",
    # Aadhaar without spaces + passport
    "Identity record: Aadhaar 456789012345, Secondary ID Passport A{idx:07d} validated against national database."
]


def generate_synthetic_events(count: int) -> List[str]:
    """Generate a reproducible list of synthetic events containing various PII types."""
    events = []
    template_count = len(SYNTHETIC_TEMPLATES)
    for i in range(count):
        template = SYNTHETIC_TEMPLATES[i % template_count]
        events.append(template.format(idx=i + 1))
    return events


def calculate_percentile(data: List[float], p: float) -> float:
    """
    Calculate the p-th percentile of a list of floats (p in 0..100)
    using linear interpolation.
    """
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


def run_benchmark_for_size(
    analyzer: Any,
    event_count: int,
    warmup_count: int = 5,
) -> Dict[str, Any]:
    """
    Execute PII detection benchmark for a given batch size.

    Measures:
        - Total wall-clock time (seconds)
        - Individual event latencies (milliseconds)
        - Mean / Per-event time (ms)
        - Median latency (ms)
        - P95 latency (ms)
        - P99 latency (ms)
        - Throughput (events/sec)
    """
    events = generate_synthetic_events(event_count)

    # Warmup to eliminate cold-start/JIT/regex compilation artifacts
    warmup_events = generate_synthetic_events(warmup_count)
    for w_text in warmup_events:
        detect_pii(analyzer, w_text)

    latencies_ms: List[float] = []

    total_start = time.perf_counter()
    for text in events:
        t0 = time.perf_counter()
        detect_pii(analyzer, text)
        t1 = time.perf_counter()
        latencies_ms.append((t1 - t0) * 1000.0)
    total_end = time.perf_counter()

    total_duration_sec = total_end - total_start
    mean_latency_ms = statistics.mean(latencies_ms)
    median_latency_ms = statistics.median(latencies_ms)
    stdev_ms = statistics.stdev(latencies_ms) if len(latencies_ms) > 1 else 0.0
    p95_latency_ms = calculate_percentile(latencies_ms, 95.0)
    p99_latency_ms = calculate_percentile(latencies_ms, 99.0)
    min_latency_ms = min(latencies_ms)
    max_latency_ms = max(latencies_ms)
    throughput_eps = event_count / total_duration_sec if total_duration_sec > 0 else 0.0

    return {
        "event_count": event_count,
        "total_time_sec": total_duration_sec,
        "throughput_eps": throughput_eps,
        "mean_latency_ms": mean_latency_ms,
        "median_latency_ms": median_latency_ms,
        "p95_latency_ms": p95_latency_ms,
        "p99_latency_ms": p99_latency_ms,
        "min_latency_ms": min_latency_ms,
        "max_latency_ms": max_latency_ms,
        "stdev_ms": stdev_ms,
        "latencies_ms": latencies_ms,
    }


def format_markdown_table(results: List[Dict[str, Any]]) -> str:
    """Format benchmark results as a clean Markdown table suitable for BENCHMARKS.md."""
    lines = [
        "### PII Detection Engine Benchmark",
        "",
        "| Batch Size (Events) | Total Time (s) | Throughput (events/s) | Mean Latency (ms) | Median Latency (ms) | P95 Latency (ms) | P99 Latency (ms) | Min (ms) | Max (ms) |",
        "|:--------------------|:---------------|:----------------------|:------------------|:--------------------|:-----------------|:-----------------|:---------|:---------|",
    ]
    for r in results:
        lines.append(
            f"| {r['event_count']:<19} "
            f"| {r['total_time_sec']:.4f} s{' '*4} "
            f"| {r['throughput_eps']:>10.2f} eps{' '*5} "
            f"| {r['mean_latency_ms']:>8.2f} ms{' '*5} "
            f"| {r['median_latency_ms']:>9.2f} ms{' '*7} "
            f"| {r['p95_latency_ms']:>8.2f} ms{' '*5} "
            f"| {r['p99_latency_ms']:>8.2f} ms{' '*5} "
            f"| {r['min_latency_ms']:>4.2f} ms "
            f"| {r['max_latency_ms']:>4.2f} ms |"
        )
    return "\n".join(lines)


def run_all_detection_benchmarks(sizes: List[int] = None) -> List[Dict[str, Any]]:
    """Run full benchmark suite across requested batch sizes (default: 10, 100, 1000)."""
    if sizes is None:
        sizes = [10, 100, 1000]

    print("=" * 80)
    print("DPDP PRIVACY SENTINEL - PII DETECTION BENCHMARK SUITE")
    print("=" * 80)
    print("Initializing Presidio Analyzer with Indian PII custom recognizers...")
    init_start = time.perf_counter()
    analyzer = create_pii_analyzer()
    init_time = (time.perf_counter() - init_start) * 1000.0
    print(f"Analyzer initialized in {init_time:.2f} ms\n")

    results = []
    for count in sizes:
        print(f"Running detection benchmark for {count} events...")
        res = run_benchmark_for_size(analyzer, count)
        results.append(res)
        print(
            f"  -> Total: {res['total_time_sec']:.4f}s | "
            f"Throughput: {res['throughput_eps']:.2f} ev/s | "
            f"Mean: {res['mean_latency_ms']:.2f}ms | "
            f"Median: {res['median_latency_ms']:.2f}ms | "
            f"P95: {res['p95_latency_ms']:.2f}ms | "
            f"P99: {res['p99_latency_ms']:.2f}ms"
        )

    print("\n" + "=" * 80)
    print("STRUCTURED RESULTS (FOR BENCHMARKS.md):")
    print("=" * 80)
    print(format_markdown_table(results))
    print("=" * 80)

    return results


# ============================================================================
# Pytest Integration
# ============================================================================

@pytest.fixture(scope="module")
def shared_analyzer():
    """Create analyzer once for benchmark test module."""
    return create_pii_analyzer()


@pytest.mark.benchmark
class TestPIIDetectionBenchmark:
    """Pytest suite for PII Detection performance benchmarks."""

    @pytest.mark.parametrize("event_count", [10, 100, 1000])
    def test_pii_detection_latency(self, shared_analyzer, event_count):
        """Measure PII detection latency and verify performance thresholds."""
        res = run_benchmark_for_size(shared_analyzer, event_count, warmup_count=3)

        print(
            f"\n[Size {event_count}] Total: {res['total_time_sec']:.4f}s, "
            f"Throughput: {res['throughput_eps']:.2f} eps, "
            f"Median: {res['median_latency_ms']:.2f}ms, "
            f"P95: {res['p95_latency_ms']:.2f}ms, "
            f"P99: {res['p99_latency_ms']:.2f}ms"
        )

        # Performance sanity assertions
        assert res["total_time_sec"] > 0, "Benchmark duration must be positive"
        assert res["median_latency_ms"] < 250.0, "Median latency exceeds acceptable SLA threshold"
        assert res["throughput_eps"] > 5.0, "Throughput below minimum threshold"
        assert len(res["latencies_ms"]) == event_count


if __name__ == "__main__":
    run_all_detection_benchmarks([10, 100, 1000])
