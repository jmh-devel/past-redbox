# PAST-redbox Zero-Day Branch 🔴

**⚠️ LAWFUL USE ONLY - AUTHORIZED TESTING EXCLUSIVELY ⚠️**

This is the **zero-day** branch of PAST-redbox, featuring the most comprehensive security testing toolkit available.

## 🎯 Zero-Day Branch Features

This branch differs from `main` by including:

### 1. **Complete Kali Arsenal** 🛠️
- **kali-linux-everything** meta-package (all ~600 tools)
- Specialized tool categories:
  - 🔥 **Exploitation**: metasploit-framework, exploitdb, beef-xss, social-engineer-toolkit
  - 🌐 **Web Testing**: sqlmap, burpsuite, zaproxy, wpscan, nikto, gobuster, ffuf
  - 🔐 **Password Attacks**: john, hashcat, hydra, medusa, patator
  - 📡 **Wireless**: aircrack-ng, wifite, kismet, reaver, pixiewps
  - 🔍 **Reconnaissance**: nmap, masscan, theharvester, maltego, spiderfoot, shodan
  - 🕵️ **OSINT**: recon-ng, theHarvester, metagoofil, exiftool
  - 🧪 **Fuzzing**: afl++, honggfuzz, boofuzz, radamsa, zzuf
  - 🔬 **Reverse Engineering**: radare2, ghidra, gdb-peda, binwalk, foremost
  - 💉 **Post-Exploitation**: mimikatz, empire, covenant, bloodhound, rubeus
  - 🌍 **Network Attacks**: responder, impacket, crackmapexec, enum4linux
  - 🎭 **Social Engineering**: SET, gophish, evilginx2
  - 🚨 **Vulnerability Scanners**: nuclei, nikto, openvas, nessus (community)

### 2. **Automated CVE Data Ingestion** 📊
Pre-loaded vulnerability databases that auto-sync daily:

- **CVEProject/cvelistV5** - Official CVE list (70,000+ CVEs)
- **Exploit-DB** - Offensive Security exploit database (48,000+ exploits)
- **Nuclei Templates** - Constantly updated scanner templates (8,000+ templates)
- **SecLists** - Latest security testing wordlists
- **PayloadsAllTheThings** - Comprehensive payload repository
- **Rapid7 VulnDB** - Vulnerability intelligence database
- **MITRE ATT&CK** - Adversarial tactics and techniques
- **CISA KEV** - Known Exploited Vulnerabilities catalog
- **NVD Modified** - Recent National Vulnerability Database updates

### 3. **Automated Sync Infrastructure** ⚡
- **Daily Updates**: Systemd timer runs at 2:00 AM every day
- **Manual Sync**: `cve-catchup` command for on-demand updates
- **Catchup Mode**: Full re-sync after prolonged offline periods
- **Fallback Cron**: Traditional cron job as backup
- **Sync Reports**: JSON reports of each sync operation

---

## 🚀 Quick Start

### Build Zero-Day VM Image
```bash
# Switch to zero-day branch
git checkout zero-day

# Build the fully-armed VM (takes 45-90 minutes)
cd vm
./build-kali.sh
```

**Build time**: 45-90 minutes  
**Disk space required**: ~35-40 GB  
**Network bandwidth**: ~10-15 GB download

### Launch Zero-Day Instance
```bash
# Generate SSH keys (if not already done)
./scripts/gen-ssh-keys.sh

# Start a VM instance
./vm/run-qemu.sh zero-day-001 -p 23000

# SSH into the VM
ssh -i vm/keys/past_kali -p 23000 kali@localhost
```

### Manual CVE Data Sync
```bash
# Inside the VM or via controller

# Normal catchup sync
sudo cve-catchup

# Force complete re-download (takes longer)
sudo cve-catchup --force

# Check sync status
tail -f /var/log/cve-sync.log

# View last sync report
ls -lh /opt/cve-data/sync-report-*.json | tail -1
cat /opt/cve-data/sync-report-*.json | jq
```

---

## 📁 File Structure (Zero-Day Additions)

