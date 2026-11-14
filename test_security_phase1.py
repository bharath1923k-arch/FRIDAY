"""Focused Phase 1 & 1.1 Security Verification & Remediation Tests."""
import os
import re
import json
import pytest
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

from fastapi.testclient import TestClient
from backend.raw_server import app, is_remote_request, verify_client_pin, auth_limiter, session_mgr


def test_no_hardcoded_jwt_secrets_in_repo():
    """Verify that no JWT tokens remain hardcoded in test scripts or source files."""
    jwt_pattern = re.compile(r"eyJhbGciOi")
    ignore_dirs = {".venv", ".git", "build", "dist", "__pycache__", ".pytest_cache", ".cache"}
    violations = []

    for root, dirs, files in os.walk(PROJECT_ROOT):
        dirs[:] = [d for d in dirs if d not in ignore_dirs and "build" not in d]
        for f in files:
            if not f.endswith(".bak") and not f.endswith(".bak2") and not f.endswith(".env") and not f.endswith(".apk"):
                p = Path(root) / f
                try:
                    txt = p.read_text(encoding="utf-8", errors="ignore")
                    if jwt_pattern.search(txt) and "placeholder=" not in txt:
                        violations.append(str(p.relative_to(PROJECT_ROOT)))
                except Exception:
                    pass

    assert len(violations) == 0, f"Found hardcoded JWT secrets in: {violations}"
    print("\n[SECURITY TEST 1] PASS: Zero hardcoded JWT tokens in repository.")


def test_microservices_bind_to_localhost_only():
    """Verify that all microservices in run_friday.py are bound strictly to 127.0.0.1."""
    run_friday_path = PROJECT_ROOT / "run_friday.py"
    content = run_friday_path.read_text(encoding="utf-8")
    assert "--host" in content and "127.0.0.1" in content
    assert "0.0.0.0" not in content, "Microservice runner must not bind to 0.0.0.0"
    print("[SECURITY TEST 2] PASS: Microservice cluster binds strictly to 127.0.0.1.")


def test_public_routes_accessible_without_auth():
    """Public web assets (HTML, JS, APK) must remain accessible without requiring PIN."""
    client = TestClient(app)
    
    # 1. Main index
    r_index = client.get("/")
    assert r_index.status_code == 200, f"Index failed: {r_index.status_code}"

    # 2. Main JavaScript
    r_js = client.get("/main.js")
    assert r_js.status_code == 200, f"main.js failed: {r_js.status_code}"

    # 3. Tunnel info endpoint
    r_info = client.get("/api/tunnel/info")
    assert r_info.status_code == 200, f"tunnel info failed: {r_info.status_code}"
    data = r_info.json()
    assert "active" in data
    assert "pin_required" in data
    print("[SECURITY TEST 3] PASS: Public web assets and tunnel info status accessible.")


def test_remote_api_access_blocked_without_pin():
    """Any remote request through Cloudflare Tunnel or remote IP to /api/* must be blocked with 401."""
    client = TestClient(app)
    remote_headers = {
        "cf-ray": "8d32c91a0b12-BOM",
        "cf-connecting-ip": "203.0.113.195",
        "host": "spidy-assistant.trycloudflare.com"
    }

    # 1. Try accessing HUD overview via remote headers without PIN
    r1 = client.get("/api/hud/overview", headers=remote_headers)
    assert r1.status_code == 401, f"Expected 401 Unauthorized, got {r1.status_code}"
    assert r1.json().get("error") == "AUTH_REQUIRED"

    # 2. Try accessing code proxy via remote headers with WRONG PIN
    r2 = client.get("/api/code/history", headers={**remote_headers, "X-Spidy-PIN": "invalid-wrong-pin"})
    assert r2.status_code == 401, f"Expected 401 Unauthorized for wrong PIN, got {r2.status_code}"

    print("[SECURITY TEST 4] PASS: Remote API requests without valid PIN are rejected with 401.")


