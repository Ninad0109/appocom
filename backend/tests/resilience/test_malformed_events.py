"""
Resilience tests for malformed events and invalid inputs at the ingestion API.

Tests edge cases, schema violations, payload size limits, and invalid headers
to verify that the ingestion endpoint responds with appropriate HTTP status codes
and does not crash or corrupt the Redis queue.
"""

from unittest.mock import AsyncMock, MagicMock
import httpx
import pytest

from app.main import app


@pytest.fixture
def mock_redis():
    """Mock Redis client for ingestion endpoint testing."""
    redis_mock = AsyncMock()
    redis_mock.xadd = AsyncMock(return_value="1700000000000-0")

    pipe_mock = AsyncMock()
    pipe_mock.xadd = MagicMock()
    pipe_mock.execute = AsyncMock(return_value=["1700000000000-0"])
    redis_mock.pipeline = MagicMock(return_value=pipe_mock)

    return redis_mock


@pytest.fixture
def client(mock_redis):
    """Create an AsyncClient with mocked Redis attached to app.state."""
    app.state.redis = mock_redis
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
class TestMalformedEventsResilience:
    """Test suite verifying robustness against malformed or hostile event inputs."""

    async def test_empty_json_body(self, client: httpx.AsyncClient, mock_redis: AsyncMock):
        """
        Verify that an empty JSON body ({}) is rejected with HTTP 422 Unprocessable Entity
        due to missing required fields (source_id, event_type, payload).
        """
        async with client as c:
            response = await c.post("/api/v1/events/ingest", json={})
            assert response.status_code == 422
            mock_redis.xadd.assert_not_called()

    async def test_invalid_json_string(self, client: httpx.AsyncClient, mock_redis: AsyncMock):
        """
        Verify that broken / unparseable JSON string returns HTTP 422.
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                content=b'{"source_id": "test", "event_type": "api_call", broken_json',
                headers={"Content-Type": "application/json"},
            )
            assert response.status_code == 422
            mock_redis.xadd.assert_not_called()

    async def test_missing_event_type(self, client: httpx.AsyncClient, mock_redis: AsyncMock):
        """
        Verify that missing required 'event_type' field returns HTTP 422.
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                json={"source_id": "payment-service", "payload": {"amount": 100}},
            )
            assert response.status_code == 422
            errors = response.json().get("detail", [])
            assert any("event_type" in str(err) for err in errors)
            mock_redis.xadd.assert_not_called()

    async def test_missing_source_id(self, client: httpx.AsyncClient, mock_redis: AsyncMock):
        """
        Verify that missing required 'source_id' field returns HTTP 422.
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                json={"event_type": "api_call", "payload": {"amount": 100}},
            )
            assert response.status_code == 422
            errors = response.json().get("detail", [])
            assert any("source_id" in str(err) for err in errors)
            mock_redis.xadd.assert_not_called()

    async def test_missing_payload(self, client: httpx.AsyncClient, mock_redis: AsyncMock):
        """
        Verify that missing required 'payload' field returns HTTP 422.
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                json={"source_id": "payment-service", "event_type": "api_call"},
            )
            assert response.status_code == 422
            mock_redis.xadd.assert_not_called()

    async def test_missing_timestamp_is_accepted(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Verify that missing optional 'timestamp' field is accepted with HTTP 202.
        Timestamp defaults to None / generated at processing.
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                json={
                    "source_id": "payment-service",
                    "event_type": "api_call",
                    "payload": {"status": "ok"},
                },
            )
            assert response.status_code == 202
            data = response.json()
            assert data["status"] == "queued"
            assert "event_id" in data
            mock_redis.xadd.assert_called_once()

    async def test_invalid_timestamp_format(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Verify that invalid timestamp string format (not ISO 8601) returns HTTP 422.
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                json={
                    "source_id": "payment-service",
                    "event_type": "api_call",
                    "payload": {"status": "ok"},
                    "timestamp": "not-a-valid-datetime-value",
                },
            )
            assert response.status_code == 422
            errors = response.json().get("detail", [])
            assert any("timestamp" in str(err) for err in errors)
            mock_redis.xadd.assert_not_called()

    async def test_extremely_large_payload(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Verify that an extremely large payload (>1MB string inside dict) is processed
        without crashing the FastAPI application.
        """
        large_string = "X" * (1024 * 1024 + 1024)  # ~1.001 MB
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                json={
                    "source_id": "bulk-data-service",
                    "event_type": "db_query",
                    "payload": {"large_field": large_string},
                },
            )
            assert response.status_code == 202
            data = response.json()
            assert data["status"] == "queued"
            assert mock_redis.xadd.call_count == 1

    async def test_unexpected_extra_fields_allowed(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Verify that unexpected additional fields in the JSON body do not break ingestion
        (Pydantic allows/ignores extra fields by default).
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                json={
                    "source_id": "auth-service",
                    "event_type": "api_call",
                    "payload": {"action": "login"},
                    "unexpected_meta": "extra_data_value",
                    "client_version": "v3.2.1",
                    "unknown_tag": [1, 2, 3],
                },
            )
            assert response.status_code == 202
            data = response.json()
            assert data["status"] == "queued"
            assert mock_redis.xadd.call_count == 1

    async def test_null_values_for_required_fields(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Verify that null values for required fields (source_id, event_type, payload)
        are rejected with HTTP 422.
        """
        test_cases = [
            {"source_id": None, "event_type": "api_call", "payload": {}},
            {"source_id": "test-svc", "event_type": None, "payload": {}},
            {"source_id": "test-svc", "event_type": "api_call", "payload": None},
        ]

        async with client as c:
            for case in test_cases:
                response = await c.post("/api/v1/events/ingest", json=case)
                assert (
                    response.status_code == 422
                ), f"Case {case} should have returned 422 but got {response.status_code}"
                mock_redis.xadd.assert_not_called()

    async def test_wrong_content_type_header(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Verify that sending non-JSON content-type header (e.g. text/plain) is rejected.
        """
        async with client as c:
            response = await c.post(
                "/api/v1/events/ingest",
                content=b"plain text payload body",
                headers={"Content-Type": "text/plain"},
            )
            # FastAPI returns 422 for unparseable body with non-json content-type
            assert response.status_code in (415, 422)
            mock_redis.xadd.assert_not_called()

    async def test_batch_ingest_malformed_event(
        self, client: httpx.AsyncClient, mock_redis: AsyncMock
    ):
        """
        Verify that batch ingestion endpoint rejects a batch if any event is malformed.
        """
        batch_events = [
            {
                "source_id": "valid-service",
                "event_type": "api_call",
                "payload": {"status": "ok"},
            },
            {
                # Missing source_id and event_type
                "payload": {"status": "broken"},
            },
        ]
        async with client as c:
            response = await c.post("/api/v1/events/ingest/batch", json=batch_events)
            assert response.status_code == 422
            # Batch pipeline should not have executed
            mock_redis.pipeline.return_value.execute.assert_not_called()