```
vm/
├── build-kali.sh           # Enhanced with kali-linux-everything + CVE repos
├── scripts/
│   ├── cve-sync.sh         # Daily sync script (run by systemd/cron)
│   ├── cve-catchup.sh      # Manual sync utility
│   └── cve-sync.cron       # Cron fallback configuration
└── systemd/
    ├── cve-sync.service    # Systemd service for sync
    └── cve-sync.timer      # Systemd timer (daily at 2 AM)
```

### Inside VM:
```
/opt/vuln-db/               # Vulnerability databases
├── cve-list/               # Official CVE records
├── exploitdb/              # Exploit database
├── nuclei-templates/       # Nuclei scanner templates
├── seclists-latest/        # Security testing wordlists
├── payloads/               # Exploitation payloads
├── rapid7-vulndb/          # Rapid7 vulnerability DB
├── mitre-attack/           # MITRE ATT&CK framework
└── cisa-kev/               # CISA Known Exploited Vulnerabilities

/opt/cve-data/              # Sync metadata
└── sync-report-*.json      # Sync operation reports

/opt/past-agent/scripts/    # CVE sync automation
├── cve-sync.sh
└── cve-catchup.sh

/var/log/
└── cve-sync.log            # Sync operation logs
```

---

## ⏰ CVE Sync Schedule

### Automatic (Systemd Timer)
- **Frequency**: Daily at 2:00 AM (system time)
- **Catch-up**: Runs 15 minutes after boot if missed
- **Status**: `systemctl status cve-sync.timer`
- **Logs**: `journalctl -u cve-sync.service`

### Automatic (Cron Fallback)
- **Frequency**: Daily at 2:00 AM
- **Config**: `/etc/cron.d/cve-sync`
- **Logs**: `/var/log/cve-sync.log`

### Manual Sync
```bash
# Quick catchup (incremental)
sudo cve-catchup

# Force complete re-clone (~5-8 GB download)
sudo cve-catchup --force
```

---

## 🔧 Configuration

### Disable Auto-Sync
If you prefer manual control:

```bash
# Disable systemd timer
sudo systemctl stop cve-sync.timer
sudo systemctl disable cve-sync.timer

# Disable cron
sudo rm /etc/cron.d/cve-sync
```

### Change Sync Schedule
Edit the timer:
```bash
sudo systemctl edit cve-sync.timer
```

Add override:
```ini
[Timer]
OnCalendar=daily
OnCalendar=*-*-* 04:00:00  # Change to 4 AM
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl restart cve-sync.timer
```

---

## 📊 Sync Statistics

After a full sync, you'll have:

| Database | Approx. Size | Items |
|----------|--------------|-------|
| CVE List | ~2 GB | 70,000+ CVEs |
| Exploit-DB | ~1.5 GB | 48,000+ exploits |
| Nuclei Templates | ~300 MB | 8,000+ templates |
| SecLists | ~1.2 GB | Thousands of wordlists |
| PayloadsAllTheThings | ~200 MB | Hundreds of payloads |
| Rapid7 VulnDB | ~500 MB | 200,000+ vulns |
| MITRE ATT&CK | ~50 MB | Complete framework |

**Total**: ~5-8 GB

---

## 🎓 Usage Examples

### Search for CVEs
```bash
# Search CVE database
grep -r "CVE-2024" /opt/vuln-db/cve-list/

# Use jq for structured search
find /opt/vuln-db/cve-list -name "CVE-2024-*.json" | \
  xargs cat | jq -r '.containers.cna.descriptions[0].value'
```

### Search Exploits
```bash
# Use searchsploit (automatically uses exploitdb)
searchsploit wordpress
searchsploit -u  # Update database

# Direct search
grep -ri "apache" /opt/vuln-db/exploitdb/exploits/
```

### Use Nuclei Templates
```bash
# Scan with all templates
nuclei -u https://target.com -t /opt/vuln-db/nuclei-templates/

# Specific category
nuclei -u https://target.com -t /opt/vuln-db/nuclei-templates/cves/
```

