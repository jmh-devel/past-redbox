#!/usr/bin/env bash
# Generate SSH keys for VM access

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KEY_DIR="${SCRIPT_DIR}/../vm/keys"
KEY_NAME="past_kali"

mkdir -p "$KEY_DIR"

if [ -f "$KEY_DIR/$KEY_NAME" ]; then
    echo "SSH key already exists: $KEY_DIR/$KEY_NAME"
    read -p "Regenerate? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Keeping existing key"
        exit 0
    fi
    rm -f "$KEY_DIR/$KEY_NAME" "$KEY_DIR/${KEY_NAME}.pub"
fi

echo "Generating SSH key pair..."
ssh-keygen -t ed25519 -f "$KEY_DIR/$KEY_NAME" -N "" -C "past-redbox-vm-access"

echo ""
echo "✅ SSH keys generated:"
echo "  Private key: $KEY_DIR/$KEY_NAME"
echo "  Public key:  $KEY_DIR/${KEY_NAME}.pub"
echo ""
echo "Public key content (add this to VM's authorized_keys):"
cat "$KEY_DIR/${KEY_NAME}.pub"
echo ""
echo "During VM build, this key will be automatically added to the kali user."
