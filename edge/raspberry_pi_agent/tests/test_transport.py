import pytest
import httpx
from unittest.mock import patch, MagicMock
from app.transport import TransportClient

@pytest.mark.asyncio
async def test_send_batch_success():
    client = TransportClient("http://backend", "token")
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        results = await client.send_batch([{"id": 1}, {"id": 2}])
        assert results == [True, True]

@pytest.mark.asyncio
async def test_send_batch_failure():
    client = TransportClient("http://backend", "token")
    
    mock_response = MagicMock()
    mock_response.status_code = 500
    
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        results = await client.send_batch([{"id": 1}])
        assert results == [False]

@pytest.mark.asyncio
async def test_send_batch_network_error():
    client = TransportClient("http://backend", "token")
    
    with patch("httpx.AsyncClient.post", side_effect=httpx.RequestError("Network error")):
        results = await client.send_batch([{"id": 1}])
        assert results == [False]
