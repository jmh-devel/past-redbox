"""
QEMU/KVM VM Manager
Handles creation, management, and cleanup of VM instances
"""

import asyncio
import os
import subprocess
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime
import uuid

from .models import InstanceStatus

logger = logging.getLogger(__name__)


class QEMUManager:
    """Manages QEMU/KVM virtual machine instances"""
    
    def __init__(self, config: dict):
        self.config = config
        self.qemu_config = config.get("qemu", {})
        self.image_path = self.qemu_config.get("image_path", "./vm/images/past-kali.qcow2")
        self.ssh_port_start = self.qemu_config.get("ssh_forward_port_start", 23000)
        self.max_instances = self.qemu_config.get("max_instances", 5)
        self.run_dir = "./vm/run"
        
        # In-memory instance tracking
        self.instances: Dict[str, dict] = {}
        self.next_port = self.ssh_port_start
        
        # Ensure run directory exists
        os.makedirs(self.run_dir, exist_ok=True)
        
        # Load existing instances on startup
        asyncio.create_task(self._discover_instances())
    
    async def _discover_instances(self):
        """Discover and load existing running instances"""
        try:
            if not os.path.exists(self.run_dir):
                return
            
            for instance_id in os.listdir(self.run_dir):
                instance_dir = os.path.join(self.run_dir, instance_id)
                if not os.path.isdir(instance_dir):
                    continue
                
                pid_file = os.path.join(instance_dir, "qemu.pid")
                info_file = os.path.join(instance_dir, "info.json")
                
                if os.path.exists(pid_file) and os.path.exists(info_file):
                    with open(pid_file) as f:
                        pid = int(f.read().strip())
                    
                    # Check if process is still running
                    if self._is_process_running(pid):
                        with open(info_file) as f:
                            info = json.load(f)
                        
                        self.instances[instance_id] = info
                        logger.info(f"Discovered running instance: {instance_id}")
                    else:
                        logger.info(f"Found stale instance: {instance_id}, cleaning up")
                        await self._cleanup_instance_dir(instance_id)
        
        except Exception as e:
            logger.error(f"Error discovering instances: {e}")
    
    def _is_process_running(self, pid: int) -> bool:
        """Check if a process is running"""
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    
    def _get_next_port(self) -> int:
        """Allocate next available SSH port"""
        # Simple sequential allocation
        port = self.next_port
        self.next_port += 1
        return port
    
    async def create_instance(
        self,
        name: str,
        memory: Optional[int] = None,
        cpus: Optional[int] = None
    ) -> dict:
        """Create and start a new VM instance"""
        
        # Check max instances
        if len(self.instances) >= self.max_instances:
            raise Exception(f"Maximum number of instances ({self.max_instances}) reached")
        
        # Generate instance ID
        instance_id = f"past-{uuid.uuid4().hex[:8]}"
        
        # Use config defaults if not specified
        memory = memory or self.qemu_config.get("memory", 4096)
        cpus = cpus or self.qemu_config.get("cpus", 4)
        ssh_port = self._get_next_port()
        
        # Prepare run-qemu.sh command
        vm_script = "./vm/run-qemu.sh"
        
        if not os.path.exists(vm_script):
            raise Exception(f"VM script not found: {vm_script}")
        
        if not os.path.exists(self.image_path):
            raise Exception(f"VM image not found: {self.image_path}. Run 'make build-vm' first.")
        
        # Start VM
        logger.info(f"Starting VM instance {instance_id}")
        
        try:
            cmd = [
                vm_script,
                instance_id,
                "-p", str(ssh_port),
                "-m", str(memory),
                "-c", str(cpus)
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            logger.info(f"VM instance {instance_id} started: {result.stdout}")
            
            # Read PID
            pid_file = os.path.join(self.run_dir, instance_id, "qemu.pid")
            if os.path.exists(pid_file):
                with open(pid_file) as f:
                    pid = int(f.read().strip())
            else:
                pid = None
            
            # Store instance info
            instance_info = {
                "id": instance_id,
                "name": name,
                "status": InstanceStatus.RUNNING,
                "ssh_port": ssh_port,
                "memory": memory,
                "cpus": cpus,
                "created_at": datetime.utcnow().isoformat(),
                "pid": pid
            }
            
            self.instances[instance_id] = instance_info
            
            # Save instance info to disk
            info_file = os.path.join(self.run_dir, instance_id, "info.json")
            with open(info_file, 'w') as f:
                json.dump(instance_info, f, indent=2)
            
            return instance_info
        
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to start VM: {e.stderr}")
            raise Exception(f"Failed to start VM: {e.stderr}")
    
    async def list_instances(self) -> List[dict]:
        """List all running instances"""
        return list(self.instances.values())
    
    async def get_instance(self, instance_id: str) -> Optional[dict]:
        """Get instance details"""
        instance = self.instances.get(instance_id)
        
        if instance and instance.get("pid"):
            # Update status based on process
            if self._is_process_running(instance["pid"]):
                instance["status"] = InstanceStatus.RUNNING
            else:
                instance["status"] = InstanceStatus.STOPPED
        
        return instance
    
    async def delete_instance(self, instance_id: str):
        """Stop and remove an instance"""
        instance = self.instances.get(instance_id)
        
        if not instance:
            raise Exception(f"Instance {instance_id} not found")
        
        logger.info(f"Stopping instance {instance_id}")
        
        # Kill QEMU process
        pid = instance.get("pid")
        if pid and self._is_process_running(pid):
            try:
                os.kill(pid, 15)  # SIGTERM
                
                # Wait for graceful shutdown
                for _ in range(10):
                    await asyncio.sleep(1)
                    if not self._is_process_running(pid):
                        break
                
                # Force kill if still running
                if self._is_process_running(pid):
                    os.kill(pid, 9)  # SIGKILL
            
            except Exception as e:
                logger.error(f"Error killing process {pid}: {e}")
        
        # Cleanup
        await self._cleanup_instance_dir(instance_id)
        
        # Remove from tracking
        del self.instances[instance_id]
        
        logger.info(f"Instance {instance_id} deleted")
    
    async def _cleanup_instance_dir(self, instance_id: str):
        """Clean up instance directory"""
        instance_dir = os.path.join(self.run_dir, instance_id)
        
        if os.path.exists(instance_dir):
            import shutil
            try:
                shutil.rmtree(instance_dir)
                logger.info(f"Cleaned up instance directory: {instance_dir}")
            except Exception as e:
                logger.error(f"Failed to cleanup instance directory: {e}")
    
    async def cleanup(self):
        """Cleanup all instances on shutdown"""
        logger.info("Cleaning up all instances...")
        
        for instance_id in list(self.instances.keys()):
            try:
                await self.delete_instance(instance_id)
            except Exception as e:
                logger.error(f"Error cleaning up instance {instance_id}: {e}")
