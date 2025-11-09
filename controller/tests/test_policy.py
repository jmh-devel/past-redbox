"""
Tests for policy enforcement
"""

import pytest
from controller.policy import PolicyEnforcer
import tempfile
import os


@pytest.fixture
def temp_targets_file():
    """Create temporary targets file"""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
        f.write("# Allowed targets\n")
        f.write("192.168.1.0/24\n")
        f.write("testserver.local\n")
        f.write("*.example.com\n")
        f.write("10.0.0.100\n")
        temp_path = f.name
    
    yield temp_path
    
    os.unlink(temp_path)


def test_policy_enforcer_init(temp_targets_file):
    """Test policy enforcer initialization"""
    config = {
        "policy": {
            "allowed_targets_file": temp_targets_file,
            "block_private_ranges": False,
            "block_localhost": True
        }
    }
    
    enforcer = PolicyEnforcer(config)
    assert len(enforcer.allowed_targets) == 4


def test_validate_explicit_ip(temp_targets_file):
    """Test validation of explicit IP"""
    config = {
        "policy": {
            "allowed_targets_file": temp_targets_file,
            "block_private_ranges": False
        }
    }
    
    enforcer = PolicyEnforcer(config)
    assert enforcer.validate_target("10.0.0.100") == True
    assert enforcer.validate_target("10.0.0.101") == False


def test_validate_cidr_range(temp_targets_file):
    """Test validation of CIDR range"""
    config = {
        "policy": {
            "allowed_targets_file": temp_targets_file,
            "block_private_ranges": False
        }
    }
    
    enforcer = PolicyEnforcer(config)
    assert enforcer.validate_target("192.168.1.50") == True
    assert enforcer.validate_target("192.168.2.50") == False


def test_validate_hostname(temp_targets_file):
    """Test validation of hostname"""
    config = {
        "policy": {
            "allowed_targets_file": temp_targets_file
        }
    }
    
    enforcer = PolicyEnforcer(config)
    assert enforcer.validate_target("testserver.local") == True
    assert enforcer.validate_target("other.local") == False


def test_validate_wildcard(temp_targets_file):
    """Test validation of wildcard pattern"""
    config = {
        "policy": {
            "allowed_targets_file": temp_targets_file
        }
    }
    
    enforcer = PolicyEnforcer(config)
    assert enforcer.validate_target("app.example.com") == True
    assert enforcer.validate_target("api.example.com") == True
    assert enforcer.validate_target("example.org") == False


def test_block_localhost(temp_targets_file):
    """Test localhost blocking"""
    config = {
        "policy": {
            "allowed_targets_file": temp_targets_file,
            "block_localhost": True
        }
    }
    
    enforcer = PolicyEnforcer(config)
    assert enforcer.validate_target("127.0.0.1") == False
    assert enforcer.validate_target("::1") == False


def test_block_private_ranges(temp_targets_file):
    """Test private range blocking"""
    config = {
        "policy": {
            "allowed_targets_file": temp_targets_file,
            "block_private_ranges": True
        }
    }
    
    enforcer = PolicyEnforcer(config)
    # Even though 192.168.1.0/24 is in allowed targets, it should be blocked
    assert enforcer.validate_target("192.168.1.50") == False
    assert enforcer.validate_target("10.0.0.100") == False
