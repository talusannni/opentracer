"""HTTP client for communicating with CortexTrace API"""

import asyncio
import httpx
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class CortexTraceClient:
    """HTTP client for CortexTrace API"""
    
    def __init__(
        self,
        api_url: str = "http://localhost:8000/api/v1",
        api_key: Optional[str] = None,
        timeout: float = 30.0,
        async_mode: bool = False,
    ):
        """
        Initialize CortexTrace client
        
        Args:
            api_url: Base URL for CortexTrace API
            api_key: API key for authentication (optional)
            timeout: Request timeout in seconds
            async_mode: Use async HTTP client
        """
        self.api_url = api_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.async_mode = async_mode
        self.sync_client: Optional[httpx.Client] = None
        self.async_client: Optional[httpx.AsyncClient] = None
        
        if not async_mode:
            self._init_sync_client()
    
    def _init_sync_client(self):
        """Initialize synchronous HTTP client"""
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        self.sync_client = httpx.Client(
            base_url=self.api_url,
            headers=headers,
            timeout=self.timeout,
        )
    
    async def _init_async_client(self):
        """Initialize asynchronous HTTP client"""
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        self.async_client = httpx.AsyncClient(
            base_url=self.api_url,
            headers=headers,
            timeout=self.timeout,
        )
    
    def submit_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Submit a trace event (synchronous)"""
        if not self.sync_client:
            self._init_sync_client()
        
        try:
            response = self.sync_client.post("/trace", json=event_data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to submit trace event: {e}")
            raise
    
    async def submit_event_async(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Submit a trace event (asynchronous)"""
        if not self.async_client:
            await self._init_async_client()
        
        try:
            response = await self.async_client.post("/trace", json=event_data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to submit trace event: {e}")
            raise
    
    def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """Get trace by ID (synchronous)"""
        if not self.sync_client:
            self._init_sync_client()
        
        try:
            response = self.sync_client.get(f"/trace/{trace_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to get trace: {e}")
            raise
    
    async def get_trace_async(self, trace_id: str) -> Dict[str, Any]:
        """Get trace by ID (asynchronous)"""
        if not self.async_client:
            await self._init_async_client()
        
        try:
            response = await self.async_client.get(f"/trace/{trace_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to get trace: {e}")
            raise
    
    def close(self):
        """Close HTTP client connections"""
        if self.sync_client:
            self.sync_client.close()
    
    async def aclose(self):
        """Close async HTTP client connections"""
        if self.async_client:
            await self.async_client.aclose()