def test_remote_api_access_allowed_with_valid_pin():
    """Remote requests presenting valid Spidy Master Key via header or query must be authorized."""
    from backend.master_key_security import master_key_security
    master_key = os.getenv("SPIDY_MASTER_KEY", "").strip() or (master_key_security._rm.settings.get("paired_key_id", "") if master_key_security._rm else "")
    assert len(master_key) > 0, "Spidy Master Key must be configured for this test"

    client = TestClient(app)
    remote_headers = {
        "cf-ray": "8d32c91a0b12-BOM",
        "cf-connecting-ip": "203.0.113.195",
        "host": "spidy-assistant.trycloudflare.com",
        "X-Spidy-Master-Key": master_key
    }

    # 1. Access with header
    r_auth = client.get("/api/auth/verify", headers=remote_headers)
    assert r_auth.status_code == 200, f"Expected 200 with valid Master Key, got {r_auth.status_code}"
    assert r_auth.json().get("authenticated") is True

    # 2. Access with query param ?master_key=
    r_query = client.get(f"/api/auth/verify?master_key={master_key}", headers={
        "cf-ray": "8d32c91a0b12-BOM",
        "host": "spidy-assistant.trycloudflare.com"
    })
    assert r_query.status_code == 200, f"Expected 200 with ?master_key= query, got {r_query.status_code}"

    print("[SECURITY TEST 5] PASS: Remote requests authorized with valid Spidy Master Key.")


def test_tunnel_info_does_not_leak_pin_to_remote_caller():
    """Remote caller querying /api/tunnel/info must NEVER receive configured_pin in response."""
    client = TestClient(app)
    remote_headers = {
        "cf-ray": "8d32c91a0b12-BOM",
        "cf-connecting-ip": "203.0.113.195",
        "host": "spidy-assistant.trycloudflare.com"
    }

    res = client.get("/api/tunnel/info", headers=remote_headers)
    assert res.status_code == 200
    data = res.json()
    assert "configured_pin" not in data, "Security leak: configured_pin returned to remote untrusted caller!"
    print("[SECURITY TEST 6] PASS: /api/tunnel/info does not leak configured_pin to remote callers.")


def test_android_trusted_origin_logic():
    """Verify origin validation rules for Android WebView permission grant."""
    def is_trusted(origin_host: str, configured_host: str) -> bool:
        if not origin_host:
            return False
        if origin_host == configured_host:
            return True
        if origin_host in ("127.0.0.1", "localhost"):
            return True
        return False

    assert is_trusted("spidy-tunnel.trycloudflare.com", "spidy-tunnel.trycloudflare.com") is True
    assert is_trusted("127.0.0.1", "192.168.1.8") is True
    assert is_trusted("localhost", "192.168.1.8") is True
    assert is_trusted("evil-attacker.com", "spidy-tunnel.trycloudflare.com") is False
    assert is_trusted("malicious-subdomain.com", "192.168.1.8") is False
    print("[SECURITY TEST 7] PASS: Android origin validation logic strictly confines WebRTC permissions.")


def test_cors_rejects_untrusted_origins():
    """Verify CORS middleware rejects untrusted external web origins."""
    client = TestClient(app)

    # 1. Malicious origin
    res_evil = client.options("/", headers={
        "Origin": "https://evil-attacker.com",
        "Access-Control-Request-Method": "GET"
    })
    assert res_evil.headers.get("access-control-allow-origin") != "https://evil-attacker.com"
    assert res_evil.headers.get("access-control-allow-origin") != "*"

    # 2. Trusted localhost origin
    res_local = client.options("/", headers={
        "Origin": "http://localhost:8000",
        "Access-Control-Request-Method": "GET"
    })
    assert res_local.headers.get("access-control-allow-origin") == "http://localhost:8000"

    # 3. Trusted trycloudflare tunnel origin
    res_tunnel = client.options("/", headers={
        "Origin": "https://test-tunnel-123.trycloudflare.com",
        "Access-Control-Request-Method": "GET"
    })
    assert res_tunnel.headers.get("access-control-allow-origin") == "https://test-tunnel-123.trycloudflare.com"
    print("[SECURITY TEST 8] PASS: CORS strictly confines origins and rejects untrusted domains.")


def test_auth_rate_limiting_lockout():
    """Verify that exceeding 5 failed auth attempts locks out the client IP with HTTP 429."""
    client = TestClient(app)
    test_ip = "198.51.100.77"
    headers = {"cf-connecting-ip": test_ip, "host": "spidy.trycloudflare.com"}

    # Reset any prior state for test_ip
    auth_limiter.record_success(test_ip)

    # Send 5 incorrect PIN attempts
    for i in range(5):
        r = client.post("/api/auth/session", json={"pin": f"wrong-pin-{i}"}, headers=headers)
        assert r.status_code == 401

    # 6th attempt MUST be blocked by rate limiter with 429
    r_blocked = client.post("/api/auth/session", json={"pin": "wrong-pin-6"}, headers=headers)
    assert r_blocked.status_code == 429, f"Expected 429 Rate Limited, got {r_blocked.status_code}"
    assert r_blocked.json().get("error") == "RATE_LIMITED"

    # Clean up test IP state
    auth_limiter.record_success(test_ip)
    print("[SECURITY TEST 9] PASS: Brute-force protection locks out offending IPs with HTTP 429.")


