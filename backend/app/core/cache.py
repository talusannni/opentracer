# app/core/cache.py

import json
import pickle
import os
from typing import Any, Optional, Union
from app.core.config import settings
from app.core.logging import logger

class SimpleCache:
    """Simple in-memory cache implementation for CortexTrace"""
    
    def __init__(self):
        self.cache_data = {}
        self.cache_times = {}
        self.enabled = os.getenv("REDIS_ENABLED", "false").lower() == "true"
    
    async def connect(self):
        """Initialize cache connection"""
        if self.enabled:
            logger.info("Redis caching requested but using in-memory fallback")
        else:
            logger.info("In-memory caching enabled")
    
    async def disconnect(self):
        """Close cache connection"""
        logger.info("In-memory cache disconnected")
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        import time
        
        if key not in self.cache_data:
            return None
        
        # Check TTL
        if key in self.cache_times:
            if time.time() > self.cache_times[key]:
                del self.cache_data[key]
                del self.cache_times[key]
                return None
        
        return self.cache_data[key]
    
    async def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set value in cache with TTL"""
        import time
        
        try:
            self.cache_data[key] = value
            self.cache_times[key] = time.time() + ttl
            return True
            
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            if key in self.cache_data:
                del self.cache_data[key]
            if key in self.cache_times:
                del self.cache_times[key]
            return True
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {str(e)}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        return key in self.cache_data
    
    async def clear_pattern(self, pattern: str) -> int:
        """Clear keys matching pattern"""
        import re
        try:
            keys_to_delete = []
            regex_pattern = pattern.replace("*", ".*")
            for key in self.cache_data.keys():
                if re.match(regex_pattern, key):
                    keys_to_delete.append(key)
            
            for key in keys_to_delete:
                if key in self.cache_data:
                    del self.cache_data[key]
                if key in self.cache_times:
                    del self.cache_times[key]
            
            return len(keys_to_delete)
        except Exception as e:
            logger.error(f"Cache clear pattern error for {pattern}: {str(e)}")
            return 0
    
    async def get_stats(self) -> dict:
        """Get cache statistics"""
        return {
            "status": "connected",
            "type": "in-memory",
            "keys": len(self.cache_data),
            "memory_usage": "N/A"
        }

# Global cache instance
cache = SimpleCache()

class CacheKeys:
    """Cache key constants"""
    
    # Trace cache keys
    TRACE = "trace:{trace_id}"
    TRACE_LIST = "trace_list:{params_hash}"
    TRACE_STATS = "trace_stats"
    
    # User cache keys
    USER = "user:{user_id}"
    USER_SESSIONS = "user_sessions:{user_id}"
    
    # API cache keys
    API_RESPONSE = "api_response:{endpoint}:{params_hash}"
    
    @staticmethod
    def trace_key(trace_id: str) -> str:
        """Generate trace cache key"""
        return f"trace:{trace_id}"
    
    @staticmethod
    def trace_list_key(params: dict) -> str:
        """Generate trace list cache key"""
        import hashlib
        params_str = json.dumps(params, sort_keys=True)
        params_hash = hashlib.md5(params_str.encode()).hexdigest()
        return f"trace_list:{params_hash}"
    
    @staticmethod
    def user_key(user_id: str) -> str:
        """Generate user cache key"""
        return f"user:{user_id}"
    
    @staticmethod
    def api_response_key(endpoint: str, params: dict) -> str:
        """Generate API response cache key"""
        import hashlib
        params_str = json.dumps(params, sort_keys=True)
        params_hash = hashlib.md5(params_str.encode()).hexdigest()
        return f"api_response:{endpoint}:{params_hash}"
