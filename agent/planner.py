"""
AI Task Planner
Generates multi-step execution plans using LLM
"""

import os
import logging
from typing import Dict, List, Any, Optional
import httpx
import json

logger = logging.getLogger(__name__)


class TaskPlanner:
    """AI-powered task planning"""
    
    def __init__(self):
        # LLM configuration from environment
        self.provider = os.getenv("PAST_LLM_PROVIDER", "openai")
        self.api_key = os.getenv("PAST_LLM_API_KEY", "")
        self.base_url = os.getenv("PAST_LLM_BASE_URL", "https://api.openai.com/v1")
        self.model = os.getenv("PAST_LLM_MODEL", "gpt-4o-mini")
        self.enabled = self.api_key != ""
        
        if not self.enabled:
            logger.warning("LLM API key not configured, AI planning disabled")
    
    async def generate_plan(
        self,
        target: str,
        tool: str,
        parameters: Dict[str, Any]
    ) -> Optional[List[Dict[str, Any]]]:
        """Generate execution plan using LLM"""
        
        if not self.enabled:
            logger.warning("AI planning disabled, returning single-step plan")
            return [{
                "tool": tool,
                "parameters": parameters,
                "critical": True
            }]
        
        try:
            prompt = self._build_planning_prompt(target, tool, parameters)
            
            plan = await self._call_llm(prompt)
            
            logger.info(f"Generated plan with {len(plan)} steps")
            
            return plan
        
        except Exception as e:
            logger.error(f"Failed to generate plan: {e}")
            # Fallback to single-step
            return [{
                "tool": tool,
                "parameters": parameters,
                "critical": True
            }]
    
    def _build_planning_prompt(
        self,
        target: str,
        tool: str,
        parameters: Dict[str, Any]
    ) -> str:
        """Build prompt for LLM"""
        
        return f"""You are a security testing assistant. Generate a step-by-step plan for testing the target.

CRITICAL CONSTRAINTS:
- This is for AUTHORIZED security testing ONLY
- Target: {target}
- Primary tool requested: {tool}
- Only suggest read-only reconnaissance techniques
- No exploitation, persistence, or data exfiltration
- Stay within ethical pentesting boundaries

Generate a plan as a JSON array of steps:
[
  {{
    "tool": "tool_name",
    "parameters": {{}},
    "rationale": "why this step",
    "critical": true/false
  }}
]

Available tools: nmap, nuclei, nikto, ffuf, gobuster

Keep the plan focused and efficient (3-5 steps maximum).
"""
    
    async def _call_llm(self, prompt: str) -> List[Dict[str, Any]]:
        """Call LLM API"""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a security testing assistant. You only suggest authorized, read-only reconnaissance techniques. Never suggest exploitation or illegal activities."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 2000
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30.0
            )
            
            response.raise_for_status()
            
            result = response.json()
            
            # Extract plan from response
            content = result["choices"][0]["message"]["content"]
            
            # Parse JSON from markdown if needed
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            plan = json.loads(content)
            
            # Validate plan format
            if not isinstance(plan, list):
                raise Exception("Plan must be a list")
            
            for step in plan:
                if "tool" not in step:
                    raise Exception("Each step must have a 'tool' field")
            
            return plan
