import os
import httpx
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/gateway")

EDGE_GATEWAY_URL = os.getenv("EDGE_GATEWAY_URL", "http://localhost:8080")

@router.get("/status")
async def get_gateway_status():
    try:
        async with httpx.AsyncClient() as client:
            url = f"{EDGE_GATEWAY_URL.rstrip('/')}/status"
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(status_code=response.status_code, detail="Gateway returned an error")
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Failed to connect to edge gateway: {str(e)}")
