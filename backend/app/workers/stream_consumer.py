"""Redis Stream consumer — processes events through the compliance engine."""

import asyncio
import logging
import uuid
from datetime import datetime, timezone

import orjson
import redis.asyncio as aioredis

from app.config import settings
from app.core.pii_detector import create_pii_analyzer, detect_pii, redact_text
from app.core.purpose_engine import PurposeEngine
from app.core.retention_auditor import RetentionAuditor
from app.core.compliance_engine import ComplianceEngine
from app.db.database import async_session_factory
from app.db.tables import ComplianceIncident, PrivacyEvent

logger = logging.getLogger(__name__)

# Consumer identity
CONSUMER_NAME = f"worker-{uuid.uuid4().hex[:8]}"


def flatten_payload(payload: dict) -> str:
    """Recursively flatten a JSON payload into scannable text."""
    parts = []
    for key, value in payload.items():
        if isinstance(value, dict):
            parts.append(flatten_payload(value))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    parts.append(flatten_payload(item))
                else:
                    parts.append(f"{key}={item}")
        else:
            parts.append(f"{key}={value}")
    return " ".join(parts)


async def process_event(
    event_data: dict,
    compliance_engine: ComplianceEngine,
    redis: aioredis.Redis,
):
    """Process a single event through the compliance pipeline."""
    async with async_session_factory() as session:
        try:
            # Extract payload text for PII scanning
            payload = event_data.get("payload", {})
            payload_text = flatten_payload(payload)

            # Store the event
            event_id = event_data.get("event_id", str(uuid.uuid4()))
            event_record = PrivacyEvent(
                id=uuid.UUID(event_id) if len(event_id) == 36 else uuid.uuid4(),
                source_id=event_data.get("source_id", "unknown"),
                event_type=event_data.get("event_type", "unknown"),
                purpose_id=event_data.get("purpose_id"),
                payload=payload,
                payload_text=payload_text,
                pii_detected=False,
                pii_entities=[],
            )

            # Run compliance evaluation
            incidents = await compliance_engine.evaluate({
                "event_id": str(event_record.id),
                "source_id": event_record.source_id,
                "event_type": event_record.event_type,
                "purpose_id": event_record.purpose_id,
                "payload": payload,
                "payload_text": payload_text,
            })

            # Update event with PII detection results
            if incidents:
                all_pii_types = set()
                for inc in incidents:
                    all_pii_types.update(inc.get("pii_types_detected", []))

                event_record.pii_detected = True
                event_record.pii_entities = [
                    {"entity": t} for t in all_pii_types
                ]

            session.add(event_record)

            # Create incident records
            for inc_data in incidents:
                incident = ComplianceIncident(
                    event_id=event_record.id,
                    source_id=event_record.source_id,
                    pillar=inc_data.get("pillar", "PII_LEAKAGE"),
                    severity=inc_data.get("severity", "HIGH"),
                    violation_summary=inc_data.get("violation_summary", ""),
                    pii_types_detected=inc_data.get("pii_types_detected", []),
                    redacted_snippet=inc_data.get("redacted_snippet"),
                    remediation_advice=inc_data.get("remediation_advice"),
                )
                session.add(incident)

                # Publish to Redis Pub/Sub for live dashboard
                await redis.publish(
                    settings.WS_BROADCAST_CHANNEL,
                    orjson.dumps({
                        "incident_id": str(incident.id),
                        "source_id": incident.source_id,
                        "pillar": incident.pillar,
                        "severity": incident.severity,
                        "violation_summary": incident.violation_summary,
                        "pii_types_detected": incident.pii_types_detected,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }).decode(),
                )

            await session.commit()

            if incidents:
                logger.info(
                    f"Event {event_id}: {len(incidents)} violation(s) detected "
                    f"from {event_record.source_id}"
                )
            else:
                logger.debug(f"Event {event_id}: clean")

        except Exception as e:
            await session.rollback()
            logger.error(f"Error processing event: {e}", exc_info=True)


async def start_consumer(redis: aioredis.Redis):
    """
    Main consumer loop: read from Redis Stream, process through compliance engine.

    This runs as a background task within the FastAPI lifespan.
    """
    logger.info(f"Starting stream consumer '{CONSUMER_NAME}'...")

    # Initialize the compliance engine components
    pii_analyzer = create_pii_analyzer()
    purpose_engine = PurposeEngine()
    retention_auditor = RetentionAuditor()
    compliance_engine = ComplianceEngine(
        pii_detector_analyzer=pii_analyzer,
        purpose_engine=purpose_engine,
        retention_auditor=retention_auditor,
    )

    while True:
        try:
            # Read from Redis Stream with consumer group
            messages = await redis.xreadgroup(
                groupname=settings.REDIS_CONSUMER_GROUP,
                consumername=CONSUMER_NAME,
                streams={settings.REDIS_STREAM_KEY: ">"},
                count=50,
                block=5000,
            )

            if not messages:
                continue

            for stream_name, entries in messages:
                for msg_id, fields in entries:
                    try:
                        event_data = orjson.loads(fields.get("data", "{}"))
                        await process_event(event_data, compliance_engine, redis)
                        # Acknowledge the message
                        await redis.xack(
                            settings.REDIS_STREAM_KEY,
                            settings.REDIS_CONSUMER_GROUP,
                            msg_id,
                        )
                    except Exception as e:
                        logger.error(
                            f"Failed to process message {msg_id}: {e}",
                            exc_info=True,
                        )

        except asyncio.CancelledError:
            logger.info("Stream consumer shutting down...")
            raise
        except Exception as e:
            logger.error(f"Consumer error: {e}", exc_info=True)
            await asyncio.sleep(2)  # backoff on error
