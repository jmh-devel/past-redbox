# GitHub Copilot Instructions for PAST-redbox

## Project Overview

**PAST-redbox** (Penetration And Security Tester) is an AI-driven Kali Linux "redbox" VM orchestration system designed EXCLUSIVELY for authorized security testing and penetration testing in controlled lab environments.

### Core Purpose
- Provide reproducible, isolated QEMU/KVM-based Kali Linux VMs pre-configured with security tools
- Offer a host-side REST API for VM lifecycle management and task orchestration
- Enable in-VM agent for safe security tool execution with audit logging
- Support AI-powered test planning using external LLM providers
- Enforce strict policy controls and target allowlisting

### Critical Constraints
⚠️ **LAWFUL USE ONLY** ⚠️
- This system is designed for authorized testing of systems you own or have explicit written permission to test
- Never assist with unauthorized access, illegal activities, or malicious use
- All features must enforce policy checks and audit logging
- AI planning must only suggest read-only reconnaissance techniques

---

## Project Structure

```
past-redbox/
├── vm/                   # QEMU/Kali VM build and runtime
│   ├── build-kali.sh     # VM image builder
│   ├── run-qemu.sh       # VM instance launcher
│   ├── images/           # qcow2 VM images
│   ├── keys/             # SSH keys for VM access
│   └── run/              # Runtime VM instances
│
├── controller/           # Host-side FastAPI controller
│   ├── main.py           # API entrypoint
│   ├── qemu_manager.py   # VM lifecycle management
│   ├── agent_client.py   # Communication with in-VM agent
│   ├── policy.py         # Target validation & policy enforcement
│   ├── models.py         # Pydantic data models
│   ├── config.py         # Configuration loader
│   └── tests/            # Unit tests
│
├── agent/                # In-VM Python agent
│   ├── server.py         # FastAPI server (runs in VM)
│   ├── runner.py         # Tool execution orchestration
│   ├── planner.py        # AI-powered multi-step planning
│   ├── models.py         # Agent data models
│   ├── tools/            # Security tool wrappers
│   │   └── __init__.py   # nmap, nuclei, ffuf, etc.
│   └── systemd/          # Systemd service file
│
├── web-ui/               # React + Vite + Tailwind dashboard
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── api/          # API client
│   │   └── App.tsx       # Main app
│   └── Dockerfile
│
├── docs/                 # Documentation
│   ├── ARCHITECTURE.md
│   ├── USAGE.md
│   └── SECURITY_MODEL.md
│
├── scripts/              # Utility scripts
│   ├── gen-ssh-keys.sh
│   ├── check-deps.sh
│   └── dev-seed.sh
│
├── policy/               # Security policies
│   └── allowed_targets.example.txt
│
├── past.config.example.yaml  # Configuration template
├── docker-compose.yml
├── Makefile
└── README.md
```

---

## Architecture

### Data Flow
```
User → Web UI → Controller API → QEMU Manager → Kali VM → Agent → Security Tools
                                    ↓
                                Policy Enforcer (validates targets)
                                    ↓
                                Audit Logger (logs all actions)
```

### Components

#### 1. Controller (Host-Side API)
- **Technology**: FastAPI + uvicorn
- **Responsibilities**:
  - VM instance lifecycle (create, start, stop, list)
  - Task submission and status tracking
  - Policy enforcement (target validation)
  - Audit logging
  - Communication bridge to in-VM agent

**Key Files**:
- `controller/main.py`: FastAPI app with endpoints
- `controller/qemu_manager.py`: Spawns/manages QEMU processes via `vm/run-qemu.sh`
- `controller/agent_client.py`: SSH or HTTP communication with agent
- `controller/policy.py`: Validates targets against `policy/allowed_targets.txt`

**API Endpoints**:
- `POST /api/v1/instances` - Create VM
- `GET  /api/v1/instances` - List VMs
- `DELETE /api/v1/instances/{id}` - Stop VM
- `POST /api/v1/tasks` - Submit security task
- `GET  /api/v1/tasks/{id}` - Get task status/results

#### 2. Agent (In-VM)
- **Technology**: FastAPI (lightweight server)
- **Responsibilities**:
  - Receive task requests from controller
  - Execute security tools (nmap, nuclei, ffuf, etc.)
  - Optionally use AI planner for multi-step workflows
  - Return structured results

