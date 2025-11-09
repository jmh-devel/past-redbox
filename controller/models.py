"""
Pydantic models for PAST-redbox API
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class InstanceStatus(str, Enum):
    """VM instance status"""
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


# Instance models
class InstanceCreate(BaseModel):
    """Request to create a new VM instance"""
    name: str = Field(..., description="Human-readable name for the instance")
    memory: Optional[int] = Field(4096, description="Memory in MB")
    cpus: Optional[int] = Field(4, description="Number of CPUs")


class Instance(BaseModel):
    """VM Instance"""
    id: str = Field(..., description="Unique instance ID")
    name: str = Field(..., description="Instance name")
    status: InstanceStatus = Field(..., description="Current status")
    ssh_port: int = Field(..., description="SSH port on host")
    memory: int = Field(..., description="Allocated memory in MB")
    cpus: int = Field(..., description="Allocated CPUs")
    created_at: datetime = Field(..., description="Creation timestamp")
    pid: Optional[int] = Field(None, description="QEMU process ID")


class InstanceResponse(Instance):
    """Instance response with additional metadata"""
    uptime: Optional[int] = Field(None, description="Uptime in seconds")


# Task models
class TaskCreate(BaseModel):
    """Request to create a new security testing task"""
    instance_id: str = Field(..., description="Target instance ID")
    target: str = Field(..., description="Target IP/hostname/CIDR")
    tool: str = Field(..., description="Tool to use (nmap, nuclei, etc.)")
    parameters: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Tool-specific parameters"
    )
    ai_plan: bool = Field(
        False,
        description="Use AI planner to devise multi-step approach"
    )
    confirmed: bool = Field(
        False,
        description="Explicit confirmation for destructive tools"
    )


class TaskResult(BaseModel):
    """Task execution result"""
    stdout: str = Field("", description="Standard output")
    stderr: str = Field("", description="Standard error")
    exit_code: int = Field(0, description="Exit code")
    command: str = Field("", description="Command executed")
    duration: float = Field(0.0, description="Execution time in seconds")
    raw_output: Optional[str] = Field(None, description="Raw tool output")
    parsed_output: Optional[Dict[str, Any]] = Field(
        None,
        description="Structured parsed output"
    )


class Task(BaseModel):
    """Security testing task"""
    id: str = Field(..., description="Unique task ID")
    instance_id: str = Field(..., description="Instance ID")
    target: str = Field(..., description="Target")
    tool: str = Field(..., description="Tool name")
    status: TaskStatus = Field(..., description="Current status")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    ai_plan: bool = Field(False)
    created_at: datetime = Field(..., description="Creation timestamp")
    started_at: Optional[datetime] = Field(None, description="Start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Completion timestamp")
    result: Optional[TaskResult] = Field(None, description="Execution result")
    error: Optional[str] = Field(None, description="Error message if failed")


class TaskResponse(Task):
    """Task response with additional metadata"""
    plan: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="AI-generated execution plan (if ai_plan=true)"
    )


# Health check
class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    timestamp: datetime = Field(..., description="Current timestamp")
    version: str = Field(..., description="API version")
    qemu_available: bool = Field(True, description="QEMU availability")
    instances_running: int = Field(0, description="Number of running instances")
