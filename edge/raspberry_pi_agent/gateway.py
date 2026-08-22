import os
import re
import hmac
import hashlib
import json
import time
import logging
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import httpx
import uvicorn
from typing import Any

from config import settings

# Configure logging with clear format for demo
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger("edge-gateway")

app = FastAPI(title="Raspberry Pi Edge Gateway")

# Allow all CORS origins so browser dashboard can POST directly to Pi
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Metrics
START_TIME = time.time()
metrics = {
    "events_collected": 0,
    "events_forwarded": 0,
    "events_filtered": 0,
}

def redact_pii(text: str) -> str:
    if not isinstance(text, str):
        return text
    # Mask Aadhaar (12 digits) to ****XXXX (keep last 4)
    # Using regex to match 12 digits roughly
    text = re.sub(r'\b\d{8}(\d{4})\b', r'********\1', text)
    # Mask phone (10 digits) to ******XXXX
    text = re.sub(r'\b\d{6}(\d{4})\b', r'******\1', text)
    # Mask email
    text = re.sub(r'\b([a-zA-Z0-9_.+-])[a-zA-Z0-9_.+-]*(@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)\b', r'\1***\2', text)
    return text

def filter_event_data(data: Any, filtered_flag: list) -> Any:
    if isinstance(data, dict):
        return {k: filter_event_data(v, filtered_flag) for k, v in data.items()}
    elif isinstance(data, list):
        return [filter_event_data(v, filtered_flag) for v in data]
    elif isinstance(data, str):
        original = data
        redacted = redact_pii(data)
        if original != redacted:
            filtered_flag.append(True)
        return redacted
    return data

def sign_event(event_data: dict) -> dict:
    signed_data = dict(event_data)
    signed_data['_signed_at'] = time.time()
    
    # Generate HMAC-SHA256 signature
    data_to_sign = {k: v for k, v in signed_data.items() if not k.startswith('_signature')}
    canonical = json.dumps(data_to_sign, sort_keys=True, separators=(',', ':'))
    signature = hmac.new(
        settings.HMAC_SECRET.encode('utf-8'),
        canonical.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    signed_data['_signature'] = signature
    return signed_data

async def forward_to_backend(event_data: dict):
    try:
        async with httpx.AsyncClient() as client:
            url = f"{settings.BACKEND_URL.rstrip('/')}/api/v1/events/ingest"
            response = await client.post(url, json=event_data, timeout=10.0)
            if response.status_code in (200, 201, 202):
                metrics["events_forwarded"] += 1
            else:
                print(f"Failed to forward event, status {response.status_code}: {response.text}")
    except Exception as e:
        print(f"Error forwarding event: {e}")

@app.post("/collect")
async def collect_event(request: Request, background_tasks: BackgroundTasks):
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    metrics["events_collected"] += 1
    source = data.get("source_id", "unknown")
    
    # Log the RAW incoming payload
    raw_payload = data.get("payload", {})
    logger.info(f"{'='*60}")
    logger.info(f"📥 INCOMING EVENT from [{source}]")
    logger.info(f"   RAW payload: {json.dumps(raw_payload, default=str)[:300]}")
    
    # Filter PII
    filtered_flag = []
    filtered_data = filter_event_data(data, filtered_flag)
    
    if filtered_flag:
        metrics["events_filtered"] += 1
        redacted_payload = filtered_data.get("payload", {})
        logger.info(f"🔴 PII DETECTED & MASKED!")
        logger.info(f"   REDACTED payload: {json.dumps(redacted_payload, default=str)[:300]}")
        logger.info(f"   Redaction count: {len(filtered_flag)} field(s) modified")
    else:
        logger.info(f"🟢 No PII detected — payload is clean")
    
    # Sign event
    signed_data = sign_event(filtered_data)
    logger.info(f"🔐 HMAC-SHA256 signature: {signed_data.get('_signature', 'N/A')[:16]}...")
    
    # Forward to backend
    background_tasks.add_task(forward_to_backend, signed_data)
    logger.info(f"📤 Forwarding to backend: {settings.BACKEND_URL}")
    logger.info(f"{'='*60}")
    
    return {"status": "collected"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/status")
def status():
    uptime = time.time() - START_TIME
    return {
        "status": "ok",
        "uptime_seconds": round(uptime, 2),
        "events_collected": metrics["events_collected"],
        "events_forwarded": metrics["events_forwarded"],
        "events_filtered": metrics["events_filtered"]
    }

if __name__ == "__main__":
    uvicorn.run("gateway:app", host="0.0.0.0", port=settings.GATEWAY_PORT, reload=True)
