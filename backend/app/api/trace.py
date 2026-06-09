# app/api/trace.py

from fastapi import APIRouter, Depends, Query, HTTPException, status, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime

from app.db.database import get_async_db, get_db
from app.schemas.trace import (
    TraceEventCreate, 
    TraceEventResponse, 
    TraceListResponse, 
    TraceQueryParams,
    TraceEventType,
    TraceEventStatus
)
from app.services.trace_service import get_trace_async, get_traces_paginated, get_trace_statistics, delete_trace_async, create_trace_event
from app.services.cached_trace_service import cached_trace_service
from app.core.auth import get_current_user, require_permissions
from app.core.exceptions import TraceNotFoundException
from app.core.logging import logger
from app.core.rate_limiting import limiter, get_rate_limit
from fastapi.templating import Jinja2Templates
from fastapi import Request

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.post(
    "/trace",
    response_model=TraceEventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new trace event",
    description="Receive trace event from any application (SDK or HTTP). This endpoint allows you to submit individual trace events that will be stored and can be retrieved later for analysis.",
    tags=["Traces"],
    responses={
        201: {"description": "Trace event created successfully"},
        400: {"description": "Invalid input data"},
        401: {"description": "Authentication required"},
        422: {"description": "Validation error"}
    }
)
@limiter.limit(get_rate_limit("trace_api"))
def ingest_trace(
    request: Request,
    event: TraceEventCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["write:traces"]))
):
    """
    Create a new trace event.
    
    - **trace_id**: Unique identifier for the trace workflow
    - **span_id**: Unique identifier for this specific span
    - **type**: Type of event (llm_call, tool_call, side_effect)
    - **name**: Human-readable name for the event
    - **status**: Status of the event (success, error, pending, timeout)
    - **input**: Input data for the event
    - **output**: Output data from the event
    - **extra**: Additional metadata
    """
    try:
        db_event = create_trace_event(db, event, current_user.id)
        return TraceEventResponse.from_orm(db_event)
    except Exception as e:
        logger.error(f"Failed to create trace event: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create trace event"
        )


@router.get(
    "/trace/{trace_id}",
    response_model=list[TraceEventResponse],
    summary="Get trace by ID",
    description="Retrieve all events for a specific trace ID. This returns the complete workflow trace ordered by timestamp.",
    tags=["Traces"],
    responses={
        200: {"description": "Trace retrieved successfully"},
        404: {"description": "Trace not found"},
        401: {"description": "Authentication required"}
    }
)
def fetch_trace(
    trace_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["read:traces"]))
):
    """
    Get full trace by ID (used for replay/visualization).
    
    - **trace_id**: The unique identifier of the trace to retrieve
    """
    try:
        from app.services.trace_service import get_trace
        events = get_trace(db, trace_id, current_user.id)
        if events:
            return [TraceEventResponse.from_orm(event) for event in events]
        else:
            raise TraceNotFoundException(f"Trace {trace_id} not found")
    except TraceNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trace {trace_id} not found"
        )
    except Exception as e:
        logger.error(f"Failed to retrieve trace {trace_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve trace"
        )


@router.get(
    "/traces",
    response_model=TraceListResponse,
    summary="List traces with pagination",
    description="Retrieve a paginated list of trace events with optional filtering. Supports filtering by trace_id, span_id, type, status, and date ranges.",
    tags=["Traces"],
    responses={
        200: {"description": "Traces retrieved successfully"},
        422: {"description": "Validation error"}
    }
)
async def list_traces(
    trace_id: Optional[str] = Query(None, description="Filter by trace ID"),
    span_id: Optional[str] = Query(None, description="Filter by span ID"),
    type: Optional[TraceEventType] = Query(None, description="Filter by event type"),
    status: Optional[TraceEventStatus] = Query(None, description="Filter by status"),
    start_date: Optional[datetime] = Query(None, description="Filter by start date"),
    end_date: Optional[datetime] = Query(None, description="Filter by end date"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=1000, description="Page size"),
    min_cost: Optional[float] = Query(None, ge=0.0, description="Filter events by minimum estimated cost"),
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_permissions(["read:traces"]))
):
    """
    List traces with pagination and filtering.
    
    - **trace_id**: Filter by specific trace ID
    - **span_id**: Filter by specific span ID
    - **type**: Filter by event type (llm_call, tool_call, side_effect)
    - **status**: Filter by status (success, error, pending, timeout)
    - **start_date**: Filter events from this date onwards
    - **end_date**: Filter events up to this date
    - **page**: Page number for pagination
    - **size**: Number of items per page
    """
    try:
        params = TraceQueryParams(
            trace_id=trace_id,
            span_id=span_id,
            type=type,
            status=status,
            start_date=start_date,
            end_date=end_date,
            min_cost=min_cost,
            page=page,
            size=size
        )
        
        events, total = await get_traces_paginated(db, current_user.id, params)
        skip = (page - 1) * size
        return TraceListResponse(
            traces=[TraceEventResponse.from_orm(event) for event in events],
            total=total,
            skip=skip,
            limit=size,
            has_more=skip + len(events) < total
        )
    except Exception as e:
        logger.error(f"Failed to list traces: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve traces"
        )


