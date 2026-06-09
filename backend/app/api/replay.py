# app/api/replay.py

import json

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

from app.db.database import get_db
from app.schemas.replay import (
    ReplayExecutionCreate, ReplayExecutionResponse, ReplayProgress,
    ReplayControl, ReplaySummary, ReplayComparison, ReplayStepResponse
)
from app.services.replay_service import replay_executor
from app.core.auth import require_permissions
from app.core.logging import logger

router = APIRouter()

@router.post(
    "/replay",
    response_model=ReplayExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new replay execution",
    description="Create a new replay execution for a trace with specified configuration and mode.",
    tags=["Replay"],
    responses={
        201: {"description": "Replay execution created successfully"},
        400: {"description": "Invalid input data"},
        401: {"description": "Authentication required"},
        404: {"description": "Trace not found"}
    }
)
async def create_replay(
    replay_data: ReplayExecutionCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:create"]))
):
    """Create a new replay execution"""
    if not replay_data.trace_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="trace_id is required for replay creation"
        )

    try:
        execution = await replay_executor.create_replay_execution(db, replay_data, current_user.id)
        return _build_replay_execution_response(execution)
    except Exception as e:
        logger.error(f"Failed to create replay: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post(
    "/replay/{trace_id}",
    response_model=ReplayExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new replay execution by trace ID",
    description="Create a new replay execution for the given trace ID with specified configuration and mode.",
    tags=["Replay"],
    responses={
        201: {"description": "Replay execution created successfully"},
        400: {"description": "Invalid input data"},
        401: {"description": "Authentication required"},
        404: {"description": "Trace not found"}
    }
)
async def create_replay_for_trace(
    trace_id: str,
    replay_data: ReplayExecutionCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:create"]))
):
    """Create a new replay execution for the given trace ID"""
    try:
        replay_data.trace_id = trace_id
        execution = await replay_executor.create_replay_execution(db, replay_data, current_user.id)
        return _build_replay_execution_response(execution)
    except Exception as e:
        logger.error(f"Failed to create replay for trace {trace_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post(
    "/replay/{execution_id}/start",
    summary="Start a replay execution",
    description="Start executing a previously created replay execution.",
    tags=["Replay"],
    responses={
        200: {"description": "Replay started successfully"},
        400: {"description": "Cannot start replay"},
        401: {"description": "Authentication required"},
        404: {"description": "Replay execution not found"}
    }
)
async def start_replay(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:execute"]))
):
    """Start a replay execution"""
    try:
        success = await replay_executor.start_replay(db, execution_id)
        if success:
            return {"message": "Replay started successfully", "execution_id": execution_id}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to start replay"
            )
    except Exception as e:
        logger.error(f"Failed to start replay {execution_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get(
    "/replay/{execution_id}",
    response_model=ReplayExecutionResponse,
    summary="Get replay execution details",
    description="Get detailed information about a specific replay execution including all steps.",
    tags=["Replay"],
    responses={
        200: {"description": "Replay execution details retrieved"},
        401: {"description": "Authentication required"},
        404: {"description": "Replay execution not found"}
    }
)
async def get_replay_execution(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:read"]))
):
    """Get replay execution details"""
    try:
        from app.models.replay import ReplayExecution, ReplayStep
        
        execution = db.query(ReplayExecution).filter(ReplayExecution.id == execution_id).first()
        if not execution:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Replay execution not found"
            )
        
        # Load steps
        steps = db.query(ReplayStep).filter(ReplayStep.execution_id == execution_id).all()
        
        response = _build_replay_execution_response(execution)
        response.steps = [ReplayStepResponse.from_orm(step) for step in steps]
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get replay execution {execution_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve replay execution"
        )

@router.get(
    "/replay/{execution_id}/progress",
    response_model=ReplayProgress,
    summary="Get replay execution progress",
    description="Get real-time progress of a running replay execution.",
    tags=["Replay"],
    responses={
        200: {"description": "Progress retrieved successfully"},
        401: {"description": "Authentication required"},
        404: {"description": "Replay execution not found"}
    }
)
async def get_replay_progress(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:read"]))
):
    """Get replay execution progress"""
    try:
        progress = await replay_executor.get_replay_progress(db, execution_id)
        if not progress:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Replay execution not found"
            )
        return progress
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get replay progress {execution_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve replay progress"
        )