**Key Files**:
- `agent/server.py`: HTTP server listening on VM
- `agent/runner.py`: Executes tools via subprocess, captures output
- `agent/planner.py`: Calls external LLM to generate execution plans
- `agent/tools/`: Wrappers for each security tool with command builders

#### 3. VM Image
- **Base**: Kali Linux cloud image
- **Tools**: nmap, masscan, nikto, nuclei, ffuf, sqlmap, metasploit, john, hydra, wordlists
- **Build**: `vm/build-kali.sh` uses `virt-customize` to inject packages and agent
- **Runtime**: `vm/run-qemu.sh` spawns instance with KVM acceleration (if available)

#### 4. Web UI
- **Technology**: React + Vite + Tailwind CSS
- **Features**:
  - Dashboard showing running instances
  - Task submission interface
  - Real-time results viewer
  - Lawful use disclaimer banner

---

## Key Concepts

### 1. Policy Enforcement
**Location**: `controller/policy.py`

Validates all targets before ANY tool execution:
- Checks against `policy/allowed_targets.txt`
- Supports: exact IPs, CIDR ranges, hostnames, wildcards (`*.example.com`)
- Optionally blocks private ranges (`block_private_ranges: true`)
- Optionally blocks localhost (`block_localhost: true`)

**Example allowed_targets.txt**:
```
192.168.1.0/24
testserver.local
*.lab.internal
```

### 2. AI Planning
**Location**: `agent/planner.py`

When a task is submitted with `ai_plan: true`:
1. Agent calls external LLM (OpenAI, etc.) with prompt
2. LLM generates multi-step plan (JSON array of tool invocations)
3. Agent executes steps sequentially
4. Returns aggregated results

**Constraints enforced in prompt**:
- Only read-only reconnaissance
- No exploitation or persistence
- Stay within ethical boundaries

### 3. Audit Logging
**Location**: `controller/` (logs to `logs/audit.jsonl`)

Logs every action:
- Instance creation/deletion
- Task submission (who, what, when, where)
- Policy violations
- Tool execution results

### 4. Tool Wrappers
**Location**: `agent/tools/`

Each tool (nmap, nuclei, etc.) has:
- `build_command()`: Constructs safe shell command with sanitized inputs
- `parse_output()`: Parses tool output into structured JSON

Uses `shlex.quote()` to prevent command injection.

---

## Configuration

### Main Config: `past.config.yaml`

```yaml
qemu:
  image_path: ./vm/images/past-kali.qcow2
  memory: 4096
  cpus: 4
  ssh_forward_port_start: 23000

agent:
  ssh_user: kali
  ssh_key_path: ./vm/keys/past_kali
  communication_method: ssh  # or 'http'

llm:
  provider: openai
  base_url: https://api.openai.com/v1
  model: gpt-4o-mini
  api_key_env: PAST_LLM_API_KEY

policy:
  allowed_targets_file: ./policy/allowed_targets.txt
  block_private_ranges: false
  block_localhost: true
  require_confirmation_for_exploits: true

audit:
  enabled: true
  log_path: ./logs/audit.jsonl
```

---

## Development Workflows

### Adding a New Security Tool

1. **Create tool wrapper** in `agent/tools/__init__.py`:
   ```python
   class NewToolExecutor(ToolExecutor):
       def build_command(self, target: str, parameters: Dict[str, Any]) -> str:
           # Build command with sanitized inputs
           target = shlex.quote(target)
           return f"newtool {target}"
       
       def parse_output(self, output: str) -> Dict[str, Any]:
           # Parse output to structured data
           return {"findings": [...]}
   ```

2. **Register in TOOL_REGISTRY**:
   ```python
   TOOL_REGISTRY = {
       "newtool": NewToolExecutor(),
       ...
   }
   ```

3. **Add command builder** in `controller/agent_client.py` (if using SSH mode)

4. **Update documentation** in `docs/USAGE.md`

### Adding a New API Endpoint

1. **Define Pydantic model** in `controller/models.py` or `agent/models.py`

2. **Add endpoint** in `controller/main.py`:
   ```python
   @app.post("/api/v1/new-endpoint", response_model=ResponseModel)
   async def new_endpoint(request: RequestModel):
       # Enforce policy if needed
       if not policy_enforcer.validate_target(request.target):
           raise HTTPException(403, "Target not allowed")
       
       # Execute logic
       result = await some_manager.do_thing()
       
       # Log for audit
       logger.info(f"Action performed: {result}")
       
       return ResponseModel(**result)
   ```

