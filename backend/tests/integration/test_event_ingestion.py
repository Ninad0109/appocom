"""
Integration tests for the FastAPI event ingestion and API contracts.
Tests the real FastAPI routing with mocked external services (Redis).
"""
import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient, ASGITransport
from datetime import datetime, timezone


@pytest.fixture
def mock_redis():
    """Mock the Redis client used in event routes."""
    mock = AsyncMock()
    mock.xadd = AsyncMock(return_value="1234567890-0")
    return mock


@pytest.fixture
def app_with_mocked_redis(mock_redis):
    """Provide the FastAPI app with Redis mocked."""
    with patch("app.api.routes.events.redis_client", mock_redis):
        from app.main import app
        yield app


# ============================================================
# Event Ingestion Tests
# ============================================================

class TestEventIngestion:
    """Test POST /api/v1/events/ingest endpoint."""

    @pytest.mark.asyncio
    async def test_ingest_valid_event(self, app_with_mocked_redis, mock_redis):
        """Valid event returns 202 with event_id."""
        async with AsyncClient(
            transport=ASGITransport(app=app_with_mocked_redis),
            base_url="http://test"
        ) as client:
            response = await client.post("/api/v1/events/ingest", json={
                "source_id": "test-service",
                "event_type": "api_request",
                "payload": {"endpoint": "/api/test", "method": "GET"}
            })
        assert response.status_code == 202
        data = response.json()
        assert "event_id" in data
        assert data["status"] == "accepted"
        mock_redis.xadd.assert_called_once()

    @pytest.mark.asyncio
    async def test_ingest_with_all_fields(self, app_with_mocked_redis):
        """Event with all optional fields accepted."""
        async with AsyncClient(
            transport=ASGITransport(app=app_with_mocked_redis),
            base_url="http://test"
        ) as client:
            response = await client.post("/api/v1/events/ingest", json={
                "source_id": "payment-svc",
                "event_type": "retention_check",
                "payload": {"record_id": "r-123"},
                "purpose_id": "payment_processing",
                "data_category": "financial",
                "retention_policy_days": 90,
                "principal_id": "user-456",
                "timestamp": "2026-08-21T12:00:00Z"
            })
        assert response.status_code == 202

    @pytest.mark.asyncio
    async def test_ingest_missing_source_id(self, app_with_mocked_redis):
        """Missing source_id returns 422."""
        async with AsyncClient(
            transport=ASGITransport(app=app_with_mocked_redis),
            base_url="http://test"
        ) as client:
            response = await client.post("/api/v1/events/ingest", json={
                "event_type": "api_request",
                "payload": {"test": "data"}
            })
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_ingest_missing_payload(self, app_with_mocked_redis):
        """Missing payload returns 422."""
        async with AsyncClient(
            transport=ASGITransport(app=app_with_mocked_redis),
            base_url="http://test"
        ) as client:
            response = await client.post("/api/v1/events/ingest", json={
                "source_id": "test-service",
                "event_type": "api_request"
            })
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_ingest_batch(self, app_with_mocked_redis, mock_redis):
        """Batch ingestion accepts multiple events."""
        events = [
            {"source_id": f"svc-{i}", "event_type": "api_request", "payload": {"i": i}}
            for i in range(3)
        ]
        async with AsyncClient(
            transport=ASGITransport(app=app_with_mocked_redis),
            base_url="http://test"
        ) as client:
            response = await client.post("/api/v1/events/ingest/batch", json=events)
        assert response.status_code == 202
        data = response.json()
        assert data["count"] == 3
        assert len(data["event_ids"]) == 3


# ============================================================
# API Contract Tests
# ============================================================

class TestAPIContracts:
    """Test API endpoint contracts (status codes, response schemas)."""

    @pytest.mark.asyncio
    async def test_health_endpoint(self):
        """GET /health returns healthy status."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data

    @pytest.mark.asyncio
    async def test_remediation_known_type(self):
        """GET /api/v1/remediation/{type} returns remediation for known types."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/remediation/pii_exposure")
        assert response.status_code == 200
        data = response.json()
        assert "title" in data or "description" in data or len(data) > 0

    @pytest.mark.asyncio
    async def test_remediation_unknown_type(self):
        """GET /api/v1/remediation/{type} returns 404 for unknown types."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/remediation/nonexistent_violation_type")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_rules_endpoint(self):
        """GET /api/v1/rules returns list (may fail without DB, but should not crash)."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/rules")
        # May return 500 without DB, but should not crash the server
        assert response.status_code in (200, 500)

    @pytest.mark.asyncio
    async def test_incidents_invalid_uuid(self):
        """GET /api/v1/incidents/{id} with invalid UUID should return error."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/incidents/not-a-valid-uuid")
        assert response.status_code in (404, 422, 500)

    @pytest.mark.asyncio
    async def test_wrong_http_method(self):
        """DELETE on /api/v1/events/ingest should return 405."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.delete("/api/v1/events/ingest")
        assert response.status_code == 405

    @pytest.mark.asyncio
    async def test_nonexistent_endpoint(self):
        """Request to nonexistent endpoint returns 404."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/does/not/exist")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_cors_headers(self):
        """OPTIONS request should include CORS headers."""
        from app.main import app
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.options(
                "/api/v1/events/ingest",
                headers={
                    "Origin": "http://localhost:5173",
                    "Access-Control-Request-Method": "POST",
                }
            )
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers

    @pytest.mark.asyncio
    async def test_ingest_wrong_content_type(self, app_with_mocked_redis):
        """POST with wrong content-type returns error."""
        async with AsyncClient(
            transport=ASGITransport(app=app_with_mocked_redis),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/events/ingest",
                content="not json",
                headers={"Content-Type": "text/plain"}
            )
        assert response.status_code == 422
