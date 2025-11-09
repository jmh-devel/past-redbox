"""
PAST-redbox Controller
FastAPI-based host controller for managing VMs and security testing tasks
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from contextlib import asynccontextmanager
import yaml
import os
import logging
from typing import List, Optional
from datetime import datetime

from .models import (
    Instance, InstanceCreate, InstanceResponse,
    Task, TaskCreate, TaskResponse, TaskStatus,
    HealthResponse
)
from .qemu_manager import QEMUManager
from .agent_client import AgentClient
from .policy import PolicyEnforcer
from .config import load_config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global managers
qemu_manager: Optional[QEMUManager] = None
agent_client: Optional[AgentClient] = None
policy_enforcer: Optional[PolicyEnforcer] = None
config: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    global qemu_manager, agent_client, policy_enforcer, config
    
    # Startup
    logger.info("Starting PAST-redbox controller...")
    
    # Load configuration
    config_path = os.getenv("PAST_CONFIG_PATH", "./past.config.yaml")
    config = load_config(config_path)
    
    # Initialize managers
    qemu_manager = QEMUManager(config)
    agent_client = AgentClient(config)
    policy_enforcer = PolicyEnforcer(config)
    
    logger.info("Controller started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down controller...")
    if qemu_manager:
        await qemu_manager.cleanup()
    logger.info("Controller shut down")


app = FastAPI(
    title="PAST-redbox Controller API",
    description="Penetration And Security Tester - AI-driven Kali redbox VM orchestration",
    version="0.1.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.get("controller", {}).get("cors_origins", ["*"]),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check
@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        version="0.1.0"
    )


# Instance management endpoints
@app.post("/api/v1/instances", response_model=InstanceResponse, tags=["Instances"])
async def create_instance(instance: InstanceCreate):
    """Start a new VM instance"""
    try:
        logger.info(f"Creating instance: {instance.name}")
        result = await qemu_manager.create_instance(
            name=instance.name,
            memory=instance.memory,
            cpus=instance.cpus
        )
        return InstanceResponse(**result)
    except Exception as e:
        logger.error(f"Failed to create instance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/instances", response_model=List[InstanceResponse], tags=["Instances"])
async def list_instances():
    """List all running instances"""
    try:
        instances = await qemu_manager.list_instances()
        return [InstanceResponse(**inst) for inst in instances]
    except Exception as e:
        logger.error(f"Failed to list instances: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/instances/{instance_id}", response_model=InstanceResponse, tags=["Instances"])
async def get_instance(instance_id: str):
    """Get details of a specific instance"""
    try:
        instance = await qemu_manager.get_instance(instance_id)
        if not instance:
            raise HTTPException(status_code=404, detail="Instance not found")
        return InstanceResponse(**instance)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get instance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/instances/{instance_id}", tags=["Instances"])
async def delete_instance(instance_id: str):
    """Stop and remove an instance"""
    try:
        logger.info(f"Deleting instance: {instance_id}")
        await qemu_manager.delete_instance(instance_id)
        return {"status": "success", "message": f"Instance {instance_id} deleted"}
    except Exception as e:
        logger.error(f"Failed to delete instance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Task management endpoints
@app.post("/api/v1/tasks", response_model=TaskResponse, tags=["Tasks"])
async def create_task(task: TaskCreate):
    """Submit a new security testing task"""
    try:
        # Validate instance exists
        instance = await qemu_manager.get_instance(task.instance_id)
        if not instance:
            raise HTTPException(status_code=404, detail="Instance not found")
        
        # Policy enforcement - validate target
        if not policy_enforcer.validate_target(task.target):
            raise HTTPException(
                status_code=403,
                detail=f"Target {task.target} is not in allowed targets list"
            )
        
        # Check if tool requires confirmation
        if task.tool in policy_enforcer.get_tools_requiring_confirmation():
            if not task.confirmed:
                raise HTTPException(
                    status_code=400,
                    detail=f"Tool '{task.tool}' requires explicit confirmation. Set 'confirmed': true"
                )
        
        # Submit task to agent
        logger.info(f"Creating task for instance {task.instance_id}: {task.tool} -> {task.target}")
        result = await agent_client.submit_task(
            instance_id=task.instance_id,
            target=task.target,
            tool=task.tool,
            parameters=task.parameters or {},
            ai_plan=task.ai_plan
        )
        
        return TaskResponse(**result)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/tasks/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def get_task(task_id: str):
    """Get task status and results"""
    try:
        task = await agent_client.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        return TaskResponse(**task)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/tasks", response_model=List[TaskResponse], tags=["Tasks"])
async def list_tasks(instance_id: Optional[str] = None):
    """List all tasks, optionally filtered by instance"""
    try:
        tasks = await agent_client.list_tasks(instance_id=instance_id)
        return [TaskResponse(**task) for task in tasks]
    except Exception as e:
        logger.error(f"Failed to list tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/tasks/{task_id}", tags=["Tasks"])
async def cancel_task(task_id: str):
    """Cancel a running task"""
    try:
        await agent_client.cancel_task(task_id)
        return {"status": "success", "message": f"Task {task_id} cancelled"}
    except Exception as e:
        logger.error(f"Failed to cancel task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Policy endpoints
@app.get("/api/v1/policy/targets", tags=["Policy"])
async def get_allowed_targets():
    """Get list of allowed targets"""
    try:
        targets = policy_enforcer.get_allowed_targets()
        return {"targets": targets}
    except Exception as e:
        logger.error(f"Failed to get allowed targets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/policy/validate", tags=["Policy"])
async def validate_target(target: dict):
    """Validate if a target is allowed"""
    target_str = target.get("target")
    if not target_str:
        raise HTTPException(status_code=400, detail="Target required")
    
    is_valid = policy_enforcer.validate_target(target_str)
    return {
        "target": target_str,
        "allowed": is_valid,
        "reason": "Target is in allowed list" if is_valid else "Target not in allowed list"
    }


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
