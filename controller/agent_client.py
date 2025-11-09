"""
Agent Client
Communicates with the in-VM agent to submit and monitor tasks
"""

import asyncio
import json
import logging
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime
import paramiko

from .models import TaskStatus

logger = logging.getLogger(__name__)


class AgentClient:
    """Client for communicating with in-VM security testing agent"""
    
    def __init__(self, config: dict):
        self.config = config
        self.agent_config = config.get("agent", {})
        self.ssh_user = self.agent_config.get("ssh_user", "kali")
        self.ssh_key_path = self.agent_config.get("ssh_key_path", "./vm/keys/past_kali")
        self.communication_method = self.agent_config.get("communication_method", "ssh")
        self.results_path = self.agent_config.get("results_path", "./results")
        
        # In-memory task tracking
        self.tasks: Dict[str, dict] = {}
        
        # Ensure results directory exists
        import os
        os.makedirs(self.results_path, exist_ok=True)
    
    def _get_ssh_client(self, instance_id: str, ssh_port: int) -> paramiko.SSHClient:
        """Create SSH client for instance"""
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            client.connect(
                hostname="localhost",
                port=ssh_port,
                username=self.ssh_user,
                key_filename=self.ssh_key_path,
                timeout=10,
                banner_timeout=10
            )
            return client
        except Exception as e:
            logger.error(f"Failed to connect to instance {instance_id}: {e}")
            raise Exception(f"Failed to connect to VM: {e}")
    
    async def submit_task(
        self,
        instance_id: str,
        target: str,
        tool: str,
        parameters: Dict[str, Any],
        ai_plan: bool = False
    ) -> dict:
        """Submit a task to the agent"""
        
        # Generate task ID
        task_id = f"task-{uuid.uuid4().hex[:8]}"
        
        # Create task record
        task = {
            "id": task_id,
            "instance_id": instance_id,
            "target": target,
            "tool": tool,
            "status": TaskStatus.PENDING,
            "parameters": parameters,
            "ai_plan": ai_plan,
            "created_at": datetime.utcnow().isoformat(),
            "started_at": None,
            "completed_at": None,
            "result": None,
            "error": None
        }
        
        self.tasks[task_id] = task
        
        # Start task execution asynchronously
        asyncio.create_task(self._execute_task(task_id))
        
        return task
    
    async def _execute_task(self, task_id: str):
        """Execute a task (runs in background)"""
        task = self.tasks[task_id]
        
        try:
            task["status"] = TaskStatus.RUNNING
            task["started_at"] = datetime.utcnow().isoformat()
            
            # Get instance info (need SSH port)
            # In real implementation, would query QEMUManager
            # For now, assume port mapping
            from .qemu_manager import QEMUManager
            # This is a simplification - in practice would inject dependencies properly
            
            logger.info(f"Executing task {task_id}: {task['tool']} -> {task['target']}")
            
            # Build command based on tool
            command = self._build_tool_command(
                tool=task["tool"],
                target=task["target"],
                parameters=task["parameters"]
            )
            
            # Execute via SSH (simplified)
            # In production, would use proper SSH connection with instance port
            result = await self._execute_command_ssh(task["instance_id"], command)
            
            task["status"] = TaskStatus.COMPLETED
            task["completed_at"] = datetime.utcnow().isoformat()
            task["result"] = result
            
            # Save result to disk
            await self._save_task_result(task_id, task)
            
            logger.info(f"Task {task_id} completed successfully")
        
        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            task["status"] = TaskStatus.FAILED
            task["error"] = str(e)
            task["completed_at"] = datetime.utcnow().isoformat()
    
    def _build_tool_command(self, tool: str, target: str, parameters: Dict[str, Any]) -> str:
        """Build tool command based on tool name and parameters"""
        
        commands = {
            "nmap": self._build_nmap_command,
            "nuclei": self._build_nuclei_command,
            "ffuf": self._build_ffuf_command,
            "nikto": self._build_nikto_command,
        }
        
        builder = commands.get(tool)
        if not builder:
            raise Exception(f"Unknown tool: {tool}")
        
        return builder(target, parameters)
    
    def _build_nmap_command(self, target: str, params: Dict[str, Any]) -> str:
        """Build nmap command"""
        flags = params.get("flags", "-sV -sC")
        ports = params.get("ports", "")
        
        cmd = f"nmap {flags}"
        if ports:
            cmd += f" -p {ports}"
        cmd += f" {target}"
        
        return cmd
    
    def _build_nuclei_command(self, target: str, params: Dict[str, Any]) -> str:
        """Build nuclei command"""
        templates = params.get("templates", "")
        severity = params.get("severity", "")
        
        cmd = f"nuclei -u {target}"
        if templates:
            cmd += f" -t {templates}"
        if severity:
            cmd += f" -severity {severity}"
        
        return cmd
    
    def _build_ffuf_command(self, target: str, params: Dict[str, Any]) -> str:
        """Build ffuf command"""
        wordlist = params.get("wordlist", "/usr/share/seclists/Discovery/Web-Content/common.txt")
        extensions = params.get("extensions", "")
        
        cmd = f"ffuf -u {target}/FUZZ -w {wordlist}"
        if extensions:
            cmd += f" -e {extensions}"
        
        return cmd
    
    def _build_nikto_command(self, target: str, params: Dict[str, Any]) -> str:
        """Build nikto command"""
        port = params.get("port", "80")
        ssl = params.get("ssl", False)
        
        cmd = f"nikto -h {target} -port {port}"
        if ssl:
            cmd += " -ssl"
        
        return cmd
    
    async def _execute_command_ssh(self, instance_id: str, command: str) -> dict:
        """Execute command on VM via SSH"""
        
        # This is a placeholder - in real implementation would:
        # 1. Get instance SSH port from QEMUManager
        # 2. Establish SSH connection
        # 3. Execute command
        # 4. Capture output
        
        # For now, return mock result
        logger.info(f"Would execute on {instance_id}: {command}")
        
        # Simulate execution
        await asyncio.sleep(2)
        
        return {
            "stdout": f"Mock output for: {command}",
            "stderr": "",
            "exit_code": 0,
            "command": command,
            "duration": 2.0,
            "raw_output": "Mock scan results...",
            "parsed_output": {"status": "completed", "findings": []}
        }
    
    async def _save_task_result(self, task_id: str, task: dict):
        """Save task result to disk"""
        import os
        
        result_file = os.path.join(self.results_path, f"{task_id}.json")
        
        with open(result_file, 'w') as f:
            json.dump(task, f, indent=2)
        
        logger.info(f"Task result saved: {result_file}")
    
    async def get_task(self, task_id: str) -> Optional[dict]:
        """Get task by ID"""
        return self.tasks.get(task_id)
    
    async def list_tasks(self, instance_id: Optional[str] = None) -> List[dict]:
        """List all tasks, optionally filtered by instance"""
        tasks = list(self.tasks.values())
        
        if instance_id:
            tasks = [t for t in tasks if t["instance_id"] == instance_id]
        
        return tasks
    
    async def cancel_task(self, task_id: str):
        """Cancel a running task"""
        task = self.tasks.get(task_id)
        
        if not task:
            raise Exception(f"Task {task_id} not found")
        
        if task["status"] not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
            raise Exception(f"Task {task_id} is not running")
        
        # In real implementation, would kill the process
        task["status"] = TaskStatus.CANCELLED
        task["completed_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"Task {task_id} cancelled")
