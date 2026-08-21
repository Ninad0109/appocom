import httpx
import asyncio
import logging

logger = logging.getLogger(__name__)

class TransportClient:
    def __init__(self, backend_url: str, api_token: str, verify_tls: bool = True, retry_interval: int = 5, max_backoff: int = 300):
        self.backend_url = backend_url.rstrip('/')
        self.api_token = api_token
        self.verify_tls = verify_tls
        self.retry_interval = retry_interval
        self.max_backoff = max_backoff
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }
        
    async def send_event(self, event: dict) -> bool:
        results = await self.send_batch([event])
        return results[0] if results else False
        
    async def send_batch(self, events: list[dict]) -> list[bool]:
        if not events:
            return []
            
        async with httpx.AsyncClient(verify=self.verify_tls) as client:
            try:
                response = await client.post(
                    f"{self.backend_url}/api/v1/events/ingest/batch",
                    json={"events": events},
                    headers=self.headers,
                    timeout=10.0
                )
                if response.status_code in (200, 201, 202):
                    return [True] * len(events)
                logger.error(f"Backend rejected batch: {response.status_code} {response.text}")
                return [False] * len(events)
            except httpx.RequestError as e:
                logger.error(f"Transport error: {str(e)}")
                return [False] * len(events)
                
    async def check_backend_health(self) -> bool:
        async with httpx.AsyncClient(verify=self.verify_tls) as client:
            try:
                response = await client.get(
                    f"{self.backend_url}/health",
                    timeout=5.0
                )
                return response.status_code == 200
            except httpx.RequestError:
                return False
