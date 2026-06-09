# app/api/search.py

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
import time

from app.db.database import get_db
from app.schemas.search import SearchQuery, SearchResult, SavedFilterCreate, SavedFilterUpdate, SavedFilter
from app.services.search_service import SearchService
from app.core.auth import require_permissions
from app.core.logging import logger
from app.models.trace import TraceEvent

router = APIRouter()


@router.post(
    "/search",
    response_model=SearchResult,
    summary="Advanced search with complex queries",
    description="Search trace events using complex queries with multiple conditions and operators.",
    tags=["Search"],
    responses={
        200: {"description": "Search completed successfully"},
        400: {"description": "Invalid search query"},
        401: {"description": "Authentication required"}
    }
)
async def advanced_search(
    query: SearchQuery,
    trace_id: Optional[str] = Query(None, description="Limit search to specific trace"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=1000, description="Page size"),
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["read:traces"]))
):
    """Advanced search with complex queries"""
    start_time = time.time()
    
    try:
        # Build base query with user ownership enforcement
        db_query = db.query(TraceEvent).filter(TraceEvent.user_id == current_user.id)
        
        if trace_id:
            db_query = db_query.filter(TraceEvent.trace_id == trace_id)
        
        # Apply search query
        db_query = SearchService.build_search_query(query, db_query)
        
        # Get total count
        total = db_query.count()
        
        # Apply pagination
        offset = (page - 1) * size
        events = db_query.offset(offset).limit(size).all()
        
        # Convert to dict
        events_data = [
            {
                "trace_id": event.trace_id,
                "span_id": event.span_id,
                "type": event.type,
                "name": event.name,
                "status": event.status,
                "parent_span_id": event.parent_span_id,
                "input": event.input,
                "output": event.output,
                "extra": event.extra,
                "timestamp": event.timestamp.isoformat() if event.timestamp else None,
            }
            for event in events
        ]
        
        search_time = (time.time() - start_time) * 1000
        
        return SearchResult(
            events=events_data,
            total=total,
            page=page,
            size=size,
            has_more=offset + size < total,
            search_time_ms=search_time
        )
        
    except Exception as e:
        logger.error(f"Search failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Search failed: {str(e)}"
        )


@router.get(
    "/search/fulltext",
    response_model=SearchResult,
    summary="Full-text search",
    description="Search across all text fields in trace events.",
    tags=["Search"],
    responses={
        200: {"description": "Search completed successfully"},
        401: {"description": "Authentication required"}
    }
)
async def full_text_search(
    q: str = Query(..., min_length=1, description="Search term"),
    trace_id: Optional[str] = Query(None, description="Limit search to specific trace"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=1000, description="Page size"),
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["read:traces"]))
):
    """Full-text search across trace events"""
    start_time = time.time()
    
    try:
        events = SearchService.full_text_search(db, q, trace_id, current_user.id)
        
        # Apply pagination
        total = len(events)
        offset = (page - 1) * size
        paginated_events = events[offset:offset + size]
        
        # Convert to dict
        events_data = [
            {
                "trace_id": event.trace_id,
                "span_id": event.span_id,
                "type": event.type,
                "name": event.name,
                "status": event.status,
                "parent_span_id": event.parent_span_id,
                "input": event.input,
                "output": event.output,
                "extra": event.extra,
                "timestamp": event.timestamp.isoformat() if event.timestamp else None,
            }
            for event in paginated_events
        ]
        
        search_time = (time.time() - start_time) * 1000
        
        return SearchResult(
            events=events_data,
            total=total,
            page=page,
            size=size,
            has_more=offset + size < total,
            search_time_ms=search_time
        )
        
    except Exception as e:
        logger.error(f"Full-text search failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )


@router.post(
    "/filters",
    response_model=SavedFilter,
    status_code=status.HTTP_201_CREATED,
    summary="Create saved filter",
    description="Save a search query for later use.",
    tags=["Filters"],
    responses={
        201: {"description": "Filter created successfully"},
        400: {"description": "Invalid filter data"},
        401: {"description": "Authentication required"}
    }
)
async def create_saved_filter(
    filter_data: SavedFilterCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["write:filters"]))
):
    """Create a new saved filter"""
    try:
        saved_filter = SearchService.create_saved_filter(db, filter_data, current_user.id)
        return SavedFilter(
            id=saved_filter.id,
            name=saved_filter.name,
            description=saved_filter.description,
            query=SearchQuery.parse_raw(saved_filter.query_json),
            user_id=saved_filter.user_id,
            is_public=saved_filter.is_public,
            created_at=saved_filter.created_at,
            updated_at=saved_filter.updated_at
        )
    except Exception as e:
        logger.error(f"Failed to create saved filter: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create filter: {str(e)}"
        )


