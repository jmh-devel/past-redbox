"""
Task Runner
Executes security tools safely and captures results
"""

import asyncio
import subprocess
import time
import logging
from typing import Dict, Optional, List, Any
import json

from .models import TaskStatus
from .tools import TOOL_REGISTRY

logger = logging.getLogger(__name__)


class TaskRunner:
    """Executes security testing tasks"""
    
    def __init__(self):
        self.running_tasks: Dict[str, dict] = {}
        self.timeout_default = 3600  # 1 hour
    
    async def execute_task(
        self,
        task_id: str,
        target: str,
        tool: str,
        parameters: Dict[str, Any],
        plan: Optional[List[Dict[str, Any]]] = None
    ) -> dict:
        """Execute a security testing task"""
        
        start_time = time.time()
        
        try:
            # Track task
            self.running_tasks[task_id] = {
                "status": TaskStatus.RUNNING,
                "start_time": start_time
            }
            
            # If there's a plan, execute steps sequentially
            if plan:
                result = await self._execute_plan(task_id, target, plan)
            else:
                # Execute single tool
                result = await self._execute_tool(task_id, target, tool, parameters)
            
            duration = time.time() - start_time
            
            # Update task status
            self.running_tasks[task_id]["status"] = TaskStatus.COMPLETED
            
            return {
                "status": TaskStatus.COMPLETED,
                "result": {
                    **result,
                    "duration": duration
                }
            }
        
        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            
            self.running_tasks[task_id]["status"] = TaskStatus.FAILED
            
            return {
                "status": TaskStatus.FAILED,
                "error": str(e)
            }
    
    async def _execute_tool(
        self,
        task_id: str,
        target: str,
        tool: str,
        parameters: Dict[str, Any]
    ) -> dict:
        """Execute a single tool"""
        
        # Get tool executor from registry
        tool_executor = TOOL_REGISTRY.get(tool)
        
        if not tool_executor:
            raise Exception(f"Unknown tool: {tool}")
        
        logger.info(f"Executing {tool} against {target}")
        
        # Build command
        command = tool_executor.build_command(target, parameters)
        
        # Execute command
        result = await self._run_command(command)
        
        # Parse output if tool has parser
        parsed_output = None
        if hasattr(tool_executor, 'parse_output'):
            try:
                parsed_output = tool_executor.parse_output(result["stdout"])
            except Exception as e:
                logger.warning(f"Failed to parse {tool} output: {e}")
        
        result["parsed_output"] = parsed_output
        
        return result
    
    async def _execute_plan(
        self,
        task_id: str,
        target: str,
        plan: List[Dict[str, Any]]
    ) -> dict:
        """Execute a multi-step plan"""
        
        results = []
        
        for step in plan:
            logger.info(f"Executing plan step: {step['tool']}")
            
            result = await self._execute_tool(
                task_id=task_id,
                target=target,
                tool=step["tool"],
                parameters=step.get("parameters", {})
            )
            
            results.append({
                "step": step,
                "result": result
            })
            
            # If step failed and marked as critical, stop
            if result.get("exit_code", 0) != 0 and step.get("critical", False):
                logger.error(f"Critical step {step['tool']} failed, stopping plan execution")
                break
        
        return {
            "stdout": json.dumps(results, indent=2),
            "stderr": "",
            "exit_code": 0,
            "command": "multi-step plan",
            "raw_output": json.dumps(results),
            "parsed_output": results
        }
    
    async def _run_command(self, command: str) -> dict:
        """Run a shell command safely"""
        
        logger.info(f"Running command: {command}")
        
        start_time = time.time()
        
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                limit=1024*1024*10  # 10MB buffer
            )
            
            # Wait with timeout
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=self.timeout_default
                )
            except asyncio.TimeoutError:
                process.kill()
                raise Exception(f"Command timed out after {self.timeout_default} seconds")
            
            duration = time.time() - start_time
            
            return {
                "stdout": stdout.decode('utf-8', errors='replace'),
                "stderr": stderr.decode('utf-8', errors='replace'),
                "exit_code": process.returncode or 0,
                "command": command,
                "duration": duration,
                "raw_output": stdout.decode('utf-8', errors='replace')
            }
        
        except Exception as e:
            logger.error(f"Command execution failed: {e}")
            raise
    
    async def get_task_status(self, task_id: str) -> Optional[dict]:
        """Get task status"""
        return self.running_tasks.get(task_id)
    
    async def cleanup(self):
        """Cleanup running tasks"""
        logger.info("Cleaning up running tasks...")
        # In production, would terminate running processes
