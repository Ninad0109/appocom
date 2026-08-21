from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from contextlib import asynccontextmanager
import asyncio
import logging

from .config import settings
from .buffer import EventBuffer
from .transport import TransportClient
from .collector import process_event
from .health import get_health, update_queue_depth, update_backend_status, record_send_success, health_status
from .metrics import metrics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize components
buffer = EventBuffer(db_path=settings.DB_PATH, max_size=settings.MAX_QUEUE_SIZE)
transport = TransportClient(
    backend_url=settings.BACKEND_URL,
    api_token=settings.API_TOKEN,
    verify_tls=settings.VERIFY_TLS,
    retry_interval=settings.RETRY_INTERVAL_SECONDS,
    max_backoff=settings.MAX_RETRY_BACKOFF_SECONDS
)

health_status.redaction_mode = settings.REDACTION_MODE

async def background_sender():
    backoff = settings.RETRY_INTERVAL_SECONDS
    while True:
        try:
            depth = buffer.get_depth()
            update_queue_depth(depth)
            
            if depth > 0:
                events = buffer.dequeue(batch_size=50)
                if events:
                    event_ids = [e[0] for e in events]
                    event_data = [e[1] for e in events]
                    
                    results = await transport.send_batch(event_data)
                    
                    all_success = True
                    for event_id, success in zip(event_ids, results):
                        if success:
                            buffer.acknowledge(event_id)
                            metrics.increment("sends_success")
                            record_send_success()
                        else:
                            all_success = False
                            metrics.increment("sends_failed")
                            
                    if not all_success:
                        update_backend_status(False)
                        await asyncio.sleep(backoff)
                        backoff = min(backoff * 2, settings.MAX_RETRY_BACKOFF_SECONDS)
                        continue
                        
            # Reset backoff on success or empty queue
            backoff = settings.RETRY_INTERVAL_SECONDS
            await asyncio.sleep(1)
            
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in background sender: {e}")
            await asyncio.sleep(settings.RETRY_INTERVAL_SECONDS)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Edge Gateway...")
    sender_task = asyncio.create_task(background_sender())
    yield
    # Shutdown
    logger.info("Shutting down Edge Gateway...")
    sender_task.cancel()
    try:
        await sender_task
    except asyncio.CancelledError:
        pass

app = FastAPI(title="DPDP Edge Gateway", lifespan=lifespan)

@app.post("/api/v1/events/ingest")
async def ingest_event(request: Request):
    try:
        raw_event = await request.json()
        processed_event = await process_event(raw_event)
        buffer.enqueue(processed_event["event_id"], processed_event)
        return {"status": "success", "event_id": processed_event["event_id"]}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Ingestion error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/api/v1/events/ingest/batch")
async def ingest_batch(request: Request):
    try:
        data = await request.json()
        raw_events = data.get("events", [])
        if not isinstance(raw_events, list):
            raise ValueError("events must be a list")
            
        processed_ids = []
        for raw_event in raw_events:
            processed_event = await process_event(raw_event)
            buffer.enqueue(processed_event["event_id"], processed_event)
            processed_ids.append(processed_event["event_id"])
            
        return {"status": "success", "event_ids": processed_ids}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Batch ingestion error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/health")
async def health_check():
    return get_health()