3. **Add tests** in `controller/tests/`

### Extending AI Planner

**Location**: `agent/planner.py`

Modify `_build_planning_prompt()` to:
- Add more context about available tools
- Include constraints or preferences
- Format output differently

**Important**: Always enforce "authorized testing only" in prompts.

---

## Security Guidelines for Contributors

### 1. Input Validation
- **Always** sanitize user inputs before passing to shell commands
- Use `shlex.quote()` for shell arguments
- Validate IP addresses, hostnames, ports
- Reject obvious attack patterns

### 2. Policy Enforcement
- **Every** outbound scan/test MUST go through `policy.validate_target()`
- Log violations at WARNING level
- Return 403 Forbidden for policy violations

### 3. Tool Safety
- Only include well-known, maintained security tools
- Configure tools to avoid destructive actions by default
- For exploit frameworks (metasploit), require explicit confirmation
- Timeout all tool executions (default 1 hour)

### 4. Secrets Management
- **Never** commit API keys, credentials, or SSH keys
- Use environment variables (`PAST_LLM_API_KEY`, etc.)
- `.gitignore` excludes: `*.key`, `.env`, `past.config.yaml`

### 5. Audit Logging
- Log all significant actions (task submissions, VM operations)
- Include: timestamp, user (if auth enabled), action, target, result
- Format: JSON Lines (`.jsonl`) for easy parsing

---

## Common Tasks

### Build and Run

```bash
# Initialize project
make init

# Generate SSH keys
./scripts/gen-ssh-keys.sh

# Build VM image (takes 15-30 min)
make build-vm

# Start services
make run-dev
```

### Manual VM Testing

```bash
# Start a VM
./vm/run-qemu.sh test-001 -p 23001

# SSH into VM
ssh -i vm/keys/past_kali -p 23001 kali@localhost

# Run agent manually in VM
python3 -m agent.server
```

### Running Tests

```bash
# All tests
make test

# Controller only
make test-controller

# Agent only
make test-agent
```

---

## API Usage Examples

### Create Instance
```bash
curl -X POST http://localhost:8000/api/v1/instances \
  -H "Content-Type: application/json" \
  -d '{"name": "scan-vm-1"}'
```

### Submit Task (Simple)
```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "instance_id": "past-abc123",
    "target": "192.168.1.100",
    "tool": "nmap",
    "parameters": {
      "flags": "-sV -p 80,443"
    }
  }'
```

### Submit Task (AI-Planned)
```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "instance_id": "past-abc123",
    "target": "testserver.local",
    "tool": "nmap",
    "ai_plan": true
  }'
```

---

## Troubleshooting

### VM Won't Start
- Check QEMU installed: `which qemu-system-x86_64`
- Check image exists: `ls -lh vm/images/past-kali.qcow2`
- Check KVM permissions: `ls -l /dev/kvm`
- Check logs: `cat vm/run/<instance-id>/qemu.log`

### Agent Not Responding
- Check SSH connectivity: `ssh -i vm/keys/past_kali -p 23000 kali@localhost`
- Check agent running in VM: `systemctl status past-agent`
- Check firewall rules (if using HTTP mode)

### Policy Violations
- Verify target in `policy/allowed_targets.txt`
- Check IP/CIDR/pattern format
- Review `logs/audit.jsonl` for details
- Reload targets: restart controller or call reload endpoint

### AI Planning Fails
- Check `PAST_LLM_API_KEY` environment variable set
- Verify LLM provider accessible (network/firewall)
- Check logs for LLM response errors
- Fallback: system still works without AI features

---

## Testing Strategy

### Unit Tests
- **Controller**: `controller/tests/test_*.py`
- **Agent**: `agent/tests/test_*.py`
- **Policy**: `controller/tests/test_policy.py` (critical)

### Integration Tests
- Start full stack with docker-compose
- Submit tasks via API
- Verify results in `results/` directory

### Security Tests
- Test policy enforcement with disallowed targets
- Test input sanitization with malicious inputs
- Test timeout enforcement with long-running tasks

---

## Deployment Considerations

### Production Checklist
- [ ] Change default API keys (`PAST_API_KEY`)
- [ ] Enable authentication (`controller.auth_mode: bearer`)
- [ ] Configure HTTPS/TLS (reverse proxy recommended)
- [ ] Set up audit log rotation
- [ ] Limit concurrent instances (`qemu.max_instances`)
- [ ] Configure firewall (only expose controller port)
- [ ] Review and populate `allowed_targets.txt`
- [ ] Set up monitoring/alerting for policy violations
- [ ] Regular VM image updates (patch Kali + tools)

