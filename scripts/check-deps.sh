#!/usr/bin/env bash
# Check for required system dependencies

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

missing_deps=()
optional_missing=()

echo "Checking required dependencies..."
echo ""

# Required dependencies
required_deps=(
    "docker:Docker"
    "docker-compose:Docker Compose"
    "python3:Python 3"
    "git:Git"
)

# Optional dependencies (for VM building)
optional_deps=(
    "qemu-system-x86_64:QEMU"
    "qemu-img:QEMU utilities"
    "virt-customize:libguestfs-tools"
)

for dep in "${required_deps[@]}"; do
    IFS=':' read -r cmd name <<< "$dep"
    if command -v "$cmd" &> /dev/null; then
        echo -e "${GREEN}✓${NC} $name"
    else
        echo -e "${RED}✗${NC} $name (REQUIRED)"
        missing_deps+=("$name")
    fi
done

echo ""
echo "Checking optional dependencies (for VM building)..."
echo ""

for dep in "${optional_deps[@]}"; do
    IFS=':' read -r cmd name <<< "$dep"
    if command -v "$cmd" &> /dev/null; then
        echo -e "${GREEN}✓${NC} $name"
    else
        echo -e "${YELLOW}✗${NC} $name (optional)"
        optional_missing+=("$name")
    fi
done

echo ""

if [ ${#missing_deps[@]} -ne 0 ]; then
    echo -e "${RED}Missing required dependencies:${NC}"
    printf '  - %s\n' "${missing_deps[@]}"
    echo ""
    echo "Install them with:"
    echo "  Ubuntu/Debian: sudo apt install docker.io docker-compose python3 git"
    echo "  Fedora/RHEL:   sudo dnf install docker docker-compose python3 git"
    echo "  macOS:         brew install docker docker-compose python3 git"
    exit 1
fi

if [ ${#optional_missing[@]} -ne 0 ]; then
    echo -e "${YELLOW}Missing optional dependencies (needed for VM building):${NC}"
    printf '  - %s\n' "${optional_missing[@]}"
    echo ""
    echo "Install them with:"
    echo "  Ubuntu/Debian: sudo apt install qemu-system-x86 qemu-utils libguestfs-tools"
    echo "  Fedora/RHEL:   sudo dnf install qemu-system-x86 qemu-img libguestfs-tools"
    echo ""
    echo "You can still run the controller and web UI without these."
fi

echo -e "${GREEN}✅ All required dependencies satisfied${NC}"

# Check KVM
if [ -c /dev/kvm ]; then
    if [ -r /dev/kvm ] && [ -w /dev/kvm ]; then
        echo -e "${GREEN}✓${NC} KVM available"
    else
        echo -e "${YELLOW}!${NC} KVM device exists but not accessible"
        echo "  Run: sudo usermod -aG kvm $USER && newgrp kvm"
    fi
else
    echo -e "${YELLOW}!${NC} KVM not available (VMs will run slower)"
fi

exit 0
