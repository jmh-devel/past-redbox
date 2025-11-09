# PAST-redbox Architecture

## System Overview

PAST-redbox is a three-tier architecture for orchestrating isolated security testing environments:

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER LAYER                              │
│  ┌──────────────┐         ┌────────────────┐                   │
│  │  Web Browser │────────▶│  REST Client   │                   │
│  └──────────────┘         └────────────────┘                   │
└─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                       HOST LAYER                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                     Controller API                        │  │
│  │  ┌────────────┐  ┌──────────────┐  ┌─────────────────┐  │  │
│  │  │ FastAPI    │  │ QEMU Manager │  │ Policy Enforcer │  │  │
│  │  │ Endpoints  │──│              │──│                 │  │  │
│  │  └────────────┘  └──────────────┘  └─────────────────┘  │  │
│  │         │              │                     │            │  │
│  │         └──────────────┴─────────────────────┘            │  │
│  └──────────────────────┬───────────────────────────────────┘  │
│                         │                                       │
│  ┌──────────────────────▼──────────────────┐                   │
│  │         Docker/QEMU/KVM                 │                   │
│  └─────────────────────┬───────────────────┘                   │
└────────────────────────┼─────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                        VM LAYER                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              Kali Linux VM Instance                      │   │
│  │                                                           │   │
│  │   ┌─────────────┐        ┌──────────────────────┐       │   │
│  │   │   Agent     │───────▶│   Security Tools     │       │   │
│  │   │  (FastAPI)  │        │  • nmap              │       │   │
│  │   │             │        │  • nuclei            │       │   │
│  │   │  ┌────────┐ │        │  • metasploit        │       │   │
│  │   │  │Planner │ │        │  • ffuf              │       │   │
│  │   │  │ (LLM)  │ │        │  • etc.              │       │   │
│  │   │  └────────┘ │        └──────────────────────┘       │   │
│  │   │             │                                         │   │
│  │   │  ┌────────┐ │        ┌──────────────────────┐       │   │
│  │   │  │Runner  │ │───────▶│  Command Execution   │       │   │
│  │   │  └────────┘ │        │  Output Parsing      │       │   │
│  │   └─────────────┘        └──────────────────────┘       │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Host Layer - Controller

**Purpose**: Orchestrate VM lifecycle and task distribution

**Components**:

#### FastAPI Application (`controller/main.py`)
- HTTP REST API server
- Endpoints for instances, tasks, policy
- Authentication middleware (optional)
- CORS configuration
- Health checks

#### QEMU Manager (`controller/qemu_manager.py`)
- Spawns VM instances via `run-qemu.sh`
- Tracks running VMs (PID, ports, status)
- Manages copy-on-write disk images
- Handles VM shutdown and cleanup
- Port allocation for SSH forwarding

**Flow**:
```
User Request → FastAPI → QEMU Manager → run-qemu.sh → QEMU Process
                  ↓
             Policy Check
                  ↓
             Audit Log
```

#### Policy Enforcer (`controller/policy.py`)
- Loads `allowed_targets.txt`
- Validates IPs, CIDRs, hostnames, wildcards
- Blocks private/localhost ranges (configurable)
- Returns boolean: allowed/denied

**Validation Logic**:
1. Exact match in allowed list
2. IP in CIDR range
3. Hostname pattern match (wildcards)
4. Check special rules (localhost, private ranges)

#### Agent Client (`controller/agent_client.py`)
- Communicates with in-VM agent
- Modes: SSH or HTTP
- Submits tasks, retrieves results
- Maintains task state

### 2. VM Layer - Kali Linux

**Base**: Official Kali Linux cloud image

**Customizations**:
- Pre-installed security tools (nmap, nuclei, metasploit, etc.)
- Python 3 + pip packages for agent
- SSH server configured for key-only auth
- Agent installed at `/opt/past-agent`
- Systemd service for agent auto-start

**Networking**:
- User-mode networking (QEMU default)
- SSH forwarded: host:23000+ → VM:22
- Agent HTTP (optional): host:8080+ → VM:8080

**Isolation**:
- Each instance has separate qcow2 image (COW from base)
- Separate QEMU process
- Separate SSH port
- VM cannot access host filesystem (no shared folders)

### 3. VM Layer - Agent

**Purpose**: Execute security tools safely within VM

**Components**:

#### Server (`agent/server.py`)
- FastAPI HTTP server on port 8080
- Endpoints: `/task`, `/task/{id}`, `/health`
- Receives task requests from controller
- Returns structured results

#### Runner (`agent/runner.py`)
- Executes tools via `asyncio.subprocess`
- Timeout enforcement (default 1 hour)
- Captures stdout/stderr
- Normalizes output format
- Multi-step plan execution

**Execution Flow**:
```
Task Request → Runner → Tool Wrapper → subprocess → Tool Binary
                                ↓
                         Output Parser
                                ↓
                         Structured Result
```

#### Planner (`agent/planner.py`)
- Optional: AI-powered multi-step planning
- Calls external LLM (OpenAI, Anthropic, local)
- Generates JSON array of tool invocations
- Enforces ethical constraints in prompt

**Planning Flow**:
```
Task + AI Flag → Planner → LLM API → Parse JSON Plan → Runner
```

#### Tool Wrappers (`agent/tools/`)
- One class per tool (NmapExecutor, NucleiExecutor, etc.)
- Methods:
  - `build_command(target, params)`: Construct safe shell command
  - `parse_output(stdout)`: Extract structured data
- Input sanitization: `shlex.quote()`

## Data Flow: Task Execution

### Simple Task (No AI)

