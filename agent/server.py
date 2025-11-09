"""
PAST Agent - In-VM Security Testing Agent
HTTP server that receives and executes security testing tasks
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
import logging
from typing import Optional
from datetime import datetime

from .models import TaskRequest, TaskResponse, TaskStatusResponse
from .runner import TaskRunner
from .planner import TaskPlanner

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global components
task_runner: Optional[TaskRunner] = None
task_planner: Optional[TaskPlanner] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown"""
    global task_runner, task_planner
    
    logger.info("Starting PAST agent...")
    
    task_runner = TaskRunner()
    task_planner = TaskPlanner()
    
    logger.info("PAST agent started successfully")
    
    yield
    
    logger.info("Shutting down PAST agent...")
    if task_runner:
        await task_runner.cleanup()


app = FastAPI(
    title="PAST Agent",
    description="In-VM Security Testing Agent",
    version="0.1.0",
    lifespan=lifespan
)


@app.get("/health")
async def health():
    """Health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0"
    }


@app.post("/task", response_model=TaskResponse)
async def create_task(request: TaskRequest):
    """Submit a new task"""
    try:
        logger.info(f"Received task: {request.tool} -> {request.target}")
        
        # If AI planning is requested, generate plan
        plan = None
        if request.ai_plan:
            logger.info("Generating AI execution plan...")
            plan = await task_planner.generate_plan(
                target=request.target,
                tool=request.tool,
                parameters=request.parameters
            )
        
        # Execute task
        result = await task_runner.execute_task(
            task_id=request.id,
            target=request.target,
            tool=request.tool,
            parameters=request.parameters,
            plan=plan
        )
        
        return TaskResponse(
            id=request.id,
            status=result["status"],
            result=result.get("result"),
            error=result.get("error"),
            plan=plan
        )
    
    except Exception as e:
        logger.error(f"Task execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/task/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """Get task status"""
    try:
        status = await task_runner.get_task_status(task_id)
        
        if not status:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return TaskStatusResponse(**status)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8080,
        log_level="info"
    )
