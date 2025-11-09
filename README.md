# past-redbox

**Penetration And Security Tester (PAST) – AI-driven Kali "redbox" VM**

AI-assisted Kali-based penetration & security testing lab for authorized environments.

> **📌 Note**: This is the **main** branch with curated, production-ready tools. For the fully-armed variant with every Kali tool and automated CVE data ingestion, see the **[zero-day branch](../../tree/zero-day)** ([README-ZERO-DAY.md](README-ZERO-DAY.md)).

---

## ⚠️ LAWFUL USE ONLY

**This tool is designed exclusively for authorized security testing, vulnerability assessment, and penetration testing on systems you own or have explicit written permission to test.**

- **DO NOT** use this tool against systems you do not own or lack authorization to test.
- **DO NOT** use this tool for illegal activities, unauthorized access, or malicious purposes.
- Users are solely responsible for compliance with all applicable laws and regulations.
- The authors and contributors assume no liability for misuse of this software.

By using this software, you agree to conduct only lawful, ethical security testing.

---

## 🌿 Branch Overview

| Branch | Tool Count | CVE Sync | Use Case | Build Time |
|--------|-----------|----------|----------|------------|
| **[main](../../tree/main)** | ~50 curated | No | Production pentesting | 15-30 min |
| **[zero-day](../../tree/zero-day)** | 600+ (everything) | Daily auto-sync | Zero-day research | 45-90 min |

Choose the branch that fits your needs:
- **main**: Focused, fast builds for routine penetration testing
- **zero-day**: Complete arsenal with automated vulnerability intelligence

---

## Features

- **QEMU/KVM-Managed Kali Images**: Reproducible, isolated Kali Linux VMs with pre-installed security tools
- **REST API Orchestration**: Start, stop, and manage VM instances; queue scans and security tasks
- **In-VM Agent**: Lightweight task execution agent with safe tool wrappers
- **AI-Powered Planning**: Pluggable LLM integration to chain tools intelligently (external API, no keys committed)
- **Audit Logging**: Complete audit trail and replay capabilities for all security runs
- **Web Dashboard**: Real-time monitoring, task submission, and results viewing
- **Policy Enforcement**: Target allowlists, network range restrictions, and guardrails

### Pre-Installed Tools (Main Branch)

The VM image includes:
- **Discovery & Enumeration**: nmap, masscan, nikto, nuclei, ffuf
- **Exploitation Frameworks**: metasploit-framework, sqlmap
- **Password Attacks**: john, hydra
- **Network Analysis**: tcpdump, wireshark-cli
- **Wordlists**: SecLists and common dictionaries
- **Development**: Python 3, git, common libraries

For the complete tool list, see **[zero-day branch](../../tree/zero-day)**.

---

## Architecture

```
┌─────────────────────────────────────────────┐
│  Host System                                │
│  ┌─────────────┐      ┌──────────────┐     │
│  │  Web UI     │─────▶│  Controller  │     │
│  │  (React)    │      │  (FastAPI)   │     │
│  └─────────────┘      └───────┬──────┘     │
│                               │             │
│                               │ QEMU/KVM    │
│                               ▼             │
│                      ┌─────────────────┐    │
│                      │  Kali VM        │    │
│                      │  ┌───────────┐  │    │
│                      │  │  Agent    │  │    │
│                      │  │  ├─runner │  │    │
│                      │  │  ├─planner│  │    │
│                      │  │  └─tools  │  │    │
│                      │  └───────────┘  │    │
│                      │                 │    │
│                      │  [nmap, nuclei, │    │
│                      │   metasploit,   │    │
│                      │   etc.]         │    │
│                      └─────────────────┘    │
└─────────────────────────────────────────────┘
```

---

## Requirements

### Host System

- Linux host with KVM support (recommended)
- Docker & docker-compose
- Python 3.9+
- QEMU/KVM (for VM management)
- 8GB+ RAM (4GB for VM, 2GB for host services)
- 30GB+ disk space

### For VM Building

- Packer (optional, for automated builds)
- Kali Linux ISO or cloud image

---

## Quick Start

### 1. Clone and Initialize

```bash
git clone https://github.com/yourusername/past-redbox.git
cd past-redbox
make init
```

### 2. Configure

```bash
cp past.config.example.yaml past.config.yaml
# Edit past.config.yaml with your settings
# Add authorized targets to policy/allowed_targets.txt
```

### 3. Set Up Environment

```bash
# Generate SSH keys for VM access
./scripts/gen-ssh-keys.sh

# Set LLM API key (if using external LLM)
export PAST_LLM_API_KEY="your-api-key-here"
```

### 4. Build the VM Image

```bash
# This will create vm/images/past-kali.qcow2
make build-vm
```

This step takes 15-30 minutes depending on your connection and hardware.

### 5. Start the Services

```bash
# Start controller API + web UI
make run-dev
```

Services will be available at:
- **Web UI**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### 6. Run Your First Scan

#### Via Web UI:
1. Navigate to http://localhost:3000
2. Create a new VM instance
3. Submit a task (e.g., nmap scan against an authorized target)
4. Monitor results in real-time

#### Via API:

```bash
# Start a VM instance
curl -X POST http://localhost:8000/api/v1/instances \
  -H "Content-Type: application/json" \
  -d '{"name": "test-instance"}'

# Submit a task
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "instance_id": "instance-id-from-above",
    "target": "192.168.1.100",
    "tool": "nmap",
    "parameters": {
      "flags": "-sV -p 1-1000"
    }
  }'

# Check task status
curl http://localhost:8000/api/v1/tasks/{task-id}
```

---

## Configuration

See `past.config.example.yaml` for all configuration options:

- **VM Settings**: Memory, CPUs, image path
- **Agent Settings**: SSH credentials, communication method
- **LLM Integration**: Provider, model, API configuration
- **Policy**: Target allowlists, network restrictions

---

## Development

### Running Tests

```bash
make test
```

### Project Structure

```
past-redbox/
├── vm/                 # VM image build scripts and artifacts
├── controller/         # Host-side API and QEMU orchestration
├── agent/              # In-VM task execution agent
├── web-ui/             # React-based dashboard
├── docs/               # Architecture and usage documentation
├── scripts/            # Helper scripts
└── policy/             # Target allowlists and restrictions
```

---

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [Usage Guide](docs/USAGE.md)
- [Security Model & Threat Model](docs/SECURITY_MODEL.md)

---

## Security Considerations

- **Isolation**: VMs run in isolated environments with limited network access
- **Audit Logging**: All tasks are logged with timestamps, users, and results
- **Policy Enforcement**: Target validation before any tool execution
- **No Credentials Stored**: API keys and secrets via environment variables only
- **Limited Tool Scope**: Only whitelisted security tools are available

---

## Contributing

Contributions are welcome! Please:

1. Ensure all contributions promote ethical, authorized security testing
2. Add tests for new features
3. Update documentation
4. Follow the code of conduct

---

## License

Apache License 2.0 - See [LICENSE](LICENSE) for details.

---

## Disclaimer

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND. Users assume all responsibility for their use of this tool. Unauthorized access to computer systems is illegal. Always obtain proper authorization before conducting security assessments.

---

## Support

- Issues: https://github.com/yourusername/past-redbox/issues
- Discussions: https://github.com/yourusername/past-redbox/discussions

---

**Remember: With great power comes great responsibility. Use ethically. Test legally.**
