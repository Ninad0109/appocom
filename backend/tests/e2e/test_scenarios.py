"""
End-to-End (E2E) Test Scenarios for DPDP Privacy Sentinel.

These scenarios validate the entire data processing pipeline:
1. Ingestion of privacy events via HTTP API (POST /api/v1/events/ingest)
2. Asynchronous queuing into Redis Streams
3. Background stream consumer worker processing events
4. Compliance Engine evaluation (PII Detection, Purpose Engine, Retention Auditor)
5. Incident persistence in PostgreSQL / SQLite database
6. Verification of incidents via REST API (GET /api/v1/incidents)

Requirements:
- Running FastAPI backend (default: http://localhost:8000)
- Running Redis instance
- Running PostgreSQL database (or configured DB)
- Background worker consumer active

Run with:
    pytest -m e2e tests/e2e/test_scenarios.py
"""

import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
import pytest

# Base URL for E2E tests against running backend
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
INGEST_ENDPOINT = f"{BASE_URL}/api/v1/events/ingest"
INCIDENTS_ENDPOINT = f"{BASE_URL}/api/v1/incidents"
HEALTH_ENDPOINT = f"{BASE_URL}/health"


def is_backend_healthy() -> bool:
    """Check if the backend service is up and healthy."""
    try:
        response = httpx.get(HEALTH_ENDPOINT, timeout=1.5)
        return response.status_code == 200
    except Exception:
        return False


# Skip marker for E2E tests when running services are not detected
requires_backend = pytest.mark.skipif(
    not is_backend_healthy(),
    reason=f"E2E tests require running backend at {BASE_URL}. Start server with 'uvicorn app.main:app' first.",
)


# ============================================================================
# Helper Functions
# ============================================================================

def send_event(event_data: Dict[str, Any], timeout: float = 5.0) -> httpx.Response:
    """
    Send an ingestion event to the FastAPI ingest endpoint.

    Args:
        event_data: IngestionEvent dictionary
        timeout: Request timeout in seconds

    Returns:
        httpx.Response from POST /api/v1/events/ingest
    """
    with httpx.Client(base_url=BASE_URL, timeout=timeout) as client:
        return client.post("/api/v1/events/ingest", json=event_data)


def poll_incidents(
    source_id: str,
    expected_count: int = 1,
    timeout: float = 8.0,
    poll_interval: float = 0.5,
) -> List[Dict[str, Any]]:
    """
    Poll the incidents endpoint until expected incidents are created or timeout expires.

    Args:
        source_id: Unique source_id to filter incidents
        expected_count: Minimum number of expected incidents
        timeout: Maximum seconds to wait
        poll_interval: Seconds between polls

    Returns:
        List of incident dicts returned from API
    """
    start_time = time.time()
    with httpx.Client(base_url=BASE_URL, timeout=5.0) as client:
        while time.time() - start_time < timeout:
            response = client.get(
                "/api/v1/incidents",
                params={"source_id": source_id, "per_page": 50},
            )
            if response.status_code == 200:
                data = response.json()
                incidents = data.get("incidents", [])
                if len(incidents) >= expected_count:
                    return incidents
            time.sleep(poll_interval)

    # Final attempt
    with httpx.Client(base_url=BASE_URL, timeout=5.0) as client:
        response = client.get(
            "/api/v1/incidents",
            params={"source_id": source_id, "per_page": 50},
        )
        if response.status_code == 200:
            return response.json().get("incidents", [])
    return []


# ============================================================================
# E2E Test Scenarios
# ============================================================================

