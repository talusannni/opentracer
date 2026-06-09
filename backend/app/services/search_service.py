# app/services/search_service.py

import json
import uuid
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, not_
from datetime import datetime

from app.models.trace import TraceEvent
from app.models.saved_filter import SavedFilter
from app.schemas.search import SearchQuery, SearchCondition, SearchOperator, SavedFilterCreate, SavedFilterUpdate
from app.core.logging import logger


class SearchService:
    """Service for advanced search and filtering"""
    
    @staticmethod
    def build_search_query(query: SearchQuery, db_query):
        """
        Build SQLAlchemy query from SearchQuery
        
        Args:
            query: SearchQuery object
            db_query: Base SQLAlchemy query to build upon
            
        Returns:
            Enhanced SQLAlchemy query with filters applied
        """
        conditions = []
        
        # Process conditions
        for condition in query.conditions:
            condition_filter = SearchService._apply_condition(condition)
            if condition_filter:
                conditions.append(condition_filter)
        
        # Process nested queries
        for nested in query.nested_queries:
            nested_filter = SearchService.build_search_query(nested, db_query)
            conditions.append(nested_filter)
        
        # Combine conditions with operator
        if conditions:
            if query.operator == SearchOperator.AND:
                db_query = db_query.filter(and_(*conditions))
            elif query.operator == SearchOperator.OR:
                db_query = db_query.filter(or_(*conditions))
            elif query.operator == SearchOperator.NOT:
                db_query = db_query.filter(not_(*conditions))
        
        return db_query
    
    @staticmethod
    def _apply_condition(condition: SearchCondition):
        """Apply a single condition to the query"""
        field = condition.field
        operator = condition.operator
        value = condition.value
        
        # Map field names to model attributes
        field_mapping = {
            "name": TraceEvent.name,
            "type": TraceEvent.type,
            "status": TraceEvent.status,
            "trace_id": TraceEvent.trace_id,
            "span_id": TraceEvent.span_id,
            "parent_span_id": TraceEvent.parent_span_id,
        }
        
        if field not in field_mapping:
            logger.warning(f"Unknown search field: {field}")
            return None
        
        model_field = field_mapping[field]
        
        # Apply operator
        if operator == "eq":
            return model_field == value
        elif operator == "ne":
            return model_field != value
        elif operator == "contains":
            return model_field.contains(value)
        elif operator == "starts_with":
            return model_field.startswith(value)
        elif operator == "ends_with":
            return model_field.endswith(value)
        elif operator == "gt":
            return model_field > value
        elif operator == "lt":
            return model_field < value
        elif operator == "gte":
            return model_field >= value
        elif operator == "lte":
            return model_field <= value
        else:
            logger.warning(f"Unknown operator: {operator}")
            return None
    
    @staticmethod
    def full_text_search(db: Session, search_term: str, trace_id: Optional[str] = None, user_id: str = None):
        """
        Full-text search across trace events
        
        Args:
            db: Database session
            search_term: Text to search for
            trace_id: Optional trace ID to limit search
            user_id: User ID to enforce ownership
            
        Returns:
            List of matching trace events
        """
        query = db.query(TraceEvent)
        
        # Enforce user ownership
        if user_id:
            query = query.filter(TraceEvent.user_id == user_id)
        
        if trace_id:
            query = query.filter(TraceEvent.trace_id == trace_id)
        
        # Search in name, input, and output fields
        search_pattern = f"%{search_term}%"
        query = query.filter(
            or_(
                TraceEvent.name.ilike(search_pattern),
                TraceEvent.input.astext.ilike(search_pattern),
                TraceEvent.output.astext.ilike(search_pattern),
            )
        )
        
        return query.all()
    
    @staticmethod
    def create_saved_filter(db: Session, filter_data: SavedFilterCreate, user_id: str) -> SavedFilter:
        """Create a new saved filter"""
        saved_filter = SavedFilter(
            id=str(uuid.uuid4()),
            name=filter_data.name,
            description=filter_data.description,
            query_json=filter_data.query.json(),
            user_id=user_id,
            is_public=filter_data.is_public,
        )
        
        db.add(saved_filter)
        db.commit()
        db.refresh(saved_filter)
        
        logger.info(f"Created saved filter: {saved_filter.name}")
        return saved_filter
    
    @staticmethod
    def get_saved_filters(db: Session, user_id: str, include_public: bool = True) -> List[SavedFilter]:
        """Get saved filters for a user"""
        query = db.query(SavedFilter).filter(SavedFilter.user_id == user_id)
        
        if include_public:
            query = query.union(
                db.query(SavedFilter).filter(SavedFilter.is_public == True)
            )
        
        return query.order_by(SavedFilter.created_at.desc()).all()
    
    @staticmethod
    def get_saved_filter(db: Session, filter_id: str, user_id: str) -> Optional[SavedFilter]:
        """Get a specific saved filter"""
        return db.query(SavedFilter).filter(
            SavedFilter.id == filter_id,
            or_(
                SavedFilter.user_id == user_id,
                SavedFilter.is_public == True
            )
        ).first()
    
    @staticmethod
    def update_saved_filter(
        db: Session, 
        filter_id: str, 
        filter_data: SavedFilterUpdate, 
        user_id: str
    ) -> Optional[SavedFilter]:
        """Update a saved filter"""
        saved_filter = db.query(SavedFilter).filter(
            SavedFilter.id == filter_id,
            SavedFilter.user_id == user_id
        ).first()
        
        if not saved_filter:
            return None
        
        if filter_data.name is not None:
            saved_filter.name = filter_data.name
        if filter_data.description is not None:
            saved_filter.description = filter_data.description
        if filter_data.query is not None:
            saved_filter.query_json = filter_data.query.json()
        if filter_data.is_public is not None:
            saved_filter.is_public = filter_data.is_public
        
        saved_filter.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(saved_filter)
        
        logger.info(f"Updated saved filter: {saved_filter.name}")
        return saved_filter
    
    @staticmethod
    def delete_saved_filter(db: Session, filter_id: str, user_id: str) -> bool:
        """Delete a saved filter"""
        saved_filter = db.query(SavedFilter).filter(
            SavedFilter.id == filter_id,
            SavedFilter.user_id == user_id
        ).first()
        
        if not saved_filter:
            return False
        
        db.delete(saved_filter)
        db.commit()
        
        logger.info(f"Deleted saved filter: {saved_filter.name}")
        return True
