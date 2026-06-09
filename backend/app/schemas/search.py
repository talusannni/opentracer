# app/schemas/search.py

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class SearchOperator(str, Enum):
    """Search operators for complex queries"""
    AND = "and"
    OR = "or"
    NOT = "not"


class SearchCondition(BaseModel):
    """Single search condition"""
    field: str = Field(..., description="Field to search (e.g., name, type, status)")
    operator: str = Field(..., description="Operator (eq, ne, contains, starts_with, ends_with, gt, lt, gte, lte)")
    value: Any = Field(..., description="Value to compare against")


class SearchQuery(BaseModel):
    """Complex search query"""
    operator: SearchOperator = Field(default=SearchOperator.AND, description="Logical operator for combining conditions")
    conditions: List[SearchCondition] = Field(default_factory=list, description="List of search conditions")
    nested_queries: List["SearchQuery"] = Field(default_factory=list, description="Nested queries for complex logic")


class SavedFilter(BaseModel):
    """Saved filter configuration"""
    id: Optional[str] = None
    name: str = Field(..., min_length=1, max_length=100, description="Filter name")
    description: Optional[str] = Field(None, max_length=500, description="Filter description")
    query: SearchQuery = Field(..., description="Search query")
    user_id: str = Field(..., description="User who created the filter")
    is_public: bool = Field(default=False, description="Whether filter is shared with all users")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class SavedFilterCreate(BaseModel):
    """Schema for creating a saved filter"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    query: SearchQuery
    is_public: bool = False


class SavedFilterUpdate(BaseModel):
    """Schema for updating a saved filter"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    query: Optional[SearchQuery] = None
    is_public: Optional[bool] = None


class SearchResult(BaseModel):
    """Search result with metadata"""
    events: List[Dict[str, Any]]
    total: int
    page: int
    size: int
    has_more: bool
    search_time_ms: float
