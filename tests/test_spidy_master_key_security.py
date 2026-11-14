"""Unit and Integration Tests for Spidy Master Key Security in Friday."""
import os
import pytest
from starlette.testclient import TestClient

from backend.master_key_security import master_key_security
from backend.raw_server import app


def test_master_key_security_status():
    """Verify Spidy Master Key configuration and pairing telemetry."""
    status = master_key_security.get_status()
    assert status["active"] is True
    assert status["security_type"] == "SPIDY_MASTER_KEY"
    assert status["is_paired"] is True
    assert len(status["paired_volume_serial"]) > 0


def test_physical_usb_master_key_detection():
    """Verify physical USB detection and .spidykey signature verification."""
    is_valid, msg, details = master_key_security.verify_physical_usb()
    # The user currently has their paired HP V222W key plugged in
    assert is_valid is True, f"Physical USB key verification failed: {msg}"
    assert "HP V222W" in details.get("volume_name", "")
    assert details.get("volume_serial") == "D86B-6E69"
    assert details.get("verified") is True


def test_master_key_passcode_verification():
    """Verify cryptographic passcode and key ID matching."""
    settings = master_key_security._rm.settings
    paired_key_id = settings.get("paired_key_id", "")
    master_secret = settings.get("master_secret_hex", "")

    # Valid key ID / secret must pass
    assert master_key_security.verify_master_passcode(paired_key_id) is True
    assert master_key_security.verify_master_passcode(master_secret) is True

    # Bogus key must fail
    assert master_key_security.verify_master_passcode("invalid_random_key_12345") is False
    assert master_key_security.verify_master_passcode("") is False


def test_master_key_status_endpoint():
    """Verify /api/security/master-key/status public endpoint."""
    client = TestClient(app)
    res = client.get("/api/security/master-key/status")
    assert res.status_code == 200
    data = res.json()
    assert data["security_type"] == "SPIDY_MASTER_KEY"
    assert data["is_paired"] is True
    assert data["physical_usb_present"] is True


def test_master_key_unlock_endpoint():
    """Verify /api/auth/master-key-unlock issues authenticated session from physical key."""
    client = TestClient(app)
    res = client.post("/api/auth/master-key-unlock")
    assert res.status_code == 200
    data = res.json()
    assert data["authenticated"] is True
    assert data["auth_method"] == "physical_usb"
    assert len(data["session_token"]) > 20


def test_remote_request_rejects_without_master_key():
    """Remote caller without session or master key must be rejected with 401."""
    client = TestClient(app)
    remote_headers = {
        "cf-ray": "8d32c91a0b12-BOM",
        "cf-connecting-ip": "203.0.113.195",
        "host": "spidy-assistant.trycloudflare.com"
    }
    res = client.get("/api/hud/overview", headers=remote_headers)
    assert res.status_code == 401
    assert "AUTH_REQUIRED" in res.text


def test_remote_request_accepts_valid_master_key():
    """Remote caller with valid X-Spidy-Master-Key must be authorized."""
    client = TestClient(app)
    settings = master_key_security._rm.settings
    paired_key_id = settings.get("paired_key_id", "")

    remote_headers = {
        "cf-ray": "8d32c91a0b12-BOM",
        "cf-connecting-ip": "203.0.113.195",
        "host": "spidy-assistant.trycloudflare.com",
        "X-Spidy-Master-Key": paired_key_id
    }
    res = client.get("/api/auth/verify", headers=remote_headers)
    assert res.status_code == 200
    assert res.json().get("authenticated") is True
    assert res.json().get("type") == "master_key"
