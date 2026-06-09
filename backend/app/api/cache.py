# app/api/cache.py

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.cache import cache
from app.services.cached_trace_service import cached_trace_service, CacheWarmer
from app.core.auth import require_permissions
from app.core.logging import logger

router = APIRouter()

@router.get(
    "/stats",
    summary="Get cache statistics",
    description="Retrieve Redis cache statistics including memory usage and hit rates.",
    tags=["Cache"],
    responses={
        200: {"description": "Cache statistics retrieved successfully"},
        401: {"description": "Authentication required"},
        503: {"description": "Cache service unavailable"}
    }
)
async def get_cache_stats(
    current_user = Depends(require_permissions(["admin:cache"]))
):
    """Get cache statistics"""
    try:
        stats = await cache.get_stats()
        return stats
    except Exception as e:
        logger.error(f"Failed to get cache stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache service unavailable"
        )

@router.delete(
    "/trace/{trace_id}",
    summary="Invalidate trace cache",
    description="Remove a specific trace from cache. Use this after updating trace data.",
    tags=["Cache"],
    responses={
        200: {"description": "Trace cache invalidated"},
        401: {"description": "Authentication required"},
        404: {"description": "Trace not in cache"}
    }
)
async def invalidate_trace_cache(
    trace_id: str,
    current_user = Depends(require_permissions(["admin:cache"]))
):
    """Invalidate specific trace cache"""
    try:
        success = await cached_trace_service.invalidate_trace(trace_id)
        if success:
            return {"message": f"Cache invalidated for trace: {trace_id}"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trace not found in cache"
            )
    except Exception as e:
        logger.error(f"Failed to invalidate trace cache {trace_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to invalidate trace cache"
        )

@router.delete(
    "/traces",
    summary="Invalidate all trace list cache",
    description="Remove all trace list cache entries. Use this after bulk trace operations.",
    tags=["Cache"],
    responses={
        200: {"description": "Trace list cache invalidated"},
        401: {"description": "Authentication required"}
    }
)
async def invalidate_trace_list_cache(
    current_user = Depends(require_permissions(["admin:cache"]))
):
    """Invalidate trace list cache"""
    try:
        success = await cached_trace_service.invalidate_trace_list()
        return {"message": "Trace list cache invalidated"} if success else {"message": "No trace list cache to invalidate"}
    except Exception as e:
        logger.error(f"Failed to invalidate trace list cache: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to invalidate trace list cache"
        )

@router.delete(
    "/statistics",
    summary="Invalidate statistics cache",
    description="Remove statistics cache entries. Use this after trace data changes.",
    tags=["Cache"],
    responses={
        200: {"description": "Statistics cache invalidated"},
        401: {"description": "Authentication required"}
    }
)
async def invalidate_statistics_cache(
    current_user = Depends(require_permissions(["admin:cache"]))
):
    """Invalidate statistics cache"""
    try:
        success = await cached_trace_service.invalidate_trace_stats()
        return {"message": "Statistics cache invalidated"} if success else {"message": "No statistics cache to invalidate"}
    except Exception as e:
        logger.error(f"Failed to invalidate statistics cache: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to invalidate statistics cache"
        )

@router.delete(
    "/all",
    summary="Invalidate all trace cache",
    description="Remove all trace-related cache entries. Use this for full cache reset.",
    tags=["Cache"],
    responses={
        200: {"description": "All trace cache invalidated"},
        401: {"description": "Authentication required"}
    }
)
async def invalidate_all_trace_cache(
    current_user = Depends(require_permissions(["admin:cache"]))
):
    """Invalidate all trace cache"""
    try:
        count = await cached_trace_service.invalidate_all_trace_cache()
        return {"message": f"Invalidated {count} cache entries"}
    except Exception as e:
        logger.error(f"Failed to invalidate all trace cache: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to invalidate all trace cache"
        )

@router.post(
    "/warm/popular",
    summary="Warm popular traces cache",
    description="Pre-load cache with frequently accessed traces for better performance.",
    tags=["Cache"],
    responses={
        200: {"description": "Cache warming completed"},
        401: {"description": "Authentication required"}
    }
)
async def warm_popular_traces(
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["admin:cache"]))
):
    """Warm cache with popular traces"""
    try:
        warmed_count = await CacheWarmer.warm_popular_traces(db, limit)
        return {"message": f"Warmed cache for {warmed_count} traces"}
    except Exception as e:
        logger.error(f"Failed to warm popular traces: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to warm popular traces"
        )

@router.post(
    "/warm/statistics",
    summary="Warm statistics cache",
    description="Pre-load statistics cache for faster dashboard loading.",
    tags=["Cache"],
    responses={
        200: {"description": "Statistics cache warmed"},
        401: {"description": "Authentication required"}
    }
)
async def warm_statistics_cache(
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["admin:cache"]))
):
    """Warm statistics cache"""
    try:
        success = await CacheWarmer.warm_statistics_cache(db)
        return {"message": "Statistics cache warmed"} if success else {"message": "Failed to warm statistics cache"}
    except Exception as e:
        logger.error(f"Failed to warm statistics cache: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to warm statistics cache"
        )
