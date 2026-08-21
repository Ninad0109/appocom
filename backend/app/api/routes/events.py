"""Events ingestion API route."""

import orjson
from fastapi import APIRouter, Request, status

from app.config import settings
from app.models.event import IngestionEvent, EventResponse

router = APIRouter()


@router.post(
    "/events/ingest",
    response_model=EventResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest a privacy event",
    description="Accept an event and queue it for compliance analysis. Returns 202 immediately.",
)
async def ingest_event(event: IngestionEvent, request: Request):
    """
    Ingest an event into the privacy monitoring pipeline.

    The event is validated and pushed to Redis Streams for async processing.
    The compliance engine will scan for PII, evaluate purpose compliance,
    and check retention policies in the background.
    """
    redis = request.app.state.redis

    # Push to Redis Stream
    await redis.xadd(
        name=settings.REDIS_STREAM_KEY,
        fields={"data": orjson.dumps(event.model_dump(mode="json")).decode()},
        maxlen=settings.REDIS_STREAM_MAXLEN,
        approximate=True,
    )

    return EventResponse(status="queued", event_id=event.event_id)


@router.post(
    "/events/ingest/batch",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest multiple events",
)
async def ingest_batch(events: list[IngestionEvent], request: Request):
    """Ingest a batch of events into the pipeline."""
    redis = request.app.state.redis
    pipe = redis.pipeline()

    for event in events:
        pipe.xadd(
            name=settings.REDIS_STREAM_KEY,
            fields={"data": orjson.dumps(event.model_dump(mode="json")).decode()},
            maxlen=settings.REDIS_STREAM_MAXLEN,
            approximate=True,
        )

    await pipe.execute()

    return {
        "status": "queued",
        "count": len(events),
        "event_ids": [e.event_id for e in events],
    }
