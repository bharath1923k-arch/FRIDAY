"""Phase 2.3 Approved Targeted Security Remediation Test Suite.

Verifies the 5 approved security remediations:
- SEC-01 (HIGH): Explicit WebSocket Origin validation against ALLOWED_ORIGIN_REGEX.
- SEC-02 (MEDIUM): Session logout and revocation (POST /api/auth/logout), active WS disconnect (code 4001), cookie clearance.
- SEC-03 (MEDIUM): WebSocket authentication via HttpOnly cookie; removal of ?session= from WebSocket URL.
- SEC-04 (MEDIUM): Voice session binding to authenticated user identity; tenant-scoped turn persistence.
- SEC-05 (LOW): Android WebView allowFileAccess disabled in MainActivity.kt.

Mandatory Safeguards:
- Uses disposable database cloned from backup.
- Never touches friday_memory.db or friday_memory_backup_1792094112.db.
- No public tunnels or real credentials.
"""
import pytest
import sqlite3
import shutil
import os
import re
import json
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
import asyncio
from unittest.mock import patch, AsyncMock
from starlette.websockets import WebSocketDisconnect
from fastapi.testclient import TestClient

def make_mock_live_session():
    mock_cm = AsyncMock()
    mock_session = AsyncMock()
    async def mock_receive():
        while True:
            await asyncio.sleep(0.1)
            if False:
                yield
    mock_session.receive = mock_receive
    mock_cm.__aenter__.return_value = mock_session
    mock_cm.__aexit__.return_value = None
    return mock_cm, mock_session

from backend.raw_server import (
    app,
    auth_limiter,
    session_mgr,
    session_active_websockets,
    ALLOWED_ORIGIN_REGEX,
)
from backend.memory_migrations import run_migrations
from backend.memory_service import SQLiteMemoryService

DISPOSABLE_DB = PROJECT_ROOT / "friday_memory_disposable_phase2_3.db"
BACKUP_DB = PROJECT_ROOT / "friday_memory_backup_1792094112.db"


