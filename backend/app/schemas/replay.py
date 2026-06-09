# app/schemas/replay.py

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from enum import Enum

class ReplayMode(str, Enum):
    LIVE = "live"
    DRY_RUN = "dry_run"
    STEP_BY_STEP = "step_by_step"

class ReplayStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class StepAction(str, Enum):
    EXECUTE = "execute"
    SKIP = "skip"
    MODIFY = "modify"

class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

class ReplayCreate(BaseModel):
    """Request to create a replay execution"""
    trace_id: str = Field(..., description="Trace ID to replay")
    mode: ReplayMode = Field(default=ReplayMode.DRY_RUN, description="Replay mode")
    overrides: Optional[Dict[str, Any]] = Field(None, description="Override configuration")
    skip_steps: Optional[List[int]] = Field(None, description="Steps to skip (0-indexed)")
    start_step_index: Optional[int] = Field(None, ge=0, description="Start replay from this step index")
    
    @validator('skip_steps')
    def validate_skip_steps(cls, v):
        if v is not None and any(step < 0 for step in v):
            raise ValueError('Step indices must be non-negative')
        return v

class ReplayStepCreate(BaseModel):
    """Individual replay step configuration"""
    span_id: str = Field(..., description="Span ID for this step")
    action: StepAction = Field(default=StepAction.EXECUTE, description="Action for this step")
    modified_input: Optional[Dict[str, Any]] = Field(None, description="Modified input for this step")

class ReplayExecutionCreate(BaseModel):
    """Create a new replay execution"""
    trace_id: Optional[str] = None
    mode: ReplayMode
    overrides: Optional[Dict[str, Any]] = None
    skip_steps: Optional[List[int]] = None
    start_step_index: Optional[int] = Field(None, ge=0, description="Start replay from this step index")
    steps: Optional[List[ReplayStepCreate]] = None

class ReplayStepResponse(BaseModel):
    """Response model for replay step"""
    id: str
    execution_id: str
    step_index: int
    span_id: str
    action: StepAction
    modified_input: Optional[Any] = None
    status: StepStatus
    original_output: Optional[Any] = None
    replay_output: Optional[Any] = None
    execution_time_ms: Optional[int] = None
    error_message: Optional[str] = None
    output_match: Optional[bool] = None
    differences: Optional[Any] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class ReplayExecutionResponse(BaseModel):
    """Response model for replay execution"""
    id: str
    trace_id: str
    user_id: str
    mode: ReplayMode
    overrides: Optional[Dict[str, Any]] = None
    skip_steps: Optional[List[int]] = None
    status: ReplayStatus
    current_step: int
    total_steps: int
    original_results: Optional[Any] = None
    replay_results: Optional[Any] = None
    differences: Optional[Any] = None
    replay_trace_id: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    steps: Optional[List[ReplayStepResponse]] = None
    
    class Config:
        from_attributes = True

class ReplayComparison(BaseModel):
    """Comparison between original and replay results"""
    span_id: str
    step_index: int
    output_match: bool
    differences: Dict[str, Any]
    original_output: Optional[Dict[str, Any]] = None
    replay_output: Optional[Dict[str, Any]] = None
    execution_time_diff_ms: Optional[int] = None

class ReplaySummary(BaseModel):
    """Summary of replay execution"""
    execution_id: str
    trace_id: str
    mode: ReplayMode
    status: ReplayStatus
    total_steps: int
    completed_steps: int
    failed_steps: int
    skipped_steps: int
    total_execution_time_ms: int
    output_matches: int
    output_mismatches: int
    success_rate: float
    created_at: datetime
    completed_at: Optional[datetime] = None

class ReplayConfig(BaseModel):
    """Configuration for replay execution"""
    mode: ReplayMode = Field(default=ReplayMode.DRY_RUN)
    timeout_per_step_ms: int = Field(default=30000, description="Timeout per step in milliseconds")
    max_parallel_steps: int = Field(default=1, description="Maximum parallel steps (for live mode)")
    capture_output: bool = Field(default=True, description="Capture output for comparison")
    stop_on_error: bool = Field(default=False, description="Stop execution on first error")
    
class ReplayProgress(BaseModel):
    """Real-time progress of replay execution"""
    execution_id: str
    status: ReplayStatus
    current_step: int
    total_steps: int
    progress_percentage: float
    current_span_id: Optional[str] = None
    estimated_remaining_time_ms: Optional[int] = None
    last_step_result: Optional[Dict[str, Any]] = None

class ReplayControl(BaseModel):
    """Control replay execution"""
    action: str = Field(..., description="Control action: start, pause, resume, cancel, next_step")
    step_index: Optional[int] = Field(None, description="Step index for next_step action")
    
    @validator('action')
    def validate_action(cls, v):
        allowed_actions = ['start', 'pause', 'resume', 'cancel', 'next_step']
        if v not in allowed_actions:
            raise ValueError(f'Action must be one of: {allowed_actions}')
        return v
