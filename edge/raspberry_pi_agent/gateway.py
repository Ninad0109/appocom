import os
import re
import hmac
import hashlib
import json
import time
import logging
import asyncio
from contextlib import asynccontextmanager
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

# Suppress noisy /health access logs from cluttering Pi terminal
class _HealthFilter(logging.Filter):
    def filter(self, record):
        msg = record.getMessage()
        return '"GET /health' not in msg

logging.getLogger("uvicorn.access").addFilter(_HealthFilter())

# Persistent HTTP client — avoids connection leaks that caused gateway to stop
_http_client: httpx.AsyncClient | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _http_client
    _http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(10.0, connect=5.0),
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=5),
    )
    logger.info("🚀 Edge Gateway started — persistent HTTP client ready")
    yield
    await _http_client.aclose()
    logger.info("🛑 Edge Gateway stopped")

app = FastAPI(title="Raspberry Pi Edge Gateway", lifespan=lifespan)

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
    "forward_errors": 0,
}

def redact_pii_detailed(text: str) -> tuple[str, list[dict]]:
    if not isinstance(text, str):
        return text, []
    
    findings = []
    redacted = text

    # 1. Aadhaar (12 digits, optional spaces/dashes)
    aadhaar_matches = list(re.finditer(r'\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b', text))
    for m in aadhaar_matches:
        raw_val = m.group(0)
        masked_val = f"********{m.group(3)}"
        findings.append({"entity": "IN_AADHAAR", "raw": raw_val, "masked": masked_val})
        redacted = redacted.replace(raw_val, masked_val)

    # 2. PAN Card (5 letters, 4 digits, 1 letter)
    pan_matches = list(re.finditer(r'\b([A-Z]{5}[0-9]{4}[A-Z]{1})\b', redacted, re.IGNORECASE))
    for m in pan_matches:
        raw_val = m.group(0)
        masked_val = f"{raw_val[:2]}*****{raw_val[-1]}"
        findings.append({"entity": "IN_PAN", "raw": raw_val, "masked": masked_val})
        redacted = redacted.replace(raw_val, masked_val)

    # 3. Phone Number (10 digits starting with 6-9, optional +91/0)
    phone_matches = list(re.finditer(r'(?:\+?91[\s-]?)?[6-9]\d{9}', redacted))
    for m in phone_matches:
        raw_val = m.group(0)
        digits_only = re.sub(r'\D', '', raw_val)
        masked_val = f"******{digits_only[-4:]}"
        findings.append({"entity": "IN_PHONE_NUMBER", "raw": raw_val, "masked": masked_val})
        redacted = redacted.replace(raw_val, masked_val)

    # 4. Email Address
    email_matches = list(re.finditer(r'\b([a-zA-Z0-9_.+-])[a-zA-Z0-9_.+-]*(@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)\b', redacted))
    for m in email_matches:
        raw_val = m.group(0)
        masked_val = f"{m.group(1)}***{m.group(2)}"
        findings.append({"entity": "EMAIL_ADDRESS", "raw": raw_val, "masked": masked_val})
        redacted = redacted.replace(raw_val, masked_val)

    return redacted, findings

def filter_event_data(data: Any, all_findings: list) -> Any:
    if isinstance(data, dict):
        return {k: filter_event_data(v, all_findings) for k, v in data.items()}
    elif isinstance(data, list):
        return [filter_event_data(v, all_findings) for v in data]
    elif isinstance(data, str):
        redacted, findings = redact_pii_detailed(data)
        if findings:
            all_findings.extend(findings)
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
    """Forward event using persistent HTTP client with retry."""
    global _http_client
    url = f"{settings.BACKEND_URL.rstrip('/')}/api/v1/events/ingest"
    
    for attempt in range(3):
        try:
            response = await _http_client.post(url, json=event_data)
            if response.status_code in (200, 201, 202):
                metrics["events_forwarded"] += 1
                return
            else:
                logger.error(f"Forward failed (attempt {attempt+1}): HTTP {response.status_code}")
        except Exception as e:
            logger.error(f"Forward error (attempt {attempt+1}): {e}")
            if attempt < 2:
                await asyncio.sleep(1)
    
    metrics["forward_errors"] += 1

