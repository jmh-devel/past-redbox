"""
Policy Enforcer
Validates targets and enforces security policies
"""

import os
import ipaddress
import logging
from typing import List, Set
import re

logger = logging.getLogger(__name__)


class PolicyEnforcer:
    """Enforces security policies for target validation"""
    
    def __init__(self, config: dict):
        self.config = config
        self.policy_config = config.get("policy", {})
        
        self.allowed_targets_file = self.policy_config.get(
            "allowed_targets_file",
            "./policy/allowed_targets.txt"
        )
        self.block_private_ranges = self.policy_config.get("block_private_ranges", False)
        self.block_localhost = self.policy_config.get("block_localhost", True)
        self.require_confirmation_for_exploits = self.policy_config.get(
            "require_confirmation_for_exploits",
            True
        )
        
        # Load allowed targets
        self.allowed_targets = self._load_allowed_targets()
        
        # Tools requiring explicit confirmation
        self.destructive_tools = {
            "sqlmap",
            "metasploit",
            "msfconsole",
            "exploit"
        }
    
    def _load_allowed_targets(self) -> Set[str]:
        """Load allowed targets from file"""
        targets = set()
        
        if not os.path.exists(self.allowed_targets_file):
            logger.warning(f"Allowed targets file not found: {self.allowed_targets_file}")
            logger.warning("No targets will be allowed. Create this file and add authorized targets.")
            return targets
        
        try:
            with open(self.allowed_targets_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    
                    # Skip comments and empty lines
                    if not line or line.startswith('#'):
                        continue
                    
                    targets.add(line)
            
            logger.info(f"Loaded {len(targets)} allowed targets from {self.allowed_targets_file}")
        
        except Exception as e:
            logger.error(f"Error loading allowed targets: {e}")
        
        return targets
    
    def validate_target(self, target: str) -> bool:
        """Validate if a target is allowed"""
        
        # Check if target is in explicit allowlist
        if target in self.allowed_targets:
            logger.info(f"Target {target} found in allowed targets")
            return True
        
        # Try to parse as IP address
        try:
            ip = ipaddress.ip_address(target)
            
            # Check localhost blocking
            if self.block_localhost and ip.is_loopback:
                logger.warning(f"Target {target} blocked: localhost access disabled")
                return False
            
            # Check private range blocking
            if self.block_private_ranges and ip.is_private:
                logger.warning(f"Target {target} blocked: private IP ranges disabled")
                return False
            
            # Check if IP is in any allowed CIDR ranges
            for allowed_target in self.allowed_targets:
                try:
                    network = ipaddress.ip_network(allowed_target, strict=False)
                    if ip in network:
                        logger.info(f"Target {target} matches allowed network {allowed_target}")
                        return True
                except ValueError:
                    # Not a network, continue
                    continue
        
        except ValueError:
            # Not an IP address, might be hostname
            # Check if hostname matches any pattern
            for allowed_target in self.allowed_targets:
                # Simple wildcard matching
                pattern = allowed_target.replace('.', r'\.').replace('*', '.*')
                if re.match(f"^{pattern}$", target):
                    logger.info(f"Target {target} matches pattern {allowed_target}")
                    return True
        
        logger.warning(f"Target {target} not found in allowed targets")
        return False
    
    def get_allowed_targets(self) -> List[str]:
        """Get list of allowed targets"""
        return sorted(list(self.allowed_targets))
    
    def get_tools_requiring_confirmation(self) -> Set[str]:
        """Get set of tools requiring explicit confirmation"""
        if self.require_confirmation_for_exploits:
            return self.destructive_tools
        return set()
    
    def reload_targets(self):
        """Reload allowed targets from file"""
        logger.info("Reloading allowed targets...")
        self.allowed_targets = self._load_allowed_targets()