@router.delete(
    "/trace/{trace_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete trace",
    description="Delete a trace and all its associated events. This action cannot be undone.",
    tags=["Traces"],
    responses={
        204: {"description": "Trace deleted successfully"},
        404: {"description": "Trace not found"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"}
    }
)
async def delete_trace(
    trace_id: str,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_permissions(["delete:traces"]))
):
    """
    Delete a trace and all its events.
    
    - **trace_id**: The unique identifier of the trace to delete
    """
    try:
        await delete_trace_async(db, trace_id, current_user.id)
    except TraceNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trace {trace_id} not found"
        )
    except Exception as e:
        logger.error(f"Failed to delete trace {trace_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete trace"
        )


@router.get(
    "/statistics",
    summary="Get trace statistics",
    description="Retrieve statistics about traces including counts by type and status. Useful for monitoring and analytics.",
    tags=["Statistics"],
    responses={
        200: {"description": "Statistics retrieved successfully"}
    }
)
async def get_statistics(
    trace_id: Optional[str] = Query(None, description="Filter statistics by trace ID"),
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_permissions(["read:traces"]))
):
    """
    Get trace statistics.
    
    - **trace_id**: Optional trace ID to filter statistics
    """
    try:
        stats = await get_trace_statistics(db, current_user.id, trace_id)
        return stats
    except Exception as e:
        logger.error(f"Failed to get statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve statistics"
        )


@router.get(
    "/ui/{trace_id}",
    response_class=HTMLResponse,
    summary="View trace UI",
    description="Render an HTML interface to visualize and interact with trace data.",
    tags=["UI"],
    responses={
        200: {"description": "UI rendered successfully"},
        404: {"description": "Trace not found"}
    }
)
async def trace_ui(
    request: Request,
    trace_id: str,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_permissions(["read:traces"]))
):
    """
    Render the trace visualization UI.
    
    - **trace_id**: The unique identifier of the trace to visualize
    """
    try:
        # Verify trace exists and user has access
        await get_trace_async(db, trace_id, current_user.id)
        return templates.TemplateResponse(
            "trace_ui.html", 
            {"request": request, "trace_id": trace_id}
        )
    except TraceNotFoundException:
        return HTMLResponse(
            content="<h1>Trace Not Found</h1><p>The requested trace could not be found.</p>",
            status_code=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Failed to render trace UI: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load trace visualization.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@router.get(
    "/dashboard",
    response_class=HTMLResponse,
    summary="View dashboard",
    description="Render the main dashboard with trace overview and statistics.",
    tags=["UI"],
    responses={
        200: {"description": "Dashboard rendered successfully"}
    }
)
async def dashboard(request: Request):
    """
    Render the main dashboard.
    """
    try:
        return templates.TemplateResponse(
            "dashboard.html", 
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Failed to render dashboard: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load dashboard.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@router.get(
    "/ui/create-trace",
    response_class=HTMLResponse,
    summary="Create trace UI",
    description="Render an HTML interface to create new trace events.",
    tags=["UI"],
    responses={
        200: {"description": "Create trace UI rendered successfully"}
    }
)
async def create_trace_ui(request: Request):
    """
    Render the trace creation UI.
    """
    try:
        return templates.TemplateResponse(
            "create_trace.html", 
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Failed to render create trace UI: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load trace creation interface.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )