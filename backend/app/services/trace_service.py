# app/services/trace_service.py

import uuid
from typing import List, Optional, Tuple, Union
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, cast, Float
from sqlalchemy.orm import Session
from pydantic import ValidationError
from app.models.trace import TraceEvent
from app.schemas.trace import TraceEventCreate, TraceQueryParams, TraceEventType, TraceEventStatus
from app.core.exceptions import TraceNotFoundException, DatabaseException, ValidationException
from app.core.logging import logger


async def create_trace_event_async(db: Union[Session, AsyncSession], event: Union[TraceEventCreate, dict], user_id: str) -> TraceEvent:
    """
    Stores a trace event in the database asynchronously.
    """
    try:
        if event is None:
            raise ValidationException("Invalid trace event data")

        if not isinstance(event, TraceEventCreate):
            try:
                event = TraceEventCreate.model_validate(event)
            except ValidationError as e:
                raise ValidationException(str(e))

        db_event = TraceEvent(
            id=str(uuid.uuid4()),
            user_id=user_id,
            trace_id=event.trace_id,
            span_id=event.span_id,
            parent_span_id=event.parent_span_id,
            type=event.type.value,
            name=event.name,
            status=event.status.value,
            input=event.input,
            output=event.output,
            extra=event.extra,
            timestamp=event.timestamp or func.now()
        )

        # Support both sync and async sessions
        if isinstance(db, AsyncSession):
            db.add(db_event)
            await db.commit()
            await db.refresh(db_event)
        else:
            db.add(db_event)
            db.commit()
            db.refresh(db_event)

        logger.info(f"Created trace event: {db_event.id} for trace: {db_event.trace_id}")
        return db_event

    except ValidationException:
        raise
    except Exception as e:
        try:
            if isinstance(db, AsyncSession):
                await db.rollback()
            else:
                db.rollback()
        except Exception:
            pass
        logger.error(f"Failed to create trace event: {str(e)}")
        raise DatabaseException(f"Failed to create trace event: {str(e)}")


def create_trace_event(db: Session, event: Union[TraceEventCreate, dict], user_id: str) -> TraceEvent:
    """
    Stores a trace event in the database (sync version for compatibility).
    """
    try:
        if event is None:
            raise ValidationException("Invalid trace event data")

        if not isinstance(event, TraceEventCreate):
            try:
                event = TraceEventCreate.model_validate(event)
            except ValidationError as e:
                raise ValidationException(str(e))

        db_event = TraceEvent(
            id=str(uuid.uuid4()),
            user_id=user_id,
            trace_id=event.trace_id,
            span_id=event.span_id,
            parent_span_id=event.parent_span_id,
            type=event.type.value,
            name=event.name,
            status=event.status.value,
            input=event.input,
            output=event.output,
            extra=event.extra,
            timestamp=event.timestamp or func.now()
        )

        db.add(db_event)
        db.commit()
        db.refresh(db_event)

        logger.info(f"Created trace event: {db_event.id} for trace: {db_event.trace_id}")
        return db_event

    except ValidationException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create trace event: {str(e)}")
        raise DatabaseException(f"Failed to create trace event: {str(e)}")


async def get_trace_async(db: Union[Session, AsyncSession], trace_id: str, user_id: str) -> List[TraceEvent]:
    """
    Fetch full workflow trace asynchronously.
    """
    try:
        stmt = select(TraceEvent).where(
            and_(
                TraceEvent.trace_id == trace_id,
                TraceEvent.user_id == user_id
            )
        ).order_by(TraceEvent.timestamp)
        if isinstance(db, AsyncSession):
            result = await db.execute(stmt)
            events = result.scalars().all()
        else:
            result = db.execute(stmt)
            events = result.scalars().all()

        if not events:
            raise TraceNotFoundException(f"Trace {trace_id} not found")

        logger.info(f"Retrieved {len(events)} events for trace: {trace_id}")
        return events

    except TraceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve trace {trace_id}: {str(e)}")
        raise DatabaseException(f"Failed to retrieve trace: {str(e)}")


def get_trace(db: Session, trace_id: str, user_id: str) -> List[TraceEvent]:
    """
    Fetch full workflow trace (sync version for compatibility).
    """
    try:
        events = db.query(TraceEvent).filter(
            and_(
                TraceEvent.trace_id == trace_id,
                TraceEvent.user_id == user_id
            )
        ).order_by(TraceEvent.timestamp).all()

        if not events:
            raise TraceNotFoundException(f"Trace {trace_id} not found")

        logger.info(f"Retrieved {len(events)} events for trace: {trace_id}")
        return events

    except TraceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve trace {trace_id}: {str(e)}")
        raise DatabaseException(f"Failed to retrieve trace: {str(e)}")