@router.get(
    "/filters",
    summary="List saved filters",
    description="Get all saved filters for the current user.",
    tags=["Filters"],
    responses={
        200: {"description": "Filters retrieved successfully"},
        401: {"description": "Authentication required"}
    }
)
async def list_saved_filters(
    include_public: bool = Query(True, description="Include public filters"),
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["read:filters"]))
):
    """List saved filters"""
    try:
        filters = SearchService.get_saved_filters(db, current_user.id, include_public)
        return [
            SavedFilter(
                id=f.id,
                name=f.name,
                description=f.description,
                query=SearchQuery.parse_raw(f.query_json),
                user_id=f.user_id,
                is_public=f.is_public,
                created_at=f.created_at,
                updated_at=f.updated_at
            )
            for f in filters
        ]
    except Exception as e:
        logger.error(f"Failed to list saved filters: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve filters: {str(e)}"
        )


@router.get(
    "/filters/{filter_id}",
    response_model=SavedFilter,
    summary="Get saved filter",
    description="Get a specific saved filter by ID.",
    tags=["Filters"],
    responses={
        200: {"description": "Filter retrieved successfully"},
        404: {"description": "Filter not found"},
        401: {"description": "Authentication required"}
    }
)
async def get_saved_filter(
    filter_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["read:filters"]))
):
    """Get a specific saved filter"""
    try:
        saved_filter = SearchService.get_saved_filter(db, filter_id, current_user.id)
        if not saved_filter:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Filter not found"
            )
        
        return SavedFilter(
            id=saved_filter.id,
            name=saved_filter.name,
            description=saved_filter.description,
            query=SearchQuery.parse_raw(saved_filter.query_json),
            user_id=saved_filter.user_id,
            is_public=saved_filter.is_public,
            created_at=saved_filter.created_at,
            updated_at=saved_filter.updated_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get saved filter: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve filter: {str(e)}"
        )


@router.put(
    "/filters/{filter_id}",
    response_model=SavedFilter,
    summary="Update saved filter",
    description="Update an existing saved filter.",
    tags=["Filters"],
    responses={
        200: {"description": "Filter updated successfully"},
        404: {"description": "Filter not found"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"}
    }
)
async def update_saved_filter(
    filter_id: str,
    filter_data: SavedFilterUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["write:filters"]))
):
    """Update a saved filter"""
    try:
        saved_filter = SearchService.update_saved_filter(db, filter_id, filter_data, current_user.id)
        if not saved_filter:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Filter not found"
            )
        
        return SavedFilter(
            id=saved_filter.id,
            name=saved_filter.name,
            description=saved_filter.description,
            query=SearchQuery.parse_raw(saved_filter.query_json),
            user_id=saved_filter.user_id,
            is_public=saved_filter.is_public,
            created_at=saved_filter.created_at,
            updated_at=saved_filter.updated_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update saved filter: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update filter: {str(e)}"
        )


@router.delete(
    "/filters/{filter_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete saved filter",
    description="Delete a saved filter.",
    tags=["Filters"],
    responses={
        204: {"description": "Filter deleted successfully"},
        404: {"description": "Filter not found"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"}
    }
)
async def delete_saved_filter(
    filter_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["write:filters"]))
):
    """Delete a saved filter"""
    try:
        success = SearchService.delete_saved_filter(db, filter_id, current_user.id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Filter not found"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete saved filter: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete filter: {str(e)}"
        )
