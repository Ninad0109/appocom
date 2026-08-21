"""
Resilience tests for duplicate event handling at the ingestion layer.

System Behavior & Architectural Note:
--------------------------------------
At the HTTP ingestion boundary (/api/v1/events/ingest and /api/v1/events/ingest/batch):
- The ingestion service prioritizes ultra-low latency (<5ms) and high throughput.
- Events are validated against Pydantic schemas and appended directly to Redis Streams.
- KNOWN LIMITATION / CURRENT BEHAVIOR:
  No upfront deduplication filter (e.g. Redis SETNX cache, Bloom filter) is enforced at the
  API gateway. Duplicate event_ids are queued as separate stream entries. Downstream consumers
  and database primary keys handle uniqueness or idempotent insertion.
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock
import uuid
import httpx
import orjson
import pytest

from app.main import app


@pytest.fixture
def mock_redis():
    """Mock Redis client for ingestion endpoint testing."""
    redis_mock = AsyncMock()
    redis_mock.xadd = AsyncMock(return_value="1700000000000-0")

    pipe_mock = AsyncMock()
    pipe_mock.xadd = MagicMock()
    pipe_mock.execute = AsyncMock(return_value=["1700000000000-0", "1700000000001-0"])
    redis_mock.pipeline = MagicMock(return_value=pipe_mock)

    return redis_mock


@pytest.fixture
def client(mock_redis):
    """Create an AsyncClient with mocked Redis attached to app.state."""
    app.state.redis = mock_redis
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
class TestDuplicateEventsResilience:
    """Test suite verifying behavior when duplicate event_ids are submitted."""

    async def test_duplicate_event_id_sequential_ingestion(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Test that sending the same event_id twice sequentially is accepted by the API.

        Current Behavior Documentation:
        - Both requests receive HTTP 202 Accepted.
        - Both return the identical event_id.
        - Redis xadd is invoked twice, pushing both entries to the stream.
        - Known limitation: Gateway does not deduplicate; stream consumer is responsible
          for deduplication or handling DB uniqueness constraints.
        """
        fixed_event_id = str(uuid.uuid4())
        event_payload = {
            "event_id": fixed_event_id,
            "source_id": "payment-gateway",
            "event_type": "api_call",
            "purpose_id": "payment_processing",
            "payload": {"transaction_id": "tx_1001", "amount": 500},
        }

        async with client as c:
            # 1. First submission
            resp1 = await c.post("/api/v1/events/ingest", json=event_payload)
            assert resp1.status_code == 202
            data1 = resp1.json()
            assert data1["status"] == "queued"
            assert data1["event_id"] == fixed_event_id

            # 2. Second submission with the exact same event_id
            resp2 = await c.post("/api/v1/events/ingest", json=event_payload)
            assert resp2.status_code == 202
            data2 = resp2.json()
            assert data2["status"] == "queued"
            assert data2["event_id"] == fixed_event_id

            # Verify both were queued to Redis stream
            assert mock_redis.xadd.call_count == 2
            first_call_args = mock_redis.xadd.call_args_list[0].kwargs
            second_call_args = mock_redis.xadd.call_args_list[1].kwargs

            first_data = orjson.loads(first_call_args["fields"]["data"])
            second_data = orjson.loads(second_call_args["fields"]["data"])

            assert first_data["event_id"] == fixed_event_id
            assert second_data["event_id"] == fixed_event_id

    async def test_duplicate_event_id_in_same_batch(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Test that submitting a batch containing duplicate event_ids is accepted and queued.

        Current Behavior Documentation:
        - Batch endpoint accepts the list with HTTP 202.
        - Returns count=2 and lists the duplicate IDs.
        - Pipeline queues both messages into Redis Stream.
        """
        duplicate_id = str(uuid.uuid4())
        batch_payload = [
            {
                "event_id": duplicate_id,
                "source_id": "auth-service",
                "event_type": "api_call",
                "payload": {"attempt": 1},
            },
            {
                "event_id": duplicate_id,
                "source_id": "auth-service",
                "event_type": "api_call",
                "payload": {"attempt": 2},
            },
        ]

        async with client as c:
            response = await c.post("/api/v1/events/ingest/batch", json=batch_payload)
            assert response.status_code == 202
            data = response.json()
            assert data["status"] == "queued"
            assert data["count"] == 2
            assert data["event_ids"] == [duplicate_id, duplicate_id]

            # Pipeline was executed once with 2 xadd operations
            pipe = mock_redis.pipeline.return_value
            assert pipe.xadd.call_count == 2
            pipe.execute.assert_called_once()

    async def test_concurrent_duplicate_ingestion(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Test submitting the same event_id across concurrent HTTP requests.
        Verifies that concurrency does not trigger race conditions or unhandled crashes in the API.
        """
        shared_event_id = str(uuid.uuid4())
        event = {
            "event_id": shared_event_id,
            "source_id": "sensor-stream",
            "event_type": "api_call",
            "payload": {"reading": 42.5},
        }

        async with client as c:
            # Dispatch 5 concurrent requests with the identical event_id
            tasks = [c.post("/api/v1/events/ingest", json=event) for _ in range(5)]
            responses = await asyncio.gather(*tasks)

            for resp in responses:
                assert resp.status_code == 202
                body = resp.json()
                assert body["status"] == "queued"
                assert body["event_id"] == shared_event_id

            assert mock_redis.xadd.call_count == 5

    async def test_same_event_id_different_payloads(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Test that two events sharing the same event_id but different payloads
        are both accepted and queued independently into Redis Streams.
        """
        clashing_id = str(uuid.uuid4())
        event_v1 = {
            "event_id": clashing_id,
            "source_id": "order-service",
            "event_type": "api_call",
            "payload": {"status": "created", "total": 100},
        }
        event_v2 = {
            "event_id": clashing_id,
            "source_id": "order-service",
            "event_type": "api_call",
            "payload": {"status": "cancelled", "total": 100},
        }

        async with client as c:
            resp1 = await c.post("/api/v1/events/ingest", json=event_v1)
            resp2 = await c.post("/api/v1/events/ingest", json=event_v2)

            assert resp1.status_code == 202
            assert resp2.status_code == 202
            assert resp1.json()["event_id"] == clashing_id
            assert resp2.json()["event_id"] == clashing_id

            assert mock_redis.xadd.call_count == 2