async def get_traces_paginated(
    db: Union[Session, AsyncSession],
    user_id: str,
    params: Optional[TraceQueryParams] = None,
    skip: int = 0,
    limit: int = 100
) -> Union[Tuple[List[TraceEvent], int], dict]:
    """
    Get traces with pagination and filtering asynchronously.
    """
    try:
        if params is None:
            params = TraceQueryParams(page=(skip // limit) + 1, size=limit)
        elif skip != 0 or limit != 100:
            params.page = (skip // limit) + 1
            params.size = limit

        # Build base query
        base_query = select(TraceEvent)
        count_query = select(func.count(TraceEvent.id))

        # Apply filters
        conditions = [TraceEvent.user_id == user_id]

        if params.trace_id:
            conditions.append(TraceEvent.trace_id == params.trace_id)
        
        if params.span_id:
            conditions.append(TraceEvent.span_id == params.span_id)
        
        if params.type:
            conditions.append(TraceEvent.type == params.type.value)
        
        if params.status:
            conditions.append(TraceEvent.status == params.status.value)
        
        if params.start_date:
            conditions.append(TraceEvent.timestamp >= params.start_date)
        
        if params.end_date:
            conditions.append(TraceEvent.timestamp <= params.end_date)

        if params.min_cost is not None:
            cost_expr = func.coalesce(
                func.nullif(cast(TraceEvent.extra["estimated_cost"], Float), 0.0),
                cast(TraceEvent.extra["cost"], Float),
                0.0
            )
            conditions.append(cost_expr >= params.min_cost)

        if conditions:
            base_query = base_query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))

        # Get total count
        if isinstance(db, AsyncSession):
            count_result = await db.execute(count_query)
            total = count_result.scalar()
        else:
            count_result = db.execute(count_query)
            total = count_result.scalar()

        # Apply pagination and ordering
        offset = (params.page - 1) * params.size
        base_query = base_query.order_by(TraceEvent.timestamp.desc()).offset(offset).limit(params.size)

        # Execute query
        if isinstance(db, AsyncSession):
            result = await db.execute(base_query)
            events = result.scalars().all()
        else:
            result = db.execute(base_query)
            events = result.scalars().all()

        logger.info(f"Retrieved {len(events)} events (page {params.page}, total: {total})")
        if limit != 100 or skip != 0:
            return {
                "traces": events,
                "total": total,
                "skip": skip,
                "limit": limit,
                "has_more": skip + len(events) < total
            }
        return events, total

    except Exception as e:
        logger.error(f"Failed to retrieve paginated traces: {str(e)}")
        raise DatabaseException(f"Failed to retrieve traces: {str(e)}")


async def delete_trace_async(db: Union[Session, AsyncSession], trace_id: str, user_id: str) -> bool:
    """
    Delete a trace and all its events asynchronously.
    """
    try:
        stmt = select(TraceEvent).where(
            and_(
                TraceEvent.trace_id == trace_id,
                TraceEvent.user_id == user_id
            )
        )
        if isinstance(db, AsyncSession):
            result = await db.execute(stmt)
            events = result.scalars().all()
        else:
            result = db.execute(stmt)
            events = result.scalars().all()

        if not events:
            raise TraceNotFoundException(f"Trace {trace_id} not found")

        if isinstance(db, AsyncSession):
            for event in events:
                await db.delete(event)

            await db.commit()
        else:
            for event in events:
                db.delete(event)

            db.commit()
        logger.info(f"Deleted trace {trace_id} with {len(events)} events")
        return True

    except TraceNotFoundException:
        raise
    except Exception as e:
        try:
            if isinstance(db, AsyncSession):
                await db.rollback()
            else:
                db.rollback()
        except Exception:
            pass
        logger.error(f"Failed to delete trace {trace_id}: {str(e)}")
        raise DatabaseException(f"Failed to delete trace: {str(e)}")


async def get_trace_statistics(db: Union[Session, AsyncSession], user_id: str, trace_id: Optional[str] = None) -> dict:
    """
    Get trace statistics for monitoring and analytics.
    """
    try:
        base_query = select(TraceEvent).where(TraceEvent.user_id == user_id)
        
        if trace_id:
            base_query = base_query.where(TraceEvent.trace_id == trace_id)

        # Get counts by status
        status_counts = {}
        for status in TraceEventStatus:
            stmt = select(func.count(TraceEvent.id)).where(
                and_(
                    TraceEvent.user_id == user_id,
                    TraceEvent.status == status.value,
                    *([] if not trace_id else [TraceEvent.trace_id == trace_id])
                )
            )
            if isinstance(db, AsyncSession):
                result = await db.execute(stmt)
                status_counts[status.value] = result.scalar() or 0
            else:
                result = db.execute(stmt)
                status_counts[status.value] = result.scalar() or 0

        # Get counts by type
        type_counts = {}
        for event_type in TraceEventType:
            stmt = select(func.count(TraceEvent.id)).where(
                and_(
                    TraceEvent.user_id == user_id,
                    TraceEvent.type == event_type.value,
                    *([] if not trace_id else [TraceEvent.trace_id == trace_id])
                )
            )
            if isinstance(db, AsyncSession):
                result = await db.execute(stmt)
                type_counts[event_type.value] = result.scalar() or 0
            else:
                result = db.execute(stmt)
                type_counts[event_type.value] = result.scalar() or 0

        # Get total traces count
        traces_stmt = select(func.count(func.distinct(TraceEvent.trace_id))).where(TraceEvent.user_id == user_id)
        if trace_id:
            traces_stmt = traces_stmt.where(TraceEvent.trace_id == trace_id)
        if isinstance(db, AsyncSession):
            traces_result = await db.execute(traces_stmt)
            total_traces = traces_result.scalar() or 0
        else:
            traces_result = db.execute(traces_stmt)
            total_traces = traces_result.scalar() or 0

        # Get total events count
        events_stmt = select(func.count(TraceEvent.id)).where(TraceEvent.user_id == user_id)
        if trace_id:
            events_stmt = events_stmt.where(TraceEvent.trace_id == trace_id)
        if isinstance(db, AsyncSession):
            events_result = await db.execute(events_stmt)
            total_events = events_result.scalar() or 0
        else:
            events_result = db.execute(events_stmt)
            total_events = events_result.scalar() or 0

        def _cost_expr():
            return func.coalesce(
                func.nullif(cast(TraceEvent.extra["estimated_cost"], Float), 0.0),
                cast(TraceEvent.extra["cost"], Float),
                0.0
            )

        cost_expr = _cost_expr()

        # Get total aggregated cost
        cost_stmt = select(func.sum(cost_expr)).where(TraceEvent.user_id == user_id)
        if trace_id:
            cost_stmt = cost_stmt.where(TraceEvent.trace_id == trace_id)
        if isinstance(db, AsyncSession):
            cost_result = await db.execute(cost_stmt)
        else:
            cost_result = db.execute(cost_stmt)
        total_cost = cost_result.scalar() or 0.0

        # Get cost breakdown by status and type
        status_costs = {}
        type_costs = {}

        for status in TraceEventStatus:
            stmt = select(func.sum(cost_expr)).where(
                and_(
                    TraceEvent.user_id == user_id,
                    TraceEvent.status == status.value,
                    *([] if not trace_id else [TraceEvent.trace_id == trace_id])
                )
            )
            if isinstance(db, AsyncSession):
                result = await db.execute(stmt)
            else:
                result = db.execute(stmt)
            status_costs[status.value] = result.scalar() or 0.0

        for event_type in TraceEventType:
            stmt = select(func.sum(cost_expr)).where(
                and_(
                    TraceEvent.user_id == user_id,
                    TraceEvent.type == event_type.value,
                    *([] if not trace_id else [TraceEvent.trace_id == trace_id])
                )
            )
            if isinstance(db, AsyncSession):
                result = await db.execute(stmt)
            else:
                result = db.execute(stmt)
            type_costs[event_type.value] = result.scalar() or 0.0

        return {
            "total_traces": total_traces,
            "total_events": total_events,
            "total_cost": float(total_cost),
            "average_cost_per_trace": float(total_cost / total_traces) if total_traces else 0.0,
            "average_cost_per_event": float(total_cost / total_events) if total_events else 0.0,
            "status_counts": status_counts,
            "type_counts": type_counts,
            "status_costs": status_costs,
            "type_costs": type_costs,
        }

    except Exception as e:
        logger.error(f"Failed to get trace statistics: {str(e)}")
        raise DatabaseException(f"Failed to get statistics: {str(e)}")