```
1. User submits task via API:
   POST /api/v1/tasks
   {
     "instance_id": "past-abc123",
     "target": "192.168.1.100",
     "tool": "nmap",
     "parameters": {"flags": "-sV"}
   }

2. Controller validates target:
   policy.validate_target("192.168.1.100") → True/False

3. If allowed, controller forwards to agent:
   SSH/HTTP → agent.submit_task()

4. Agent executes:
   Runner → NmapExecutor.build_command() → "nmap -sV 192.168.1.100"
   subprocess → captures output
   NmapExecutor.parse_output() → structured JSON

5. Agent returns result to controller

6. Controller stores result in ./results/

7. User retrieves:
   GET /api/v1/tasks/{task_id}
```

### AI-Planned Task

```
1. User submits task with ai_plan: true

2. Controller forwards to agent with AI flag

3. Agent calls planner:
   Planner.generate_plan(target, tool, params)
   → Prompt to LLM
   → LLM returns JSON plan: [
       {"tool": "nmap", "parameters": {...}},
       {"tool": "nuclei", "parameters": {...}}
     ]

4. Agent executes plan steps sequentially:
   For each step:
     Runner → ToolExecutor → subprocess → output
   Aggregate results

5. Return combined result to controller

6. User retrieves aggregated findings
```

## Security Model

### Defense in Depth

#### Layer 1: Network Isolation
- VMs use user-mode networking (NAT)
- No direct host filesystem access
- Outbound connections only

#### Layer 2: Policy Enforcement
- All targets validated before execution
- Allowlist-based (deny by default)
- Controller-side enforcement (VM cannot bypass)

#### Layer 3: Input Sanitization
- `shlex.quote()` on all shell arguments
- IP/hostname validation
- Parameter type checking (Pydantic)

#### Layer 4: Tool Configuration
- Read-only scans by default
- Destructive tools require confirmation flag
- Timeout enforcement (no infinite runs)

#### Layer 5: Audit Logging
- All tasks logged to `logs/audit.jsonl`
- Includes: timestamp, user, action, target, result
- Immutable append-only format
- Policy violations logged at WARNING level

### Threat Model

**In Scope**:
- Authorized penetration testing
- Lab/staging environment security assessments
- CI/CD security scanning
- Educational/training scenarios

**Out of Scope**:
- Unauthorized scanning
- Production internet-facing attacks
- Autonomous worm-like behavior
- Data exfiltration tools

**Mitigations**:
- Explicit target allowlist required
- AI prompts constrain to reconnaissance only
- No credential harvesting or lateral movement tools enabled by default
- Metasploit limited to auxiliary modules unless explicitly enabled

## Scalability Considerations

### Current Design (Single Host)
- Controller can manage up to `max_instances` VMs
- Each VM: ~4GB RAM, 4 CPUs, 30GB disk
- Recommended host: 32GB RAM, 16+ CPUs for 5 concurrent VMs

### Scaling Options (Future)

#### Horizontal: Distributed Hosts
- Multiple QEMU hosts
- Controller becomes orchestrator
- VMs distributed across hosts
- Requires: centralized job queue, state management

#### Vertical: Beefier VMs
- Increase VM resources for intensive scans
- Useful for: masscan, large-scale nuclei

#### Containerized: Docker-in-Docker
- Replace QEMU with Docker containers
- Faster startup, lower overhead
- Trade-off: less isolation than full VMs

## Configuration Management

### Config File Hierarchy
1. `past.config.yaml` (main config)
2. Environment variables (override config)
3. Command-line args (highest precedence)

### Config Sections
- `qemu`: VM resources, image path, KVM settings
- `agent`: SSH credentials, communication method
- `llm`: AI provider, model, API key
- `policy`: Target validation rules
- `audit`: Logging preferences
- `controller`: API server settings

### Secrets Management
- API keys read from environment: `PAST_LLM_API_KEY`
- SSH keys stored in `vm/keys/` (gitignored)
- Never commit secrets to git

## Deployment Topologies

### Development (Local)
```
laptop$ make run-dev
→ docker-compose starts controller + web-ui
→ controller spawns VMs on host
→ access via http://localhost:3000
```

### Lab (Dedicated Server)
```
lab-server$ make build-vm
lab-server$ docker-compose up -d
→ expose controller API to lab network
→ multiple users submit tasks via API/UI
→ centralized audit logs
```

### CI/CD (Pipeline Integration)
```
.gitlab-ci.yml:
  security_scan:
    script:
      - docker-compose up -d
      - curl -X POST .../tasks -d @scan-config.json
      - wait for results
      - parse results, fail if critical vulns
```

## Extensibility Points

### Adding New Tools
1. Create executor in `agent/tools/`
2. Register in `TOOL_REGISTRY`
3. Add to VM build script (if not pre-installed)
4. Document in `docs/USAGE.md`

### Custom Policies
1. Extend `PolicyEnforcer` class
2. Add custom validation logic
3. Override `validate_target()` method

### Alternative LLM Providers
1. Update `agent/planner.py`
2. Add provider-specific API call logic
3. Set `PAST_LLM_BASE_URL` and model name

### Integration Hooks
1. **Pre-task**: Validate against external systems
2. **Post-task**: Send results to SIEM, ticketing system
3. **Notifications**: Slack, email, webhooks

## Monitoring and Observability

### Logs
- Controller: stdout/stderr (captured by docker-compose)
- Agent: systemd journal in VM
- Audit: `logs/audit.jsonl`

### Metrics (Future)
- VM count, CPU/memory usage
- Task queue length, completion rate
- Policy violation rate
- Tool execution times

### Health Checks
- `/health` endpoint on controller
- QEMU process monitoring (PID checks)
- VM SSH connectivity tests

---

**This architecture balances isolation, security, and usability for professional penetration testing workflows.**
