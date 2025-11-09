#!/usr/bin/env bash
# Run QEMU/KVM VM instance for PAST-redbox
# Usage: ./run-qemu.sh <instance-id> [ssh-port]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_DIR="${SCRIPT_DIR}/images"
BASE_IMAGE="past-kali.qcow2"
RUN_DIR="${SCRIPT_DIR}/run"

# Default values
MEMORY="4096"  # MB
CPUS="4"
ENABLE_KVM="true"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

usage() {
    cat << EOF
Usage: $0 <instance-id> [options]

Options:
    -p, --port PORT      SSH forward port (default: 23000)
    -m, --memory MB      Memory in MB (default: 4096)
    -c, --cpus NUM       Number of CPUs (default: 4)
    --no-kvm             Disable KVM acceleration
    -h, --help           Show this help message

Example:
    $0 test-001 -p 23001 -m 2048 -c 2
EOF
}

if [ $# -lt 1 ]; then
    usage
    exit 1
fi

INSTANCE_ID="$1"
shift

# Parse options
SSH_PORT="23000"
while [ $# -gt 0 ]; do
    case "$1" in
        -p|--port)
            SSH_PORT="$2"
            shift 2
            ;;
        -m|--memory)
            MEMORY="$2"
            shift 2
            ;;
        -c|--cpus)
            CPUS="$2"
            shift 2
            ;;
        --no-kvm)
            ENABLE_KVM="false"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

# Validate base image exists
if [ ! -f "$IMAGE_DIR/$BASE_IMAGE" ]; then
    log_error "Base image not found: $IMAGE_DIR/$BASE_IMAGE"
    log_error "Run 'make build-vm' first"
    exit 1
fi

# Create instance directory
INSTANCE_DIR="${RUN_DIR}/${INSTANCE_ID}"
mkdir -p "$INSTANCE_DIR"

INSTANCE_IMAGE="${INSTANCE_DIR}/disk.qcow2"
PID_FILE="${INSTANCE_DIR}/qemu.pid"
MONITOR_SOCKET="${INSTANCE_DIR}/monitor.sock"
LOG_FILE="${INSTANCE_DIR}/qemu.log"

# Check if instance is already running
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p "$PID" > /dev/null 2>&1; then
        log_error "Instance $INSTANCE_ID is already running (PID: $PID)"
        exit 1
    else
        log_info "Removing stale PID file"
        rm -f "$PID_FILE"
    fi
fi

# Create instance-specific image (copy-on-write)
if [ ! -f "$INSTANCE_IMAGE" ]; then
    log_info "Creating instance disk image..."
    qemu-img create -f qcow2 -b "$IMAGE_DIR/$BASE_IMAGE" -F qcow2 "$INSTANCE_IMAGE"
fi

# Check KVM availability
KVM_OPTS=""
if [ "$ENABLE_KVM" = "true" ]; then
    if [ -c /dev/kvm ] && [ -r /dev/kvm ] && [ -w /dev/kvm ]; then
        KVM_OPTS="-enable-kvm -cpu host"
        log_info "KVM acceleration enabled"
    else
        log_error "KVM not available or no permissions for /dev/kvm"
        log_info "Falling back to software emulation (will be slower)"
        log_info "To enable KVM: sudo usermod -aG kvm $USER && newgrp kvm"
        KVM_OPTS=""
    fi
fi

# Build QEMU command
QEMU_CMD=(
    qemu-system-x86_64
    $KVM_OPTS
    -m "$MEMORY"
    -smp "$CPUS"
    -drive "file=${INSTANCE_IMAGE},if=virtio,format=qcow2"
    -net nic,model=virtio
    -net "user,hostfwd=tcp::${SSH_PORT}-:22"
    -nographic
    -monitor "unix:${MONITOR_SOCKET},server,nowait"
    -pidfile "$PID_FILE"
    -daemonize
)

log_info "Starting VM instance: $INSTANCE_ID"
log_info "  Memory: ${MEMORY}MB"
log_info "  CPUs: $CPUS"
log_info "  SSH Port: $SSH_PORT (host) -> 22 (guest)"
log_info "  Monitor: $MONITOR_SOCKET"
log_info "  Logs: $LOG_FILE"

# Start QEMU
"${QEMU_CMD[@]}" 2>&1 | tee "$LOG_FILE"

# Wait a moment and verify it started
sleep 2

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p "$PID" > /dev/null 2>&1; then
        log_info "VM started successfully (PID: $PID)"
        log_info ""
        log_info "To connect via SSH:"
        log_info "  ssh -i vm/keys/past_kali -p $SSH_PORT kali@localhost"
        log_info ""
        log_info "To stop the VM:"
        log_info "  echo 'system_powerdown' | socat - UNIX-CONNECT:${MONITOR_SOCKET}"
        log_info "  or: kill $PID"
        
        # Save connection info
        cat > "${INSTANCE_DIR}/info.txt" << EOF
Instance ID: $INSTANCE_ID
PID: $PID
SSH Port: $SSH_PORT
Started: $(date)
Monitor Socket: $MONITOR_SOCKET
EOF
        
        exit 0
    else
        log_error "VM failed to start (PID file exists but process not running)"
        cat "$LOG_FILE"
        exit 1
    fi
else
    log_error "VM failed to start (no PID file created)"
    cat "$LOG_FILE"
    exit 1
fi