### Access SecLists
```bash
# Common passwords
cat /opt/vuln-db/seclists-latest/Passwords/Common-Credentials/10-million-password-list-top-1000000.txt

# Web fuzzing
ffuf -w /opt/vuln-db/seclists-latest/Discovery/Web-Content/common.txt -u https://target.com/FUZZ
```

---

## 🛡️ Security Considerations

### Isolation
- Each VM instance uses copy-on-write disk images
- Network isolation via controller policy enforcement
- All operations logged for audit

### Target Validation
- **All** outbound scans validated against `policy/allowed_targets.txt`
- Policy enforced at controller level (cannot be bypassed from VM)
- Violations logged and blocked

### Responsible Use
This branch provides **powerful offensive capabilities**:
- Only use on systems you own or have **explicit written permission** to test
- Respect scope limitations in your authorization
- Follow local laws and regulations
- Consider impact on production systems

---

## 🔄 Upgrading Between Branches

### Switch to Zero-Day
```bash
git fetch origin
git checkout zero-day
cd vm && ./build-kali.sh
```

### Switch Back to Main
```bash
git checkout main
cd vm && ./build-kali.sh  # Rebuild with minimal tools
```

**Note**: Existing VM instances are not affected by branch switches. Rebuild images to apply changes.

---

## 🐛 Troubleshooting

### Sync Fails
```bash
# Check internet connectivity
ping github.com

# Check disk space (need 10+ GB free)
df -h /opt

# View detailed logs
tail -100 /var/log/cve-sync.log

# Force re-clone
sudo cve-catchup --force
```

### Timer Not Running
```bash
# Check timer status
systemctl status cve-sync.timer

# Check service status
systemctl status cve-sync.service

# View timer schedule
systemctl list-timers cve-sync.timer

# Manually trigger sync
sudo systemctl start cve-sync.service
```

### Repository Corruption
```bash
# Re-clone specific repo
cd /opt/vuln-db
sudo rm -rf exploitdb
sudo -u kali git clone --depth 1 https://github.com/offensive-security/exploitdb.git

# Or force full catchup
sudo cve-catchup --force
```

---

## 📈 Monitoring

### Check Last Sync
```bash
# View latest report
cat /opt/cve-data/sync-report-*.json | tail -1 | jq

# Check log for errors
grep ERROR /var/log/cve-sync.log

# See sync history
ls -lht /opt/cve-data/sync-report-*.json | head -10
```

### Systemd Integration
```bash
# View sync logs
journalctl -u cve-sync.service -f

# Check timer next run
systemctl status cve-sync.timer

# View service resource usage
systemd-cgtop
```

---

## 🚨 Differences from Main Branch

| Feature | Main Branch | Zero-Day Branch |
|---------|-------------|-----------------|
| Tool Count | ~50 curated tools | 600+ tools (everything) |
| CVE Database | Not included | Pre-loaded + auto-sync |
| Exploit Database | Not included | Included + daily updates |
| Nuclei Templates | Basic install | Latest + auto-updates |
| Build Time | 15-30 min | 45-90 min |
| Disk Usage | ~15 GB | ~35-40 GB |
| Use Case | Production pentesting | Zero-day research |
| Auto-Updates | No | Yes (daily CVE sync) |

---

## 🤝 Contributing

When contributing to the zero-day branch:
1. Test builds on clean systems
2. Verify sync scripts work offline → online
3. Ensure new tools have proper wrappers in `agent/tools/`
4. Update this README with new databases/features
5. Maintain backward compatibility with main branch

---

## 📄 License

Apache 2.0 (same as main branch)

---

## ⚖️ Legal Disclaimer

**AUTHORIZED USE ONLY**

This software is designed for authorized security testing of systems you own or have explicit written permission to test. Unauthorized access to computer systems is illegal under laws including but not limited to:

- Computer Fraud and Abuse Act (CFAA) - USA
- Computer Misuse Act - UK
- Various international cybersecurity laws

The maintainers of PAST-redbox assume **NO LIABILITY** for misuse of this software. Users are solely responsible for ensuring all testing activities are authorized, legal, and ethical.

---

**Use responsibly. Test legally. Document everything.** 🛡️