@pytest.mark.e2e
@requires_backend
class TestE2EScenarios:
    """Canonical E2E Scenarios for DPDP Compliance Monitoring."""

    def test_scenario_1_compliant_event_no_violation(self):
        """
        SCENARIO 1 - COMPLIANT: Authorized transaction with no unauthorized PII.

        Documentation:
        --------------
        - Description: An OTP authentication service emits an event confirming successful
          token validation with non-PII operational identifiers.
        - Expected Input:
            * event_type: "api_call"
            * purpose_id: "otp_authentication"
            * payload: {"user_id": "usr_98214", "auth_status": "SUCCESS", "method": "sms_otp"}
        - Expected Flow:
            1. POST /api/v1/events/ingest accepts event and returns HTTP 202.
            2. Event is queued in Redis Stream 'dpdp:events:stream'.
            3. Stream consumer extracts payload text and scans for PII.
            4. Presidio finds no unauthorized PII; PurposeEngine finds no excess fields.
            5. Event is saved to 'privacy_events' as clean.
        - Expected Output:
            * No compliance incident is generated for this source_id.
            * GET /api/v1/incidents?source_id=<unique_id> returns empty list.
        """
        unique_source = f"e2e-otp-clean-{uuid.uuid4().hex[:6]}"
        event = {
            "event_id": str(uuid.uuid4()),
            "source_id": unique_source,
            "event_type": "api_call",
            "purpose_id": "otp_authentication",
            "payload": {
                "user_id": "usr_98214",
                "auth_status": "SUCCESS",
                "method": "sms_otp",
                "attempt_count": 1,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # 1. Send event
        response = send_event(event)
        assert response.status_code == 202, f"Expected 202 Accepted, got {response.status_code}: {response.text}"
        body = response.json()
        assert body["status"] == "queued"
        assert body["event_id"] == event["event_id"]

        # 2. Poll incidents (should remain 0)
        time.sleep(2.0)
        incidents = poll_incidents(source_id=unique_source, expected_count=1, timeout=3.0)
        assert len(incidents) == 0, f"Expected 0 incidents for compliant event, got {len(incidents)}: {incidents}"

    def test_scenario_2_purpose_violation(self):
        """
        SCENARIO 2 - PURPOSE VIOLATION: Marketing service using data outside declared purpose.

        Documentation:
        --------------
        - Description: An event is submitted with purpose_id='otp_authentication', but the payload
          contains customer email and promotional campaign tracking data (excess PII not permitted
          for OTP authentication).
        - Expected Input:
            * event_type: "api_call"
            * purpose_id: "otp_authentication" (allows only IN_PHONE_NUMBER)
            * payload: {"phone": "9876543210", "email": "synthetic.user@example.com", "campaign": "festive_promo"}
        - Expected Flow:
            1. POST /api/v1/events/ingest queues event (HTTP 202).
            2. Stream consumer detects PII: IN_PHONE_NUMBER, EMAIL_ADDRESS.
            3. PurposeEngine compares detected PII against 'otp_authentication' policy.
            4. Detects 'EMAIL_ADDRESS' as excess PII -> Creates PURPOSE_VIOLATION.
            5. Incident stored in DB and broadcast over Redis pub/sub.
        - Expected Output:
            * GET /api/v1/incidents returns incident with pillar='PURPOSE_VIOLATION' and rule_code='PUR_001'.
        """
        unique_source = f"e2e-mktg-purp-{uuid.uuid4().hex[:6]}"
        event = {
            "event_id": str(uuid.uuid4()),
            "source_id": unique_source,
            "event_type": "api_call",
            "purpose_id": "otp_authentication",
            "payload": {
                "phone": "9876543210",
                "email": "synthetic.user@example.com",
                "campaign": "festive_promo",
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # 1. Send event
        response = send_event(event)
        assert response.status_code == 202

        # 2. Poll for purpose violation incident
        incidents = poll_incidents(source_id=unique_source, expected_count=1, timeout=8.0)
        assert len(incidents) >= 1, "Expected at least 1 incident to be created"

        purpose_incidents = [i for i in incidents if i["pillar"] == "PURPOSE_VIOLATION"]
        assert len(purpose_incidents) >= 1, f"Expected PURPOSE_VIOLATION incident, got: {incidents}"
        pur_inc = purpose_incidents[0]
        assert pur_inc["source_id"] == unique_source
        assert pur_inc["rule_code"] == "PUR_001"
        assert "EMAIL_ADDRESS" in pur_inc["pii_types_detected"]

    def test_scenario_3_pii_leakage_in_logs(self):
        """
        SCENARIO 3 - PII LEAKAGE: Unmasked phone number and PAN in application error log.

        Documentation:
        --------------
        - Description: An application error log contains unredacted Indian PII (phone number
          and PAN card) leaked in the log message.
        - Expected Input:
            * event_type: "error_log"
            * payload: {"level": "ERROR", "message": "Failed checkout for customer phone=9876543210 PAN=ABCPE1234F"}
        - Expected Flow:
            1. POST /api/v1/events/ingest accepts log event.
            2. Stream consumer flattens payload and runs Presidio PII detection.
            3. Detects IN_PHONE_NUMBER and IN_PAN.
            4. ComplianceEngine generates PII_LEAKAGE incidents for both entities.
            5. Incidents saved with HIGH/MEDIUM severity and remediation recommendations.
        - Expected Output:
            * GET /api/v1/incidents returns incidents with pillar='PII_LEAKAGE'.
            * pii_types_detected includes 'IN_PHONE_NUMBER' and 'IN_PAN'.
        """
        unique_source = f"e2e-log-leak-{uuid.uuid4().hex[:6]}"
        event = {
            "event_id": str(uuid.uuid4()),
            "source_id": unique_source,
            "event_type": "error_log",
            "payload": {
                "level": "ERROR",
                "service": "checkout-service",
                "message": "Failed checkout for customer phone=9876543210 PAN=ABCPE1234F",
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # 1. Send event
        response = send_event(event)
        assert response.status_code == 202

        # 2. Poll for PII leakage incidents
        incidents = poll_incidents(source_id=unique_source, expected_count=2, timeout=8.0)
        assert len(incidents) >= 2, f"Expected at least 2 PII leakage incidents, got {len(incidents)}: {incidents}"

        pii_incidents = [i for i in incidents if i["pillar"] == "PII_LEAKAGE"]
        detected_types = set()
        for inc in pii_incidents:
            detected_types.update(inc.get("pii_types_detected", []))

        assert "IN_PHONE_NUMBER" in detected_types
        assert "IN_PAN" in detected_types

    def test_scenario_4_retention_violation(self):
        """
        SCENARIO 4 - RETENTION VIOLATION: Record retained 97 days with 30-day retention policy.

        Documentation:
        --------------
        - Description: A periodic retention scanner submits an event for a user session record
          created 97 days ago where the declared retention limit is 30 days.
        - Expected Input:
            * event_type: "retention_check"
            * record_created_at: 97 days in the past (ISO format)
            * policy_retention_days: 30
            * record_id: "rec_session_97days"
            * data_category: "session_logs"
        - Expected Flow:
            1. POST /api/v1/events/ingest accepts event.
            2. Stream consumer routes 'retention_check' event to RetentionAuditor.
            3. RetentionAuditor computes age (97 days) - policy (30 days) = 67 overage days.
            4. Overage > 30 days triggers HIGH severity RETENTION_VIOLATION.
            5. Incident created with rule_code='RET_001'.
        - Expected Output:
            * GET /api/v1/incidents returns incident with pillar='RETENTION_VIOLATION',
              rule_code='RET_001', severity='HIGH'.
        """
        unique_source = f"e2e-ret-audit-{uuid.uuid4().hex[:6]}"
        record_created_at = (datetime.now(timezone.utc) - timedelta(days=97)).isoformat()

        event = {
            "event_id": str(uuid.uuid4()),
            "source_id": unique_source,
            "event_type": "retention_check",
            "payload": {
                "record_id": "rec_session_97days",
                "data_category": "session_logs",
                "storage_tier": "cold_s3",
            },
            "record_created_at": record_created_at,
            "policy_retention_days": 30,
            "record_id": "rec_session_97days",
            "data_category": "session_logs",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # 1. Send event
        response = send_event(event)
        assert response.status_code == 202

        # 2. Poll for retention violation incident
        incidents = poll_incidents(source_id=unique_source, expected_count=1, timeout=8.0)
        assert len(incidents) >= 1, f"Expected retention violation incident, got: {incidents}"

        ret_inc = next((i for i in incidents if i["pillar"] == "RETENTION_VIOLATION"), None)
        assert ret_inc is not None, f"No RETENTION_VIOLATION found in: {incidents}"
        assert ret_inc["rule_code"] == "RET_001"
        assert ret_inc["severity"] == "HIGH"
        assert "67 days" in ret_inc["violation_summary"] or "retained" in ret_inc["violation_summary"]

    def test_scenario_5_erasure_failure(self):
        """
        SCENARIO 5 - ERASURE FAILURE: Data deletion requested 45 days ago still present in secondary storage.

        Documentation:
        --------------
        - Description: A data principal submitted an erasure request 45 days ago. While primary
          PostgreSQL was purged, secondary S3 analytical storage still contains principal data.
        - Expected Input:
            * event_type: "erasure_check"
            * principal_id: "prin_usr_4499"
            * requested_at: 45 days in the past (ISO format)
            * storage_locations: [
                {"name": "primary_postgres", "data_present": False},
                {"name": "secondary_s3_lake", "data_present": True}
              ]
        - Expected Flow:
            1. POST /api/v1/events/ingest queues erasure verification event.
            2. Stream consumer routes 'erasure_check' event to RetentionAuditor.audit_erasure().
            3. Identifies un-erased copy in 'secondary_s3_lake'.
            4. Creates ERASURE_VIOLATION incident with rule_code='ERA_001' and severity='HIGH'.
            5. Incident persisted with remediation guidance on DPDP Section 12(3) Right to Erasure.
        - Expected Output:
            * GET /api/v1/incidents returns incident with rule_code='ERA_001', pillar='RETENTION_VIOLATION',
              referencing 'secondary_s3_lake'.
        """
        unique_source = f"e2e-era-audit-{uuid.uuid4().hex[:6]}"
        requested_at = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()

        event = {
            "event_id": str(uuid.uuid4()),
            "source_id": unique_source,
            "event_type": "erasure_check",
            "principal_id": "prin_usr_4499",
            "requested_at": requested_at,
            "storage_locations": [
                {"name": "primary_postgres", "data_present": False},
                {"name": "secondary_s3_lake", "data_present": True},
            ],
            "payload": {
                "principal_id": "prin_usr_4499",
                "request_channel": "dsar_portal",
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # 1. Send event
        response = send_event(event)
        assert response.status_code == 202

        # 2. Poll for erasure violation incident
        incidents = poll_incidents(source_id=unique_source, expected_count=1, timeout=8.0)
        assert len(incidents) >= 1, f"Expected erasure failure incident, got: {incidents}"

        era_inc = next((i for i in incidents if i["rule_code"] == "ERA_001"), None)
        assert era_inc is not None, f"No ERA_001 incident found in: {incidents}"
        assert era_inc["severity"] == "HIGH"
        assert "secondary_s3_lake" in era_inc["violation_summary"]
