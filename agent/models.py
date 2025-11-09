"""
Agent Models
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from enum import Enum


class TaskStatus(str, Enum):
    """Task status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskRequest(BaseModel):
    """Task execution request"""
    id: str = Field(..., description="Task ID")
    target: str = Field(..., description="Target IP/hostname")
    tool: str = Field(..., description="Tool to execute")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    ai_plan: bool = Field(False, description="Use AI planner")


class TaskResult(BaseModel):
    """Task execution result"""
    stdout: str
    stderr: str
    exit_code: int
    command: str
    duration: float
    raw_output: Optional[str] = None
    parsed_output: Optional[Dict[str, Any]] = None


class TaskResponse(BaseModel):
    """Task response"""
    id: str
    status: TaskStatus
    result: Optional[TaskResult] = None
    error: Optional[str] = None
    plan: Optional[List[Dict[str, Any]]] = None


class TaskStatusResponse(BaseModel):
    """Task status response"""
    id: str
    status: TaskStatus
    progress: Optional[float] = None
    current_step: Optional[str] = None
