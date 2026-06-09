# app/models/replay.py

from sqlalchemy import Column, String, DateTime, Text, Boolean, Integer, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.database import Base

class ReplayExecution(Base):
    __tablename__ = "replay_executions"
    
    id = Column(String(36), primary_key=True, index=True)
    trace_id = Column(String(255), nullable=False, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    replay_trace_id = Column(String(255), nullable=False, index=True, comment="Trace ID generated for replay results")
    
    # Replay configuration
    mode = Column(String(20), nullable=False, default="dry_run")  # live, dry_run, step_by_step
    overrides = Column(Text, nullable=True)  # JSON string of overrides
    skip_steps = Column(Text, nullable=True)  # JSON array of step indices to skip
    
    # Execution status
    status = Column(String(20), nullable=False, default="pending")  # pending, running, completed, failed, cancelled
    current_step = Column(Integer, default=0)
    total_steps = Column(Integer, default=0)
    
    # Results
    original_results = Column(Text, nullable=True)  # JSON string of original trace results
    replay_results = Column(Text, nullable=True)  # JSON string of replay results
    differences = Column(Text, nullable=True)  # JSON string of differences
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<ReplayExecution(id={self.id}, trace_id={self.trace_id}, mode={self.mode})>"

class ReplayStep(Base):
    __tablename__ = "replay_steps"
    
    id = Column(String(36), primary_key=True, index=True)
    execution_id = Column(String(36), ForeignKey("replay_executions.id"), nullable=False, index=True)
    step_index = Column(Integer, nullable=False)
    span_id = Column(String(255), nullable=False, index=True)
    
    # Step configuration
    action = Column(String(20), nullable=False)  # execute, skip, modify
    modified_input = Column(Text, nullable=True)  # JSON string of modified input
    
    # Execution results
    status = Column(String(20), nullable=False, default="pending")  # pending, running, completed, failed, skipped
    original_output = Column(Text, nullable=True)  # JSON string
    replay_output = Column(Text, nullable=True)  # JSON string
    execution_time_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Comparison results
    output_match = Column(Boolean, nullable=True)
    differences = Column(Text, nullable=True)  # JSON string of differences
    
    # Timestamps
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    execution = relationship("ReplayExecution", back_populates="steps")
    
    def __repr__(self):
        return f"<ReplayStep(id={self.id}, span_id={self.span_id}, status={self.status})>"

# Add relationship to ReplayExecution
ReplayExecution.steps = relationship("ReplayStep", back_populates="execution", cascade="all, delete-orphan")
