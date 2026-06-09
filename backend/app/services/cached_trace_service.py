# app/services/cached_trace_service.py

import json
import hashlib
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.services.trace_service import get_trace_async, get_traces_paginated, get_trace_statistics
from app.core.cache import cache, CacheKeys
from app.core.logging import logger
from app.schemas.trace import TraceQueryParams

class CachedTraceService:
    """Trace service with Redis caching"""
    
    @staticmethod
    async def get_cached_trace(db: Session, trace_id: str) -> Optional[List[Dict]]:
        """Get trace with caching"""
        cache_key = CacheKeys.trace_key(trace_id)
        
        # Try cache first
        cached_result = await cache.get(cache_key)
        if cached_result is not None:
            logger.debug(f"Cache hit for trace: {trace_id}")
            return cached_result
        
        # Cache miss - get from database
        try:
            trace_events = await get_trace_async(db, trace_id)
            
            # Convert to dict for caching
            trace_dicts = []
            for event in trace_events:
                trace_dict = {
                    "id": event.id,
                    "trace_id": event.trace_id,
                    "span_id": event.span_id,
                    "parent_span_id": event.parent_span_id,
                    "type": event.type,
                    "name": event.name,
                    "status": event.status,
                    "input": event.input,
                    "output": event.output,
                    "extra": event.extra,
                    "timestamp": event.timestamp.isoformat() if event.timestamp else None
                }
                trace_dicts.append(trace_dict)
            
            # Cache for 1 hour
            await cache.set(cache_key, trace_dicts, ttl=3600)
            logger.debug(f"Cached trace: {trace_id}")
            
            return trace_dicts
            
        except Exception as e:
            logger.error(f"Error getting cached trace {trace_id}: {str(e)}")
            return None
    
    @staticmethod
    async def get_cached_traces_paginated(
        db: Session, 
        skip: int = 0, 
        limit: int = 100, 
        params: Optional[TraceQueryParams] = None
    ) -> Dict[str, Any]:
        """Get paginated traces with caching"""
        # Create cache key from parameters
        cache_params = {
            "skip": skip,
            "limit": limit,
            "trace_id": params.trace_id if params else None,
            "span_id": params.span_id if params else None,
            "type": params.type if params else None,
            "status": params.status if params else None,
            "start_date": params.start_date.isoformat() if params and params.start_date else None,
            "end_date": params.end_date.isoformat() if params and params.end_date else None
        }
        
        cache_key = CacheKeys.trace_list_key(cache_params)
        
        # Try cache first
        cached_result = await cache.get(cache_key)
        if cached_result is not None:
            logger.debug("Cache hit for trace list")
            return cached_result
        
        # Cache miss - get from database
        try:
            result = await get_traces_paginated(db, skip=skip, limit=limit, params=params)
            
            # Cache for 15 minutes (shorter for list data)
            await cache.set(cache_key, result, ttl=900)
            logger.debug("Cached trace list")
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting cached trace list: {str(e)}")
            return {"traces": [], "total": 0, "skip": skip, "limit": limit, "has_more": False}
    
    @staticmethod
    async def get_cached_trace_statistics(db: Session) -> Dict[str, Any]:
        """Get trace statistics with caching"""
        cache_key = CacheKeys.TRACE_STATS
        
        # Try cache first
        cached_result = await cache.get(cache_key)
        if cached_result is not None:
            logger.debug("Cache hit for trace statistics")
            return cached_result
        
        # Cache miss - get from database
        try:
            stats = await get_trace_statistics(db)
            
            # Cache for 5 minutes (statistics change frequently)
            await cache.set(cache_key, stats, ttl=300)
            logger.debug("Cached trace statistics")
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting cached trace statistics: {str(e)}")
            return {"total_traces": 0, "total_events": 0, "success_rate": 0}
    
    @staticmethod
    async def invalidate_trace(trace_id: str) -> bool:
        """Invalidate trace cache"""
        cache_key = CacheKeys.trace_key(trace_id)
        return await cache.delete(cache_key)
    
    @staticmethod
    async def invalidate_trace_list() -> bool:
        """Invalidate all trace list cache"""
        return await cache.clear_pattern("trace_list:*")
    
    @staticmethod
    async def invalidate_trace_stats() -> bool:
        """Invalidate trace statistics cache"""
        cache_key = CacheKeys.TRACE_STATS
        return await cache.delete(cache_key)
    
    @staticmethod
    async def invalidate_all_trace_cache() -> int:
        """Invalidate all trace-related cache"""
        patterns = ["trace:*", "trace_list:*", "trace_stats"]
        total_cleared = 0
        
        for pattern in patterns:
            total_cleared += await cache.clear_pattern(pattern)
        
        logger.info(f"Invalidated {total_cleared} trace cache entries")
        return total_cleared

class CacheWarmer:
    """Cache warming service for frequently accessed data"""
    
    @staticmethod
    async def warm_trace_cache(db: Session, trace_ids: List[str]) -> int:
        """Warm cache for specific traces"""
        warmed_count = 0
        
        for trace_id in trace_ids:
            try:
                await CachedTraceService.get_cached_trace(db, trace_id)
                warmed_count += 1
            except Exception as e:
                logger.error(f"Error warming cache for trace {trace_id}: {str(e)}")
        
        logger.info(f"Warmed cache for {warmed_count} traces")
        return warmed_count
    
    @staticmethod
    async def warm_popular_traces(db: Session, limit: int = 100) -> int:
        """Warm cache for most popular traces"""
        try:
            # Get recent traces (simplified popularity metric)
            recent_result = await get_traces_paginated(db, skip=0, limit=limit)
            trace_ids = [trace["trace_id"] for trace in recent_result["traces"]]
            
            return await CacheWarmer.warm_trace_cache(db, trace_ids)
            
        except Exception as e:
            logger.error(f"Error warming popular traces: {str(e)}")
            return 0
    
    @staticmethod
    async def warm_statistics_cache(db: Session) -> bool:
        """Warm statistics cache"""
        try:
            await CachedTraceService.get_cached_trace_statistics(db)
            logger.info("Warmed statistics cache")
            return True
        except Exception as e:
            logger.error(f"Error warming statistics cache: {str(e)}")
            return False

# Export the main service
cached_trace_service = CachedTraceService()
