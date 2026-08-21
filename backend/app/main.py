"""DPDP Privacy Sentinel - FastAPI Application"""

import asyncio
from contextlib import asynccontextmanager

import orjson
import redis.asyncio as aioredis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.config import settings
from app.api.routes import events, incidents, rules, dashboard, remediation
try:
    from app.api.routes import ai as ai_routes
    _AI_AVAILABLE = True
except ImportError:
    _AI_AVAILABLE = False
try:
    from app.api.routes import security as security_routes
    _SECURITY_AVAILABLE = True
except ImportError:
    _SECURITY_AVAILABLE = False
from app.api.websocket import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""
    # Startup: connect to Redis
    app.state.redis = aioredis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
    )

    # Create Redis consumer group if not exists
    try:
        await app.state.redis.xgroup_create(
            name=settings.REDIS_STREAM_KEY,
            groupname=settings.REDIS_CONSUMER_GROUP,
            id="0",
            mkstream=True,
        )
    except aioredis.ResponseError as e:
        if "BUSYGROUP" not in str(e):
            raise

    # Start the background stream consumer
    from app.workers.stream_consumer import start_consumer
    app.state.consumer_task = asyncio.create_task(
        start_consumer(app.state.redis)
    )

    yield

    # Shutdown: cleanup
    app.state.consumer_task.cancel()
    try:
        await app.state.consumer_task
    except asyncio.CancelledError:
        pass
    await app.state.redis.aclose()


app = FastAPI(
    title="DPDP Privacy Sentinel",
    description="Real-time DPDP compliance monitoring for APIs, logs, and data stores",
    version="0.1.0",
    lifespan=lifespan,
    default_response_class=ORJSONResponse,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
from app.api.routes import gateway as gateway_routes

app.include_router(events.router, prefix=settings.API_PREFIX, tags=["Events"])
app.include_router(incidents.router, prefix=settings.API_PREFIX, tags=["Incidents"])
app.include_router(rules.router, prefix=settings.API_PREFIX, tags=["Rules"])
app.include_router(dashboard.router, prefix=settings.API_PREFIX, tags=["Dashboard"])
app.include_router(remediation.router, prefix=settings.API_PREFIX, tags=["Remediation"])
app.include_router(gateway_routes.router, prefix=settings.API_PREFIX, tags=["Gateway"])
if _AI_AVAILABLE:
    app.include_router(ai_routes.router, prefix=settings.API_PREFIX, tags=["AI"])
if _SECURITY_AVAILABLE:
    app.include_router(security_routes.router, prefix=settings.API_PREFIX, tags=["Security"])
app.include_router(ws_router, tags=["WebSocket"])


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "dpdp-privacy-sentinel"}
