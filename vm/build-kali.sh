#!/usr/bin/env bash
# Build Kali Linux VM image for PAST-redbox
# This script creates a customized Kali qcow2 image with all necessary tools

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_DIR="${SCRIPT_DIR}/images"
WORK_DIR="${SCRIPT_DIR}/work"
IMAGE_NAME="past-kali.qcow2"
IMAGE_SIZE="30G"

# Kali cloud image URL (update to latest)
KALI_CLOUD_IMAGE_URL="https://cdimage.kali.org/kali-2024.3/kali-linux-2024.3-qemu-amd64.7z"
KALI_BASE_IMAGE="kali-linux-2024.3-qemu-amd64.qcow2"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_dependencies() {
    log_info "Checking dependencies..."
    local missing_deps=()
    
    for cmd in qemu-img qemu-system-x86_64 wget 7z virt-customize; do
        if ! command -v "$cmd" &> /dev/null; then
            missing_deps+=("$cmd")
        fi
    done
    
    if [ ${#missing_deps[@]} -ne 0 ]; then
        log_error "Missing required dependencies: ${missing_deps[*]}"
        log_info "Install them with:"
        log_info "  Ubuntu/Debian: sudo apt install qemu-system-x86 qemu-utils libguestfs-tools p7zip-full wget"
        log_info "  Fedora/RHEL: sudo dnf install qemu-system-x86 qemu-img libguestfs-tools p7zip p7zip-plugins wget"
        exit 1
    fi
    
    log_info "All dependencies satisfied"
}

download_kali_image() {
    log_info "Downloading Kali Linux cloud image..."
    mkdir -p "$WORK_DIR"
    cd "$WORK_DIR"
    
    if [ -f "$KALI_BASE_IMAGE" ]; then
        log_info "Kali base image already exists, skipping download"
        return
    fi
    
    local archive_file="${KALI_CLOUD_IMAGE_URL##*/}"
    
    if [ ! -f "$archive_file" ]; then
        log_info "Downloading from $KALI_CLOUD_IMAGE_URL"
        wget -c "$KALI_CLOUD_IMAGE_URL" -O "$archive_file"
    fi
    
    log_info "Extracting image..."
    7z x -y "$archive_file"
    
    if [ ! -f "$KALI_BASE_IMAGE" ]; then
        log_error "Expected image file not found: $KALI_BASE_IMAGE"
        exit 1
    fi
}

customize_image() {
    log_info "Customizing Kali image..."
    cd "$WORK_DIR"
    
    # Create a copy for customization
    local custom_image="past-kali-custom.qcow2"
    cp "$KALI_BASE_IMAGE" "$custom_image"
    
    # Resize image
    log_info "Resizing image to $IMAGE_SIZE..."
    qemu-img resize "$custom_image" "$IMAGE_SIZE"
    
    # Use virt-customize to modify the image
    log_info "Installing packages and configuring system..."
    
    # Create a script to run inside the VM
    cat > customize.sh << 'EOF'
#!/bin/bash
set -ex

# Update package lists
export DEBIAN_FRONTEND=noninteractive
apt-get update

# Install ALL Kali security tools (ZERO-DAY BRANCH)
# This is the fully-loaded version with every tool available
apt-get install -y \
    kali-linux-everything \
    kali-tools-exploitation \
    kali-tools-fuzzing \
    kali-tools-post-exploitation \
    kali-tools-reverse-engineering \
    kali-tools-sniffing-spoofing \
    kali-tools-social-engineering \
    kali-tools-top10 \
    kali-tools-vulnerability \
    kali-tools-web \
    kali-tools-wireless \
    \
    # Core scanning & enumeration
    nmap masscan zmap unicornscan \
    nikto dirb gobuster ffuf feroxbuster \
    wfuzz dirsearch \
    nuclei subjack aquatone \
    dnsenum dnsrecon fierce sublist3r \
    amass subfinder assetfinder \
    \
    # Web application testing
    sqlmap commix \
    burpsuite zaproxy \
    wpscan joomscan droopescan \
    xsstrike dalfox \
    wapiti skipfish \
    \
    # Exploitation frameworks
    metasploit-framework \
    exploitdb searchsploit \
    beef-xss \
    social-engineer-toolkit \
    \
    # Password attacks
    john hashcat \
    hydra medusa ncrack \
    patator crowbar \
    wordlists seclists \
    crunch cupp cewl \
    \
    # Network attacks
    responder impacket-scripts \
    enum4linux smbmap crackmapexec \
    chisel proxychains4 \
    tcpdump wireshark-cli tshark \
    ettercap-text-only bettercap \
    \
    # Wireless attacks
    aircrack-ng reaver pixiewps \
    wifite kismet \
    \
    # Post-exploitation
    mimikatz powersploit \
    empire powershell-empire \
    bloodhound \
    \
    # Reverse engineering
    radare2 ghidra \
    gdb-peda pwndbg \
    binwalk foremost \
    \
    # Fuzzing & binary analysis
    afl++ honggfuzz \
    boofuzz \
    \
    # Steganography
    steghide stegseek \
    exiftool binwalk \
    \
    # OSINT & recon
    theharvester maltego \
    spiderfoot recon-ng \
    photon sherlock \
    \
    # Reporting & documentation
    cherrytree dradis \
    \
    # Network services
    tor proxychains4 \
    netcat-traditional socat \
    ssh sshpass openssh-server \
    \
    # Additional tools
    python3-impacket \
    golang-go \
    git curl wget \
    jq yq \
    vim tmux screen

# Install development tools
apt-get install -y \
    git \
    python3 \
    python3-pip \
    python3-venv \
    curl \
    wget \
    jq \
    vim \
    tmux \
    htop

# Install Python packages for agent
pip3 install --break-system-packages \
    fastapi \
    uvicorn \
    pydantic \
    httpx \
    paramiko \
    pyyaml \
    python-multipart

# Create kali user if not exists
if ! id -u kali &>/dev/null; then
    useradd -m -s /bin/bash -G sudo kali
    echo "kali:kali" | chpasswd
fi

# Enable SSH
systemctl enable ssh

# Configure SSH for key-only auth
sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
sed -i 's/#PubkeyAuthentication yes/PubkeyAuthentication yes/' /etc/ssh/sshd_config

# Create .ssh directory for kali user
mkdir -p /home/kali/.ssh
chmod 700 /home/kali/.ssh
touch /home/kali/.ssh/authorized_keys
chmod 600 /home/kali/.ssh/authorized_keys
chown -R kali:kali /home/kali/.ssh

# Create agent directory
mkdir -p /opt/past-agent
chown kali:kali /opt/past-agent

# Create CVE data directory
mkdir -p /opt/cve-data
chown kali:kali /opt/cve-data

# Create vulnerability database directory
mkdir -p /opt/vuln-db
chown kali:kali /opt/vuln-db

# Clone CVE repositories for offline access
cd /opt/vuln-db

# CVE Database
git clone --depth 1 https://github.com/CVEProject/cvelistV5.git cve-list || true

# Exploit Database
git clone --depth 1 https://github.com/offensive-security/exploitdb.git exploitdb || true

# Nuclei Templates (constantly updated)
git clone --depth 1 https://github.com/projectdiscovery/nuclei-templates.git nuclei-templates || true

# SecLists (already installed via package, but get latest)
git clone --depth 1 https://github.com/danielmiessler/SecLists.git seclists-latest || true

# PayloadsAllTheThings
git clone --depth 1 https://github.com/swisskyrepo/PayloadsAllTheThings.git payloads || true

# Vulnerability Database from Rapid7
git clone --depth 1 https://github.com/rapid7/vulnerabilitydb.git rapid7-vulndb || true

# Set permissions
chown -R kali:kali /opt/vuln-db

# Clean up
apt-get clean
rm -rf /var/lib/apt/lists/*
EOF
    
    chmod +x customize.sh
    
    # Run customization
    virt-customize -a "$custom_image" \
        --run customize.sh \
        --run-command "resize2fs /dev/sda1" \
        --hostname past-kali \
        --timezone UTC
    
    # Move to images directory
    mkdir -p "$IMAGE_DIR"
    mv "$custom_image" "$IMAGE_DIR/$IMAGE_NAME"
    
    log_info "Image customization complete"
}

copy_agent_to_image() {
    log_info "Copying PAST agent to image..."
    
    if [ ! -d "$SCRIPT_DIR/../agent" ]; then
        log_warn "Agent directory not found, skipping agent installation"
        return
    fi
    
    # Create temporary directory for agent files
    local temp_agent_dir="${WORK_DIR}/agent"
    rm -rf "$temp_agent_dir"
    cp -r "$SCRIPT_DIR/../agent" "$temp_agent_dir"
    
    # Create tar archive
    tar -czf "${WORK_DIR}/past-agent.tar.gz" -C "$temp_agent_dir" .
    
    # Copy into image and install
    virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
        --upload "${WORK_DIR}/past-agent.tar.gz:/tmp/past-agent.tar.gz" \
        --run-command "cd /opt/past-agent && tar -xzf /tmp/past-agent.tar.gz" \
        --run-command "cd /opt/past-agent && pip3 install --break-system-packages -e ." \
        --run-command "rm /tmp/past-agent.tar.gz"
    
    log_info "Agent installed in image"
}

install_cve_sync_scripts() {
    log_info "Installing CVE sync scripts and automation..."
    
    if [ ! -d "$SCRIPT_DIR/scripts" ]; then
        log_warn "Scripts directory not found, skipping CVE sync automation"
        return
    fi
    
    # Create scripts directory in image
    virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
        --run-command "mkdir -p /opt/past-agent/scripts"
    
    # Upload sync scripts
    if [ -f "$SCRIPT_DIR/scripts/cve-sync.sh" ]; then
        virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
            --upload "$SCRIPT_DIR/scripts/cve-sync.sh:/opt/past-agent/scripts/cve-sync.sh" \
            --run-command "chmod +x /opt/past-agent/scripts/cve-sync.sh"
        log_info "Installed cve-sync.sh"
    fi
    
    if [ -f "$SCRIPT_DIR/scripts/cve-catchup.sh" ]; then
        virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
            --upload "$SCRIPT_DIR/scripts/cve-catchup.sh:/opt/past-agent/scripts/cve-catchup.sh" \
            --run-command "chmod +x /opt/past-agent/scripts/cve-catchup.sh" \
            --run-command "ln -sf /opt/past-agent/scripts/cve-catchup.sh /usr/local/bin/cve-catchup"
        log_info "Installed cve-catchup.sh (accessible as 'cve-catchup' command)"
    fi
    
    # Create log file with proper permissions
    virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
        --run-command "touch /var/log/cve-sync.log" \
        --run-command "chown kali:kali /var/log/cve-sync.log" \
        --run-command "chmod 664 /var/log/cve-sync.log"
    
    log_info "CVE sync scripts installed"
}

install_systemd_service() {
    log_info "Installing PAST agent systemd service..."
    
    # Create systemd service file
    cat > "${WORK_DIR}/past-agent.service" << 'EOF'
[Unit]
Description=PAST Security Testing Agent
After=network.target

[Service]
Type=simple
User=kali
WorkingDirectory=/opt/past-agent
ExecStart=/usr/bin/python3 -m agent.server
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    
    virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
        --upload "${WORK_DIR}/past-agent.service:/etc/systemd/system/past-agent.service" \
        --run-command "systemctl enable past-agent.service"
    
    log_info "Systemd service installed"
}

install_cve_sync_timer() {
    log_info "Installing CVE sync systemd timer..."
    
    if [ ! -d "$SCRIPT_DIR/systemd" ]; then
        log_warn "Systemd directory not found, skipping timer installation"
        return
    fi
    
    # Upload systemd service and timer
    if [ -f "$SCRIPT_DIR/systemd/cve-sync.service" ]; then
        virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
            --upload "$SCRIPT_DIR/systemd/cve-sync.service:/etc/systemd/system/cve-sync.service"
        log_info "Installed cve-sync.service"
    fi
    
    if [ -f "$SCRIPT_DIR/systemd/cve-sync.timer" ]; then
        virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
            --upload "$SCRIPT_DIR/systemd/cve-sync.timer:/etc/systemd/system/cve-sync.timer" \
            --run-command "systemctl enable cve-sync.timer"
        log_info "Installed and enabled cve-sync.timer (daily at 2 AM)"
    fi
    
    # Also install cron as fallback
    if [ -f "$SCRIPT_DIR/scripts/cve-sync.cron" ]; then
        virt-customize -a "$IMAGE_DIR/$IMAGE_NAME" \
            --upload "$SCRIPT_DIR/scripts/cve-sync.cron:/etc/cron.d/cve-sync" \
            --run-command "chmod 644 /etc/cron.d/cve-sync"
        log_info "Installed cron job as fallback (disabled by default)"
    fi
    
    log_info "CVE sync automation installed"
}

verify_image() {
    log_info "Verifying image..."
    
    if [ ! -f "$IMAGE_DIR/$IMAGE_NAME" ]; then
        log_error "Image file not found: $IMAGE_DIR/$IMAGE_NAME"
        exit 1
    fi
    
    qemu-img info "$IMAGE_DIR/$IMAGE_NAME"
    
    log_info "Image verification complete"
}

cleanup() {
    log_info "Cleaning up temporary files..."
    rm -rf "$WORK_DIR"
}

main() {
    log_info "Starting PAST-redbox Kali VM build..."
    
    check_dependencies
    download_kali_image
    customize_image
    copy_agent_to_image
    install_cve_sync_scripts
    install_systemd_service
    install_cve_sync_timer
    verify_image
    
    log_info ""
    log_info "=========================================="
    log_info "VM image built successfully!"
    log_info "Image: $IMAGE_DIR/$IMAGE_NAME"
    log_info "=========================================="
    log_info ""
    log_info "Features enabled:"
    log_info "  ✓ All Kali Linux tools (kali-linux-everything)"
    log_info "  ✓ CVE/Vulnerability databases pre-loaded"
    log_info "  ✓ Daily CVE sync (systemd timer at 2 AM)"
    log_info "  ✓ Manual sync command: cve-catchup"
    log_info "  ✓ PAST agent with AI planning"
    log_info ""
    log_info "Next steps:"
    log_info "  1. Configure SSH keys: ./scripts/gen-ssh-keys.sh"
    log_info "  2. Start a VM: ./vm/run-qemu.sh <instance-id>"
    log_info "  3. SSH into VM and run: cve-catchup --help"
    log_info "  4. Or use the controller API"
    
    read -p "Clean up temporary files? [Y/n] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
        cleanup
    fi
}

main "$@"