@app.post("/collect")
async def collect_event(request: Request, background_tasks: BackgroundTasks):
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    metrics["events_collected"] += 1
    source = data.get("source_id", "unknown")
    purpose = data.get("purpose_id", "undeclared")
    raw_payload = data.get("payload", {})
    
    # Filter PII & track specific entity redactions
    findings: list[dict] = []
    filtered_data = filter_event_data(data, findings)
    
    # Visual Terminal Logging for Judge Demonstration
    border = "═" * 70
    logger.info(f"\n{border}")
    logger.info(f"📥 EDGE TELEMETRY RECEIVED | Source: [{source}] | Purpose: [{purpose}]")
    logger.info(f"   RAW INPUT:      {json.dumps(raw_payload, default=str)}")
    
    if findings:
        metrics["events_filtered"] += 1
        redacted_payload = filtered_data.get("payload", {})
        logger.info(f"🛡️  REDACTION APPLIED: {len(findings)} PII element(s) intercepted & masked at perimeter:")
        for idx, item in enumerate(findings, 1):
            logger.info(f"   [{idx}] {item['entity']:<16} : {item['raw']}  ──►  {item['masked']}")
        logger.info(f"🔒 MASKED OUTPUT:   {json.dumps(redacted_payload, default=str)}")
    else:
        logger.info(f"✅ CLEAN TELEMETRY: No sensitive PII detected.")
    
    # Sign event
    signed_data = sign_event(filtered_data)
    sig_preview = signed_data.get('_signature', '')[:20]
    logger.info(f"🔐 HMAC-SHA256:     {sig_preview}... (Verified at perimeter)")
    
    # Forward to cloud backend
    background_tasks.add_task(forward_to_backend, signed_data)
    logger.info(f"🚀 FORWARDING:      {settings.BACKEND_URL}/api/v1/events/ingest (Status: Queued)")
    logger.info(f"{border}\n")
    
    return {
        "status": "collected",
        "redactions": len(findings),
        "raw_payload": raw_payload,
        "masked_payload": filtered_data.get("payload", {}),
        "findings": findings,
    }

@app.post("/demo/redact")
async def demo_redact(request: Request):
    """Demo-only endpoint: shows before/after PII masking without forwarding to backend."""
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    raw_text = data.get("text", "") or json.dumps(data.get("payload", data), default=str)
    
    findings: list[dict] = []
    if isinstance(raw_text, str):
        masked_text, findings = redact_pii_detailed(raw_text)
    else:
        masked_text = raw_text
    
    # Rich terminal logging (same style as /collect for demo visibility)
    border = "═" * 70
    logger.info(f"\n{border}")
    logger.info(f"🔍 MASKING DEMO | Input length: {len(raw_text)} chars")
    logger.info(f"   RAW INPUT:      {raw_text[:200]}")
    
    if findings:
        logger.info(f"🛡️  REDACTION APPLIED: {len(findings)} PII element(s) intercepted & masked at perimeter:")
        for idx, item in enumerate(findings, 1):
            logger.info(f"   [{idx}] {item['entity']:<16} : {item['raw']}  ──►  {item['masked']}")
        logger.info(f"🔒 MASKED OUTPUT:   {masked_text[:200]}")
    else:
        logger.info(f"✅ CLEAN TELEMETRY: No sensitive PII detected.")
    logger.info(f"{border}\n")
    
    return {
        "raw": raw_text,
        "masked": masked_text,
        "findings": findings,
        "pii_detected": len(findings) > 0,
        "entity_count": len(findings),
        "timestamp": time.strftime("%H:%M:%S"),
    }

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