@router.get(
    "/replay/{execution_id}/summary",
    response_model=ReplaySummary,
    summary="Get replay execution summary",
    description="Get a summary of replay execution results and statistics.",
    tags=["Replay"],
    responses={
        200: {"description": "Summary retrieved successfully"},
        401: {"description": "Authentication required"},
        404: {"description": "Replay execution not found"}
    }
)
async def get_replay_summary(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:read"]))
):
    """Get replay execution summary"""
    try:
        from app.models.replay import ReplayExecution, ReplayStep
        
        execution = db.query(ReplayExecution).filter(ReplayExecution.id == execution_id).first()
        if not execution:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Replay execution not found"
            )
        
        steps = db.query(ReplayStep).filter(ReplayStep.execution_id == execution_id).all()
        
        completed_steps = sum(1 for step in steps if step.status == "completed")
        failed_steps = sum(1 for step in steps if step.status == "failed")
        skipped_steps = sum(1 for step in steps if step.status == "skipped")
        output_matches = sum(1 for step in steps if step.output_match is True)
        
        total_execution_time = 0
        for step in steps:
            if step.execution_time_ms:
                total_execution_time += step.execution_time_ms
        
        success_rate = (output_matches / len(steps)) * 100 if steps else 0
        
        return ReplaySummary(
            execution_id=execution.id,
            trace_id=execution.trace_id,
            mode=execution.mode,
            status=execution.status,
            total_steps=execution.total_steps,
            completed_steps=completed_steps,
            failed_steps=failed_steps,
            skipped_steps=skipped_steps,
            total_execution_time_ms=total_execution_time,
            output_matches=output_matches,
            output_mismatches=len(steps) - output_matches,
            success_rate=success_rate,
            created_at=execution.created_at,
            completed_at=execution.completed_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get replay summary {execution_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve replay summary"
        )


def _build_replay_execution_response(execution):
    """Build a replay execution response object with parsed JSON fields."""
    return ReplayExecutionResponse(
        id=execution.id,
        trace_id=execution.trace_id,
        user_id=execution.user_id,
        mode=execution.mode,
        overrides=json.loads(execution.overrides) if execution.overrides else None,
        skip_steps=json.loads(execution.skip_steps) if execution.skip_steps else None,
        status=execution.status,
        current_step=execution.current_step,
        total_steps=execution.total_steps,
        original_results=json.loads(execution.original_results) if execution.original_results else None,
        replay_results=json.loads(execution.replay_results) if execution.replay_results else None,
        differences=json.loads(execution.differences) if execution.differences else None,
        replay_trace_id=execution.replay_trace_id,
        error_message=execution.error_message,
        created_at=execution.created_at,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        steps=None
    )

@router.get(
    "/replay/{execution_id}/comparisons",
    response_model=List[ReplayComparison],
    summary="Get replay comparisons",
    description="Get detailed comparisons between original and replay outputs.",
    tags=["Replay"],
    responses={
        200: {"description": "Comparisons retrieved successfully"},
        401: {"description": "Authentication required"},
        404: {"description": "Replay execution not found"}
    }
)
async def get_replay_comparisons(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:read"]))
):
    """Get replay comparisons"""
    try:
        from app.models.replay import ReplayStep
        
        steps = db.query(ReplayStep).filter(
            ReplayStep.execution_id == execution_id,
            ReplayStep.action == "execute"
        ).all()
        
        comparisons = []
        for step in steps:
            if step.original_output and step.replay_output:
                original = json.loads(step.original_output)
                replay = json.loads(step.replay_output)
                
                comparison = ReplayComparison(
                    span_id=step.span_id,
                    step_index=step.step_index,
                    output_match=step.output_match or False,
                    differences=json.loads(step.differences) if step.differences else {},
                    original_output=original.get("output"),
                    replay_output=replay.get("output"),
                    execution_time_diff_ms=step.execution_time_ms
                )
                comparisons.append(comparison)
        
        return comparisons
        
    except Exception as e:
        logger.error(f"Failed to get replay comparisons {execution_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve replay comparisons"
        )

@router.get(
    "/replays",
    summary="List replay executions",
    description="List all replay executions with optional filtering and pagination.",
    tags=["Replay"],
    responses={
        200: {"description": "Replay executions retrieved successfully"},
        401: {"description": "Authentication required"}
    }
)
async def list_replays(
    trace_id: Optional[str] = Query(None, description="Filter by trace ID"),
    mode: Optional[str] = Query(None, description="Filter by mode"),
    status: Optional[str] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:read"]))
):
    """List replay executions"""
    try:
        from app.models.replay import ReplayExecution
        
        query = db.query(ReplayExecution)
        
        if trace_id:
            query = query.filter(ReplayExecution.trace_id == trace_id)
        if mode:
            query = query.filter(ReplayExecution.mode == mode)
        if status:
            query = query.filter(ReplayExecution.status == status)
        
        # Apply pagination
        offset = (page - 1) * size
        total = query.count()
        executions = query.offset(offset).limit(size).all()
        
        return {
            "executions": [ReplayExecutionResponse.from_orm(execution) for execution in executions],
            "total": total,
            "page": page,
            "size": size,
            "has_more": offset + size < total
        }
        
    except Exception as e:
        logger.error(f"Failed to list replays: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve replay executions"
        )

@router.post(
    "/replay/{execution_id}/control",
    summary="Control replay execution",
    description="Control a running replay execution (pause, resume, cancel, next step).",
    tags=["Replay"],
    responses={
        200: {"description": "Control action successful"},
        400: {"description": "Invalid control action"},
        401: {"description": "Authentication required"},
        404: {"description": "Replay execution not found"}
    }
)
async def control_replay(
    execution_id: str,
    control: ReplayControl,
    db: Session = Depends(get_db),
    current_user = Depends(require_permissions(["replay:execute"]))
):
    """Control replay execution"""
    try:
        from app.models.replay import ReplayExecution
        
        execution = db.query(ReplayExecution).filter(ReplayExecution.id == execution_id).first()
        if not execution:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Replay execution not found"
            )
        
        # Handle different control actions
        if control.action == "cancel":
            execution.status = "cancelled"
            execution.completed_at = datetime.utcnow()
            db.commit()
            return {"message": "Replay cancelled"}
        
        elif control.action == "pause":
            execution.status = "paused"
            db.commit()
            return {"message": "Replay paused"}
        
        elif control.action == "resume":
            if execution.status == "paused":
                execution.status = "running"
                db.commit()
                return {"message": "Replay resumed"}
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot resume replay in current state"
                )
        
        elif control.action == "next_step":
            # Handle step-by-step mode
            if execution.mode == "step_by_step":
                # This would trigger the next step execution
                return {"message": "Next step triggered"}
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Next step control only available in step-by-step mode"
                )
        
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown control action: {control.action}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to control replay {execution_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to control replay execution"
        )
