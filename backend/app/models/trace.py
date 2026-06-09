# app/models/trace.py

from sqlalchemy import Column, String, JSON, DateTime, Index, CheckConstraint, text, ForeignKey
from datetime import datetime
from app.db.database import Base

class TraceEvent(Base):
    """
    Stores each event (step) in a workflow.
    This is the core of CortexTrace.
    """

    __tablename__ = "trace_events"

    id = Column(String(36), primary_key=True, index=True)
    
    # User ownership for access control
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False, index=True, comment="User who owns this trace")
    
    # Trace and span identifiers with proper constraints
    trace_id = Column(String(255), nullable=False, index=True, comment="Groups full workflow")
    span_id = Column(String(255), nullable=False, index=True, comment="Unique span identifier")
    parent_span_id = Column(String(255), nullable=True, index=True, comment="Parent span identifier")

    # Event metadata with constraints
    type = Column(String(50), nullable=False, index=True, comment="Event type: llm_call, tool_call, retrieval, side_effect, error")
    name = Column(String(255), nullable=False, comment="Event name")
    status = Column(String(20), nullable=False, default="success", index=True, comment="Event status")

    # JSON fields for flexible data storage
    input = Column(JSON, nullable=True, default=dict, comment="Input data")
    output = Column(JSON, nullable=True, default=dict, comment="Output data")
    extra = Column(JSON, nullable=True, default=dict, comment="Additional metadata for debugging")

    # Timestamp with proper indexing
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True, comment="Event timestamp")

    # Add constraints for data integrity
    __table_args__ = (
        CheckConstraint("length(trace_id) > 0", name="check_trace_id_not_empty"),
        CheckConstraint("length(span_id) > 0", name="check_span_id_not_empty"),
        CheckConstraint("length(name) > 0", name="check_name_not_empty"),
        CheckConstraint("status IN ('success', 'error', 'pending', 'timeout')", name="check_valid_status"),
        # Composite indexes for common queries
        Index('idx_trace_timestamp', 'trace_id', 'timestamp'),
        Index('idx_trace_status', 'trace_id', 'status'),
        Index('idx_type_timestamp', 'type', 'timestamp'),
        Index('idx_span_parent', 'span_id', 'parent_span_id'),
    )

    def __repr__(self):
        return f"<TraceEvent(id='{self.id}', trace_id='{self.trace_id}', type='{self.type}', status='{self.status}')>"