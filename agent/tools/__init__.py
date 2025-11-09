"""
Security Tool Wrappers
Safely wraps command-line security tools
"""

from typing import Dict, Any
import shlex


class ToolExecutor:
    """Base class for tool executors"""
    
    def build_command(self, target: str, parameters: Dict[str, Any]) -> str:
        """Build command string"""
        raise NotImplementedError
    
    def parse_output(self, output: str) -> Dict[str, Any]:
        """Parse tool output"""
        return {"raw": output}


class NmapExecutor(ToolExecutor):
    """Nmap tool executor"""
    
    def build_command(self, target: str, parameters: Dict[str, Any]) -> str:
        flags = parameters.get("flags", "-sV -sC")
        ports = parameters.get("ports", "")
        
        # Sanitize inputs
        target = shlex.quote(target)
        
        cmd = f"nmap {flags}"
        if ports:
            cmd += f" -p {ports}"
        cmd += f" {target} -oX -"  # XML output to stdout
        
        return cmd
    
    def parse_output(self, output: str) -> Dict[str, Any]:
        """Parse nmap XML output"""
        # In production, would use python-nmap or xml parsing
        return {
            "tool": "nmap",
            "raw_output": output[:1000],  # Truncate for summary
            "parsed": "XML parsing not implemented in this version"
        }


class NucleiExecutor(ToolExecutor):
    """Nuclei tool executor"""
    
    def build_command(self, target: str, parameters: Dict[str, Any]) -> str:
        templates = parameters.get("templates", "")
        severity = parameters.get("severity", "")
        
        target = shlex.quote(target)
        
        cmd = f"nuclei -u {target} -json"
        if templates:
            cmd += f" -t {templates}"
        if severity:
            cmd += f" -severity {severity}"
        
        return cmd
    
    def parse_output(self, output: str) -> Dict[str, Any]:
        """Parse nuclei JSON output"""
        import json
        
        findings = []
        for line in output.split('\n'):
            if line.strip():
                try:
                    findings.append(json.loads(line))
                except:
                    pass
        
        return {
            "tool": "nuclei",
            "findings_count": len(findings),
            "findings": findings
        }


class FfufExecutor(ToolExecutor):
    """Ffuf tool executor"""
    
    def build_command(self, target: str, parameters: Dict[str, Any]) -> str:
        wordlist = parameters.get("wordlist", "/usr/share/seclists/Discovery/Web-Content/common.txt")
        extensions = parameters.get("extensions", "")
        rate = parameters.get("rate", "100")
        
        target = shlex.quote(target)
        
        cmd = f"ffuf -u {target} -w {wordlist} -rate {rate} -json"
        if extensions:
            cmd += f" -e {extensions}"
        
        return cmd


class NiktoExecutor(ToolExecutor):
    """Nikto tool executor"""
    
    def build_command(self, target: str, parameters: Dict[str, Any]) -> str:
        port = parameters.get("port", "80")
        ssl = parameters.get("ssl", False)
        
        target = shlex.quote(target)
        
        cmd = f"nikto -h {target} -port {port} -Format txt"
        if ssl:
            cmd += " -ssl"
        
        return cmd


class GobusterExecutor(ToolExecutor):
    """Gobuster tool executor"""
    
    def build_command(self, target: str, parameters: Dict[str, Any]) -> str:
        wordlist = parameters.get("wordlist", "/usr/share/seclists/Discovery/Web-Content/common.txt")
        extensions = parameters.get("extensions", "")
        
        target = shlex.quote(target)
        
        cmd = f"gobuster dir -u {target} -w {wordlist} -q"
        if extensions:
            cmd += f" -x {extensions}"
        
        return cmd


# Tool registry
TOOL_REGISTRY = {
    "nmap": NmapExecutor(),
    "nuclei": NucleiExecutor(),
    "ffuf": FfufExecutor(),
    "nikto": NiktoExecutor(),
    "gobuster": GobusterExecutor()
}