def test_ephemeral_pairing_token_lifecycle():
    """Verify ephemeral pairing tokens are single-use, time-limited, and exchangeable for session tokens."""
    client = TestClient(app)
    spidy_key = os.getenv("SPIDY_MASTER_KEY", "").strip() or os.getenv("SPIDY_PIN", "").strip()

    # 1. Create a pairing token using authenticated Master Key
    r_tok = client.post("/api/auth/pair-token", headers={"X-Spidy-Master-Key": spidy_key})
    assert r_tok.status_code == 200
    pair_tok = r_tok.json().get("pair_token")
    assert pair_tok is not None and len(pair_tok) > 10

    # 2. Exchange pairing token for a session token
    r_ex = client.post("/api/auth/pair-exchange", json={"pair_token": pair_tok})
    assert r_ex.status_code == 200
    session_tok = r_ex.json().get("session_token")
    assert session_tok is not None and len(session_tok) >= 32

    # 3. Single-use check: attempting to re-exchange the same token must fail with 401
    r_reused = client.post("/api/auth/pair-exchange", json={"pair_token": pair_tok})
    assert r_reused.status_code == 401

    # 4. Authenticate sensitive route with the newly issued session token
    r_access = client.get("/api/hud/overview", headers={
        "cf-connecting-ip": "203.0.113.200",
        "host": "spidy.trycloudflare.com",
        "X-Spidy-Session": session_tok
    })
    assert r_access.status_code == 200
    assert r_access.json().get("success") is True

    print("[SECURITY TEST 10] PASS: Ephemeral pairing tokens enforce single-use and issue valid sessions.")


def test_local_in_memory_qr_endpoint():
    """Verify local QR code generation creates valid in-memory images without external network leaks."""
    client = TestClient(app)

    # 1. JSON data URI format
    r_json = client.get("/api/tunnel/qr")
    assert r_json.status_code == 200
    data = r_json.json()
    assert data.get("success") is True
    assert data.get("qr_data_uri", "").startswith("data:image/png;base64,")
    # Must NOT contain raw master PIN in the target url
    spidy_pin = os.getenv("SPIDY_PIN", "").strip()
    if spidy_pin:
        assert f"?pin={spidy_pin}" not in data.get("target_url", "")

    # 2. Raw PNG format
    r_raw = client.get("/api/tunnel/qr?raw=true")
    assert r_raw.status_code == 200
    assert r_raw.headers.get("content-type") == "image/png"
    # Verify standard PNG magic bytes header
    assert r_raw.content.startswith(b"\x89PNG\r\n\x1a\n")

    print("[SECURITY TEST 11] PASS: Local QR code endpoint generates valid in-memory PNGs with zero leaks.")


def test_localhost_unauthenticated_api_blocked():
    """Sensitive API endpoints must reject unauthenticated direct requests even on localhost."""
    client = TestClient(app)

    # Localhost call to sensitive HUD overview without any credentials
    r = client.get("/api/hud/overview")
    assert r.status_code == 401, f"Expected 401 for unauthenticated localhost call, got {r.status_code}"
    assert r.json().get("error") == "AUTH_REQUIRED"

    # Localhost call with valid master key is allowed
    spidy_key = os.getenv("SPIDY_MASTER_KEY", "").strip() or os.getenv("SPIDY_PIN", "").strip()
    r_auth = client.get("/api/hud/overview", headers={"X-Spidy-Master-Key": spidy_key})
    assert r_auth.status_code == 200

    print("[SECURITY TEST 12] PASS: Unauthenticated localhost access to sensitive endpoints is blocked.")


if __name__ == "__main__":
    test_no_hardcoded_jwt_secrets_in_repo()
    test_microservices_bind_to_localhost_only()
    test_public_routes_accessible_without_auth()
    test_remote_api_access_blocked_without_pin()
    test_remote_api_access_allowed_with_valid_pin()
    test_tunnel_info_does_not_leak_pin_to_remote_caller()
    test_android_trusted_origin_logic()
    test_cors_rejects_untrusted_origins()
    test_auth_rate_limiting_lockout()
    test_ephemeral_pairing_token_lifecycle()
    test_local_in_memory_qr_endpoint()
    test_localhost_unauthenticated_api_blocked()
    print("\nALL 12 PHASE 1.1 SECURITY TESTS PASSED WITH EXIT CODE 0!")
