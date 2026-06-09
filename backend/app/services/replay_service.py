# app/services/replay_service.py

import json
import uuid
import asyncio
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.db.database import SessionLocal
from app.models.replay import ReplayExecution, ReplayStep
from app.models.trace import TraceEvent
from app.schemas.replay import (
    ReplayExecutionCreate, ReplayStepCreate, ReplayMode, ReplayStatus, 
    StepAction, StepStatus, ReplayProgress
)
from app.services.trace_service import get_trace
from app.core.logging import logger
from app.core.exceptions import ValidationException
from app.core.side_effect_protection import SideEffectProtection, SideEffectType

class ReplayExecutor:
    """Executes trace replays with different modes"""
    
    def __init__(self):
        self.active_executions = {}
    
    async def create_replay_execution(
        self, 
        db: Session, 
        replay_data: ReplayExecutionCreate,
        user_id: str
    ) -> ReplayExecution:
        """Create a new replay execution"""
        try:
            # Get original trace
            original_events = get_trace(db, replay_data.trace_id)
            
            if not original_events:
                raise ValidationException(f"Trace {replay_data.trace_id} not found")

            start_step_index = replay_data.start_step_index or 0
            if start_step_index < 0 or start_step_index >= len(original_events):
                raise ValidationException("start_step_index is out of range")

            replay_events = original_events[start_step_index:]
            skip_steps = set(replay_data.skip_steps or [])
            replay_trace_id = f"{replay_data.trace_id}-replay-{uuid.uuid4()}"
            
            # Create execution record
            execution = ReplayExecution(
                id=str(uuid.uuid4()),
                trace_id=replay_data.trace_id,
                user_id=user_id,
                replay_trace_id=replay_trace_id,
                mode=replay_data.mode.value,
                overrides=json.dumps(replay_data.overrides) if replay_data.overrides else None,
                skip_steps=json.dumps(replay_data.skip_steps) if replay_data.skip_steps else None,
                total_steps=len(replay_events),
                original_results=json.dumps([{
                    "span_id": event.span_id,
                    "type": event.type,
                    "name": event.name,
                    "status": event.status,
                    "input": event.input,
                    "output": event.output,
                    "timestamp": event.timestamp.isoformat() if event.timestamp else None
                } for event in replay_events])
            )
            
            db.add(execution)
            db.commit()
            db.refresh(execution)
            
            # Create step overrides by span_id
            step_overrides = {
                step.span_id: step for step in (replay_data.steps or [])
            }

            # Create steps
            for i, event in enumerate(replay_events):
                step_config = step_overrides.get(event.span_id)
                action = step_config.action if step_config else (StepAction.SKIP if i in skip_steps else StepAction.EXECUTE)
                modified_input = json.dumps(step_config.modified_input) if step_config and step_config.modified_input else None

                step = ReplayStep(
                    id=str(uuid.uuid4()),
                    execution_id=execution.id,
                    step_index=i,
                    span_id=event.span_id,
                    action=action.value,
                    modified_input=modified_input,
                    original_output=json.dumps({
                        "type": event.type,
                        "name": event.name,
                        "status": event.status,
                        "input": event.input,
                        "output": event.output,
                        "timestamp": event.timestamp.isoformat() if event.timestamp else None
                    })
                )

                db.add(step)
            
            db.commit()
            logger.info(f"Created replay execution {execution.id} for trace {replay_data.trace_id}")
            
            return execution
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create replay execution: {str(e)}")
            raise ValidationException(f"Failed to create replay execution: {str(e)}")
    
    async def start_replay(self, db: Session, execution_id: str) -> bool:
        """Start replay execution"""
        try:
            execution = db.query(ReplayExecution).filter(ReplayExecution.id == execution_id).first()
            if not execution:
                raise ValidationException("Replay execution not found")
            
            if execution.status != ReplayStatus.PENDING:
                raise ValidationException("Replay execution is not in pending state")
            
            # Update status
            execution.status = ReplayStatus.RUNNING
            execution.started_at = datetime.utcnow()
            execution.current_step = 0
            db.commit()
            
            # Start async execution in a fresh session so the web request can complete cleanly
            asyncio.create_task(self._execute_replay(execution_id))
            
            logger.info(f"Started replay execution {execution_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start replay: {str(e)}")
            return False
    
    async def _execute_replay(self, execution_id: str):
        """Internal method to execute replay"""
        try:
            with SessionLocal() as db:
                execution = db.query(ReplayExecution).filter(ReplayExecution.id == execution_id).first()
                if not execution:
                    return
                
                steps = db.query(ReplayStep).filter(ReplayStep.execution_id == execution_id).order_by(ReplayStep.step_index).all()
                
                replay_results = []
                
                for step in steps:
                    try:
                        # Update step status
                        step.status = StepStatus.RUNNING
                        step.started_at = datetime.utcnow()
                        db.commit()
                        
                        # Execute step based on action
                        if step.action == StepAction.EXECUTE:
                            result = await self._execute_step(db, step, execution.mode)
                            step.replay_output = json.dumps(result)
                            step.execution_time_ms = result.get("execution_time_ms", 0)
                        elif step.action == StepAction.SKIP:
                            step.status = StepStatus.SKIPPED
                            step.completed_at = datetime.utcnow()
                        elif step.action == StepAction.MODIFY:
                            # Use modified input if provided
                            if step.modified_input:
                                result = await self._execute_step(db, step, execution.mode, modified_input=True)
                                step.replay_output = json.dumps(result)
                                step.execution_time_ms = result.get("execution_time_ms", 0)
                            else:
                                step.status = StepStatus.COMPLETED
                        
                        # Compare outputs if executed
                        if step.action == StepAction.EXECUTE and step.original_output and step.replay_output:
                            comparison = await self._compare_outputs(
                                json.loads(step.original_output),
                                json.loads(step.replay_output)
                            )
                            step.output_match = comparison["match"]
                            step.differences = json.dumps(comparison["differences"])
                        
                        # Update step status
                        if step.status != StepStatus.SKIPPED:
                            step.status = StepStatus.COMPLETED
                        step.completed_at = datetime.utcnow()
                        
                        # Update execution progress
                        execution.current_step = step.step_index + 1
                        db.commit()
                        
                        # Add to results
                        if step.replay_output:
                            replay_results.append({
                                "span_id": step.span_id,
                                "step_index": step.step_index,
                                "output": json.loads(step.replay_output)
                            })
                        
                        # Handle step-by-step mode
                        if execution.mode == ReplayMode.STEP_BY_STEP:
                            # Wait for manual intervention
                            await self._wait_for_next_step(db, execution_id)
                        
                    except Exception as e:
                        logger.error(f"Step {step.step_index} failed: {str(e)}")
                        step.status = StepStatus.FAILED
                        step.error_message = str(e)
                        step.completed_at = datetime.utcnow()
                        db.commit()
                        
                        # Stop on error if configured
                        if execution.mode != ReplayMode.LIVE:
                            break
                
                # Update execution status
                execution.status = ReplayStatus.COMPLETED
                execution.completed_at = datetime.utcnow()
                execution.replay_results = json.dumps(replay_results)
                
                # Calculate differences
                differences = await self._calculate_execution_differences(db, execution_id)
                execution.differences = json.dumps(differences)
                
                db.commit()
                logger.info(f"Completed replay execution {execution_id}")
        except Exception as e:
            logger.error(f"Replay execution {execution_id} failed: {str(e)}")
            with SessionLocal() as db:
                execution = db.query(ReplayExecution).filter(ReplayExecution.id == execution_id).first()
                if execution:
                    execution.status = ReplayStatus.FAILED
                    execution.error_message = str(e)
                    execution.completed_at = datetime.utcnow()
                    db.commit()
    
    async def _execute_step(self, db: Session, step: ReplayStep, mode: ReplayMode, modified_input: bool = False) -> Dict[str, Any]:
        """Execute a single replay step"""
        start_time = datetime.utcnow()
        
        try:
            # Parse original step data
            original_data = json.loads(step.original_output)
            
            if modified_input and step.modified_input:
                # Use modified input
                input_data = json.loads(step.modified_input)
            else:
                input_data = original_data.get("input", {})
            
            # Simulate execution based on event type
            if original_data["type"] == "llm_call":
                result = await self._simulate_llm_call(input_data, mode)
            elif original_data["type"] == "tool_call":
                result = await self._simulate_tool_call(input_data, mode)
            elif original_data["type"] == "retrieval":
                result = await self._simulate_retrieval(input_data, mode)
            elif original_data["type"] == "error":
                return {
                    "type": "error",
                    "status": "failed",
                    "output": original_data.get("output"),
                    "error": original_data.get("output") or "Original error event"
                }
            else:
                result = await self._simulate_side_effect(input_data, mode)
            
            # Calculate execution time
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            result["execution_time_ms"] = int(execution_time)
            
            return result
            
        except Exception as e:
            logger.error(f"Step execution failed: {str(e)}")
            return {
                "error": str(e),
                "execution_time_ms": int((datetime.utcnow() - start_time).total_seconds() * 1000)
            }
    
    async def _simulate_llm_call(self, input_data: Dict[str, Any], mode: ReplayMode) -> Dict[str, Any]:
        """Simulate LLM call execution"""
        prompt = input_data.get("prompt", "")
        
        if mode == ReplayMode.DRY_RUN:
            # Return simulated response
            return {
                "type": "llm_call",
                "status": "success",
                "output": {
                    "response": f"[DRY RUN] Simulated response for: {prompt[:100]}...",
                    "tokens": len(prompt.split()),
                    "model": "gpt-4-simulated"
                }
            }
        else:
            # In simulation mode, simulate with slight variation
            # No actual LLM API call is made
            return {
                "type": "llm_call",
                "status": "success",
                "output": {
                    "response": f"[SIMULATION] Processed: {prompt[:100]}...",
                    "tokens": len(prompt.split()) + 5,  # Simulate variation
                    "model": "gpt-4"
                }
            }
    
    async def _simulate_tool_call(self, input_data: Dict[str, Any], mode: ReplayMode) -> Dict[str, Any]:
        """Simulate tool call execution"""
        tool_name = input_data.get("tool", "unknown_tool")
        
        if mode == ReplayMode.DRY_RUN:
            return {
                "type": "tool_call",
                "status": "success",
                "output": {
                    "result": f"[DRY RUN] Simulated result from {tool_name}",
                    "execution_time": 100
                }
            }
        else:
            return {
                "type": "tool_call",
                "status": "success",
                "output": {
                    "result": f"[SIMULATION] Simulated result from {tool_name}",
                    "execution_time": 150
                }
            }
    
    async def _simulate_side_effect(self, input_data: Dict[str, Any], mode: ReplayMode) -> Dict[str, Any]:
        """Simulate side effect execution"""
        effect_type = input_data.get("effect", "unknown_effect")
        
        if mode == ReplayMode.DRY_RUN:
            # Use side-effect protection to safely simulate
            side_effect_type = SideEffectType.OTHER
            try:
                # Try to detect the side effect type
                detected = SideEffectProtection.is_side_effect("side_effect", effect_type)
                if detected:
                    side_effect_type = detected
            except:
                pass
            
            simulated = SideEffectProtection.simulate_side_effect(
                side_effect_type,
                effect_type,
                input_data
            )
            return {
                "type": "side_effect",
                "status": "success",
                "mode": "dry_run",
                "output": simulated
            }
        else:
            # Simulation mode - simulates execution without side effects
            logger.info(f"[SIMULATION MODE] Simulating side effect: {effect_type}")
            return {
                "type": "side_effect",
                "status": "success",
                "mode": "simulation",
                "output": {
                    "result": f"Simulated {effect_type}",
                    "affected_resources": ["resource1", "resource2"],
                    "note": "No actual side effects occurred"
                }
            }
    
    async def _simulate_retrieval(self, input_data: Dict[str, Any], mode: ReplayMode) -> Dict[str, Any]:
        """Simulate a retrieval event during replay"""
        result_text = input_data.get("query", "retrieval query")
        if mode == ReplayMode.DRY_RUN:
            return {
                "type": "retrieval",
                "status": "success",
                "output": {
                    "result": f"[DRY RUN] Retrieved data for: {result_text[:100]}"
                }
            }
        return {
            "type": "retrieval",
            "status": "success",
            "output": {
                "result": f"[SIMULATION] Retrieved data for: {result_text[:100]}"
            }
        }

    async def _compare_outputs(self, original: Dict[str, Any], replay: Dict[str, Any]) -> Dict[str, Any]:
        """Compare original and replay outputs"""
        differences = []
        
        # Compare status
        if original.get("status") != replay.get("status"):
            differences.append({
                "field": "status",
                "original": original.get("status"),
                "replay": replay.get("status")
            })
        
        # Compare output content
        orig_output = original.get("output", {})
        replay_output = replay.get("output", {})
        
        if orig_output != replay_output:
            differences.append({
                "field": "output",
                "original": orig_output,
                "replay": replay_output
            })
        
        return {
            "match": len(differences) == 0,
            "differences": differences
        }
    
    async def _calculate_execution_differences(self, db: Session, execution_id: str) -> Dict[str, Any]:
        """Calculate overall execution differences"""
        steps = db.query(ReplayStep).filter(ReplayStep.execution_id == execution_id).all()
        
        total_steps = len(steps)
        matched_steps = sum(1 for step in steps if step.output_match is True)
        failed_steps = sum(1 for step in steps if step.status == StepStatus.FAILED)
        skipped_steps = sum(1 for step in steps if step.status == StepStatus.SKIPPED)
        
        return {
            "total_steps": total_steps,
            "matched_steps": matched_steps,
            "failed_steps": failed_steps,
            "skipped_steps": skipped_steps,
            "success_rate": (matched_steps / total_steps) * 100 if total_steps > 0 else 0
        }
    
    async def _wait_for_next_step(self, db: Session, execution_id: str):
        """Wait for manual intervention in step-by-step mode"""
        # In a real implementation, this would wait for user input
        # For now, just wait a bit
        await asyncio.sleep(1)
    
    async def get_replay_progress(self, db: Session, execution_id: str) -> Optional[ReplayProgress]:
        """Get real-time progress of replay execution"""
        execution = db.query(ReplayExecution).filter(ReplayExecution.id == execution_id).first()
        if not execution:
            return None
        
        progress_percentage = (execution.current_step / execution.total_steps) * 100 if execution.total_steps > 0 else 0
        
        return ReplayProgress(
            execution_id=execution.id,
            status=execution.status,
            current_step=execution.current_step,
            total_steps=execution.total_steps,
            progress_percentage=progress_percentage,
            estimated_remaining_time_ms=None  # Could calculate based on average step time
        )

# Global replay executor
replay_executor = ReplayExecutor()