### Scaling
- Each VM instance is isolated (separate qcow2, process, SSH port)
- Controller can manage multiple VMs concurrently
- Consider: dedicated VM host with beefy resources
- Consider: distributed controller (future work)

---

## Code Style and Conventions

### Python
- **Style**: PEP 8, black formatter (`make format`)
- **Type hints**: Use where practical
- **Docstrings**: Google style for public functions
- **Logging**: Use module logger, INFO for operations, WARNING for violations

### API Design
- **REST-ful**: Nouns for resources (`/instances`, `/tasks`)
- **HTTP methods**: GET (read), POST (create), DELETE (remove)
- **Status codes**: 200 (success), 400 (bad request), 403 (forbidden), 404 (not found), 500 (error)
- **Models**: Pydantic for all request/response schemas

### Git Commits
- **Format**: `<type>(<scope>): <description>`
- **Types**: feat, fix, docs, test, refactor, chore
- **Examples**:
  - `feat(agent): add gobuster tool wrapper`
  - `fix(policy): handle IPv6 addresses correctly`
  - `docs(usage): add AI planning examples`

---

## Important Files Reference

| File | Purpose |
|------|---------|
| `past.config.yaml` | Main configuration (VM, agent, LLM, policy) |
| `policy/allowed_targets.txt` | Authorized test targets |
| `controller/main.py` | FastAPI app, API endpoints |
| `controller/policy.py` | Target validation logic |
| `agent/server.py` | In-VM HTTP server |
| `agent/planner.py` | AI-powered planning |
| `agent/tools/__init__.py` | Tool executors (nmap, nuclei, etc.) |
| `vm/build-kali.sh` | VM image builder |
| `vm/run-qemu.sh` | VM instance launcher |
| `Makefile` | Project automation |

---

## External Dependencies

### System
- Docker + docker-compose
- QEMU/KVM (optional but recommended)
- Python 3.9+
- libguestfs-tools (for VM building)

### Python (Controller)
- fastapi, uvicorn
- pydantic
- paramiko (SSH)
- httpx (HTTP client)
- pyyaml

### Python (Agent)
- fastapi, uvicorn
- pydantic
- httpx (LLM API calls)

### Security Tools (in VM)
- nmap, masscan
- nuclei, nikto
- ffuf, gobuster
- sqlmap
- metasploit-framework
- john, hydra
- seclists wordlists

---

## Future Enhancements (Ideas)

- [ ] Web UI with real-time task streaming
- [ ] Multi-user support with RBAC
- [ ] Distributed scanning (orchestrate multiple VMs)
- [ ] Report generation (PDF, HTML)
- [ ] Integration with vulnerability databases
- [ ] CI/CD pipeline integration
- [ ] Container-native mode (docker-in-docker)
- [ ] Scheduled/recurring scans
- [ ] Slack/email notifications

---

## Support and Community

- **Issues**: https://github.com/yourusername/past-redbox/issues
- **Discussions**: https://github.com/yourusername/past-redbox/discussions
- **Documentation**: `docs/` directory

---

## Legal and Ethical Reminders

**FOR COPILOT AND ALL CONTRIBUTORS**:

1. **Only suggest features for authorized testing**
2. **Never assist with bypassing authorization**
3. **Always include policy checks in new features**
4. **Audit logging is non-negotiable**
5. **Respect scope: reconnaissance > exploitation**

This is a **professional security testing tool**, not an attack platform.

---

## Quick Reference: Coding Guidelines

### When adding new features, always:
1. ✅ Check if target validation is needed → use `policy_enforcer.validate_target()`
2. ✅ Log significant actions → `logger.info()` or `audit.log()`
3. ✅ Sanitize inputs → `shlex.quote()` for shell, validate IPs/hosts
4. ✅ Add error handling → try/except with informative messages
5. ✅ Write tests → unit tests in `tests/` directories
6. ✅ Update docs → especially if changing API or config schema

### When reviewing code, verify:
1. ❌ No hardcoded credentials or API keys
2. ❌ No command injection vulnerabilities
3. ❌ No bypass of policy enforcement
4. ❌ No destructive operations without confirmation
5. ❌ No unlogged security-sensitive actions

---

**Remember: This tool enables security professionals to do their job safely and effectively. Code responsibly.**