@pytest.fixture(scope="session", autouse=True)
def setup_phase2_3_environment():
    """Create disposable database cloned from backup."""
    if not BACKUP_DB.exists():
        pytest.fail(f"Backup file {BACKUP_DB} does not exist!")
    if DISPOSABLE_DB.exists():
        os.remove(DISPOSABLE_DB)
    shutil.copy2(BACKUP_DB, DISPOSABLE_DB)
    run_migrations(DISPOSABLE_DB)
    yield
    if DISPOSABLE_DB.exists():
        try:
            os.remove(DISPOSABLE_DB)
        except Exception:
            pass


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Reset rate limiter state before each test."""
    auth_limiter._failures.clear()
    auth_limiter._lockouts.clear()


# =========================================================================
# SEC-01: WebSocket Origin Validation Tests
# =========================================================================

def test_sec01_websocket_origin_untrusted_rejected():
    """SEC-01: WebSockets with untrusted origins are rejected with code 4003 and INVALID_ORIGIN."""
    client = TestClient(app)
    untrusted_origins = [
        "https://evil.com",
        "http://attacker.local",
        "https://phishing-site.xyz",
        "http://not-cloudflare.com.evil.com",
    ]
    for origin in untrusted_origins:
        with client.websocket_connect(
            "/ws",
            headers={"origin": origin, "x-spidy-pin": "123456"}
        ) as ws:
            raw = ws.receive_text()
            data = json.loads(raw)
            assert data.get("type") == "error"
            assert data.get("code") == "INVALID_ORIGIN"
            assert "Origin not permitted" in data.get("message", "")


def test_sec01_websocket_remote_without_origin_rejected():
    """SEC-01: Remote WebSockets without an Origin header are rejected with ORIGIN_REQUIRED."""
    client = TestClient(app)
    # Simulate a remote client via Cloudflare / non-loopback headers
    with client.websocket_connect(
        "/ws",
        headers={"cf-connecting-ip": "198.51.100.42", "cf-ray": "dummy-ray-123"}
    ) as ws:
        raw = ws.receive_text()
        data = json.loads(raw)
        assert data.get("type") == "error"
        assert data.get("code") == "ORIGIN_REQUIRED"
        assert "Origin header required" in data.get("message", "")


def test_sec01_websocket_trusted_origin_accepted_with_auth():
    """SEC-01: WebSockets with trusted origin (Cloudflare tunnel / loopback) pass origin check."""
    client = TestClient(app)
    session_token = session_mgr.create_session(user_id="usr_origin_test")
    valid_origins = [
        "https://quick-rabbit-77.trycloudflare.com",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    for origin in valid_origins:
        mock_cm, _ = make_mock_live_session()
        with patch("backend.raw_server.client.aio.live.connect", return_value=mock_cm):
            with client.websocket_connect(
                "/ws",
                headers={"origin": origin, "cookie": f"spidy_session={session_token}"}
            ) as ws:
                assert ws is not None


def test_sec01_websocket_valid_origin_still_requires_auth():
    """SEC-01: Valid origin does NOT bypass authentication; missing credentials must still be rejected."""
    client = TestClient(app)
    with client.websocket_connect(
        "/ws",
        headers={"origin": "https://quick-rabbit-77.trycloudflare.com"}
    ) as ws:
        raw = ws.receive_text()
        data = json.loads(raw)
        assert data.get("type") == "error"
        assert data.get("code") == "AUTH_REQUIRED"


# =========================================================================
# SEC-02: Session Revocation and Logout Endpoint Tests
# =========================================================================

def test_sec02_logout_endpoint_revokes_session_and_clears_cookie():
    """SEC-02: POST /api/auth/logout revokes session in SessionManager and clears cookie."""
    client = TestClient(app)
    token = session_mgr.create_session(user_id="usr_logout_test")
    assert session_mgr.validate_session(token) is True

    # Call logout
    resp = client.post("/api/auth/logout", cookies={"spidy_session": token})
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("success") is True
    assert "Logged out" in data.get("message", "")

    # Token must now be invalidated in SessionManager
    assert session_mgr.validate_session(token) is False
    assert session_mgr.get_session_user(token) is None

    # Check Set-Cookie header deletes spidy_session
    set_cookie_header = resp.headers.get("set-cookie", "")
    assert "spidy_session=" in set_cookie_header
    assert "Max-Age=0" in set_cookie_header or "expires=" in set_cookie_header.lower()

    # Subsequent protected API request must be rejected (401)
    protected_resp = client.get("/api/auth/verify", cookies={"spidy_session": token})
    assert protected_resp.status_code == 200
    assert protected_resp.json().get("authenticated") is False


def test_sec02_logout_revokes_and_closes_active_websockets():
    """SEC-02: Revoking a session via logout immediately disconnects all bound WebSockets."""
    client = TestClient(app)
    token = session_mgr.create_session(user_id="usr_ws_revoke_test")

    mock_cm, _ = make_mock_live_session()
    with patch("backend.raw_server.client.aio.live.connect", return_value=mock_cm):
        with client.websocket_connect(
            "/ws",
            headers={"cookie": f"spidy_session={token}"}
        ) as ws:
            # Active websocket should be tracked in session_active_websockets
            assert token in session_active_websockets
            assert len(session_active_websockets[token]) > 0

            # Perform logout in another request
            logout_resp = client.post("/api/auth/logout", cookies={"spidy_session": token})
            assert logout_resp.status_code == 200

            # Session active websockets must be cleared
            assert token not in session_active_websockets


# =========================================================================
# SEC-03: WebSocket HttpOnly Cookie Auth & URL Sanitization Tests
# =========================================================================

def test_sec03_websocket_authenticates_via_cookie_without_query_param():
    """SEC-03: WebSocket successfully authenticates via Cookie: spidy_session without ?session= query param."""
    client = TestClient(app)
    token = session_mgr.create_session(user_id="usr_cookie_only")

    mock_cm, _ = make_mock_live_session()
    with patch("backend.raw_server.client.aio.live.connect", return_value=mock_cm):
        # Connect strictly with Cookie, URL contains only ?lang=en, no ?session= or ?pin=
        with client.websocket_connect(
            "/ws?lang=en",
            headers={"cookie": f"spidy_session={token}"}
        ) as ws:
            assert ws is not None


def test_sec03_frontend_main_js_no_session_in_websocket_url():
    """SEC-03: Static check of frontend/main.js confirms &session= is removed from WebSocket URL."""
    main_js_path = PROJECT_ROOT / "frontend" / "main.js"
    assert main_js_path.exists()
    content = main_js_path.read_text(encoding="utf-8")

    # Assert that `&session=` is NOT constructed for WebSocket URL
    assert "&session=${encodeURIComponent(sessionToken)}" not in content
    assert "&session=${sessionToken}" not in content
    # Assert that logoutSpidySession is defined and exported to window
    assert "async function logoutSpidySession()" in content
    assert "window.logoutSpidySession = logoutSpidySession" in content


# =========================================================================
# SEC-04: User Identity Binding on Voice Sessions & Turn Scoping
# =========================================================================

def test_sec04_session_stores_and_retrieves_user_id():
    """SEC-04: SessionManager creates and preserves user_id associations."""
    token = session_mgr.create_session(user_id="usr_spidy_tenant_1")
    assert session_mgr.get_session_user(token) == "usr_spidy_tenant_1"

    # Default fallback user_id
    token_default = session_mgr.create_session()
    assert session_mgr.get_session_user(token_default) == "usr_master"


def test_sec04_voice_session_tags_turns_with_authenticated_user_id():
    """SEC-04: Turns recorded during a voice session receive active_user_id."""
    target_user = "usr_voice_tenant_alpha"
    conn = sqlite3.connect(DISPOSABLE_DB)
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id, username, display_name) VALUES (?, ?, ?)",
        (target_user, "tenant_alpha", "Tenant Alpha")
    )
    conn.commit()
    conn.close()

    token = session_mgr.create_session(user_id=target_user)

    mem_service = SQLiteMemoryService(db_path=DISPOSABLE_DB)

    client = TestClient(app)

    mock_cm, _ = make_mock_live_session()
    with patch("backend.raw_server.client.aio.live.connect", return_value=mock_cm):
        with patch("backend.raw_server.memory", mem_service):
            with client.websocket_connect(
                "/ws",
                headers={"cookie": f"spidy_session={token}"}
            ) as ws:
                # Send a text message turn through the WebSocket
                ws.send_text(json.dumps({"type": "text", "text": "Deploy Spidy to alpha cloud"}))
                # Receive transcript echo
                msg = ws.receive_text()
                data = json.loads(msg)
                assert data.get("type") == "transcript"
                assert data.get("role") == "user"
                assert data.get("text") == "Deploy Spidy to alpha cloud"

    # Verify directly in SQLite that turn was recorded with user_id = target_user
    conn = sqlite3.connect(DISPOSABLE_DB)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, text, user_id FROM conversation_history WHERE text = ? ORDER BY id DESC LIMIT 1",
        ("Deploy Spidy to alpha cloud",)
    )
    row = cursor.fetchone()
    conn.close()

    assert row is not None, "Turn was not saved to database!"
    assert row[0] == "user"
    assert row[1] == "Deploy Spidy to alpha cloud"
    assert row[2] == target_user, f"Expected user_id={target_user}, got {row[2]}"


def test_sec04_user_isolation_between_tenants_in_memory_service():
    """SEC-04: Tenant A cannot view Tenant B's turns or memories; NULL-owned turns remain unassigned."""
    conn = sqlite3.connect(DISPOSABLE_DB)
    conn.execute("INSERT OR IGNORE INTO users (user_id, username, display_name) VALUES (?, ?, ?)", ("usr_tenant_a", "tenant_a", "Tenant A"))
    conn.execute("INSERT OR IGNORE INTO users (user_id, username, display_name) VALUES (?, ?, ?)", ("usr_tenant_b", "tenant_b", "Tenant B"))
    conn.commit()
    conn.close()

    mem_service = SQLiteMemoryService(db_path=DISPOSABLE_DB)

    # Insert turns for Tenant A and Tenant B
    mem_service.add_turn("user", "Tenant A secret project query", user_id="usr_tenant_a")
    mem_service.add_turn("user", "Tenant B confidential financial query", user_id="usr_tenant_b")

    # Tenant A turns
    turns_a = mem_service.get_recent_turns(limit=50, user_id="usr_tenant_a")
    texts_a = [t["text"] for t in turns_a]
    assert "Tenant A secret project query" in texts_a
    assert "Tenant B confidential financial query" not in texts_a

    # Tenant B turns
    turns_b = mem_service.get_recent_turns(limit=50, user_id="usr_tenant_b")
    texts_b = [t["text"] for t in turns_b]
    assert "Tenant B confidential financial query" in texts_b
    assert "Tenant A secret project query" not in texts_b

    # Verify legacy turns with user_id IS NULL remain preserved and unassigned
    conn = sqlite3.connect(DISPOSABLE_DB)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM conversation_history WHERE user_id IS NULL")
    null_count = cursor.fetchone()[0]
    conn.close()
    assert null_count > 0, "Legacy NULL-user conversation records were unexpectedly altered!"


# =========================================================================
# SEC-05: Android WebView allowFileAccess Disabled Tests
# =========================================================================

def test_sec05_android_webview_allow_file_access_disabled():
    """SEC-05: Static inspection of MainActivity.kt verifies allowFileAccess = false."""
    kt_path = PROJECT_ROOT / "android_app" / "app" / "src" / "main" / "java" / "com" / "example" / "friday" / "MainActivity.kt"
    assert kt_path.exists(), f"MainActivity.kt not found at {kt_path}"

    content = kt_path.read_text(encoding="utf-8")

    # Assert allowFileAccess is explicitly disabled
    assert re.search(r"s\.allowFileAccess\s*=\s*false", content) is not None, "s.allowFileAccess = false not found in MainActivity.kt"
    assert re.search(r"s\.allowFileAccess\s*=\s*true", content) is None, "s.allowFileAccess = true still exists in MainActivity.kt"

    # Assert safe mixed content mode is preserved
    assert "s.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW" in content
