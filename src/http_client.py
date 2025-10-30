"""HTTP client utilities for API communication with retry logic and error handling."""

import asyncio
from typing import Any, Dict, Optional
import httpx
from temporalio import activity

from src.config import APIConfig


class APIClient:
    """HTTP client with retry logic and proper error handling for Temporal activities."""
    
    def __init__(self, config: APIConfig):
        """Initialize the API client with configuration."""
        self.config = config
        self.client = httpx.AsyncClient(
            timeout=config.timeout,
            headers={"Content-Type": "application/json"}
        )
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()
    
    async def _make_request_with_retry(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with retry logic."""
        last_exception = None
        
        for attempt in range(self.config.retries + 1):
            try:
                response = await self.client.request(method, url, **kwargs)
                response.raise_for_status()
                return response
                
            except httpx.HTTPStatusError as e:
                activity.logger.warning(
                    f"HTTP {e.response.status_code} error on attempt {attempt + 1}/{self.config.retries + 1}: {e}"
                )
                last_exception = e
                
                if 400 <= e.response.status_code < 500:
                    raise
                    
            except (httpx.ConnectError, httpx.TimeoutException, httpx.RequestError) as e:
                activity.logger.warning(
                    f"Network error on attempt {attempt + 1}/{self.config.retries + 1}: {e}"
                )
                last_exception = e
            
            if attempt < self.config.retries:
                wait_time = 2 ** attempt
                activity.logger.info(f"Retrying in {wait_time} seconds...")
                await asyncio.sleep(wait_time)
        
        activity.logger.error(f"All {self.config.retries + 1} attempts failed")
        raise last_exception
    
    async def post(self, url: str, json_data: Dict[str, Any]) -> Dict[str, Any]:
        """Make a POST request with JSON data."""
        full_url = f"{self.config.base_url}{url}"
        activity.logger.info(f"POST {full_url}")
        
        response = await self._make_request_with_retry(
            "POST", 
            full_url, 
            json=json_data
        )
        
        return response.json()
    
    async def get(self, url: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Make a GET request."""
        full_url = f"{self.config.base_url}{url}"
        activity.logger.info(f"GET {full_url}")
        
        response = await self._make_request_with_retry(
            "GET", 
            full_url, 
            params=params or {}
        )
        
        return response.json()
    
    async def put(self, url: str, json_data: Dict[str, Any]) -> Dict[str, Any]:
        """Make a PUT request with JSON data."""
        full_url = f"{self.config.base_url}{url}"
        activity.logger.info(f"PUT {full_url}")
        
        response = await self._make_request_with_retry(
            "PUT", 
            full_url, 
            json=json_data
        )
        
        return response.json()


async def check_api_health(config: APIConfig, service_name: str) -> bool:
    """Check if an API service is healthy."""
    try:
        async with APIClient(config) as client:
            health_data = await client.get("/health")
            activity.logger.info(f"{service_name} health check: {health_data['status']}")
            return health_data.get("status") == "healthy"
    except Exception as e:
        activity.logger.error(f"{service_name} health check failed: {e}")
        return False