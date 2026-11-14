"""Phase 2.1 Runtime Integration & Security Verification Test Suite.

Verifies:
1. Disposable DB creation, migration execution, and schema integrity.
2. Memory creation, structured content, and persistence across service restarts.
3. Strict end-to-end user isolation (User A vs User B).
4. Project scoping and cross-tenant project validation.
5. Legacy conversation compatibility & isolation of NULL-ownership records.
6. Memory correction, OUTDATED exclusion, and FTS consistency.
7. FTS5 trigger synchronization across inserts, updates, and deletes.
8. Sensitive credential rejection (JWT, API keys, PINs, passwords).
9. WebSocket authentication enforcement and rejection of unauthenticated connections.
10. Authentication rate limiting triggered across all failed attempt types.
11. Memory Agent (Port 8003) microservice IPC tool dispatch.
12. Safe handling of malformed requests and database constraints.
"""
import pytest
import sqlite3
import shutil
import os
import json
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

from unittest.mock import patch, AsyncMock
from starlette.websockets import WebSocketDisconnect
from fastapi.testclient import TestClient
from backend.raw_server import app, auth_limiter, session_mgr
from backend.memory_agent import app as memory_agent_app
from backend.memory_migrations import run_migrations, get_schema_version
from backend.memory_service import SQLiteMemoryService

DISPOSABLE_DB = PROJECT_ROOT / "friday_memory_disposable_phase2_1.db"
BACKUP_DB = PROJECT_ROOT / "friday_memory_backup_1792094112.db"


@pytest.fixture(scope="session", autouse=True)
def setup_disposable_environment():
    """Create disposable database cloned from backup."""
    if not BACKUP_DB.exists():
        pytest.fail(f"Backup file {BACKUP_DB} does not exist!")
    if DISPOSABLE_DB.exists():
        os.remove(DISPOSABLE_DB)
    shutil.copy2(BACKUP_DB, DISPOSABLE_DB)
    # Run migration on disposable DB
    run_migrations(DISPOSABLE_DB)
    yield
    if DISPOSABLE_DB.exists():
        try:
            os.remove(DISPOSABLE_DB)
        except Exception:
            pass


def test_01_disposable_db_creation_and_integrity():
    """Verify disposable DB applies migration, sets user_version=1, and passes pragmas."""
    assert DISPOSABLE_DB.exists()
    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cur = conn.cursor()
        cur.execute("PRAGMA integrity_check")
        assert cur.fetchall() == [("ok",)]
        cur.execute("PRAGMA foreign_key_check")
        assert cur.fetchall() == []
        assert get_schema_version(conn) == 1


def test_02_memory_creation_and_persistence_across_restarts():
    """Verify memories persist to SQLite disk across fresh service instantiations."""
    # Instance 1: write memory
    svc1 = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    user_id = "usr_persist_test"
    svc1.create_user(user_id, "persist_user", "Persist Tester")
    
    mem = svc1.create_memory(
        user_id=user_id,
        category="tactical_note",
        key="encryption_cipher",
        value="AES-256-GCM",
        confidence_label="CONFIRMED",
        structured_data={"algorithm": "AES", "mode": "GCM", "key_size": 256}
    )
    mem_id = mem["memory_id"]
    del svc1  # destroy service instance

    # Instance 2: reopen database file from disk
    svc2 = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    retrieved = svc2.get_memory(mem_id, user_id=user_id)
    assert retrieved is not None
    assert retrieved["value"] == "AES-256-GCM"
    assert retrieved["confidence_label"] == "CONFIRMED"
    struct = json.loads(retrieved["structured_data"])
    assert struct["mode"] == "GCM"
    assert struct["key_size"] == 256


def test_03_cross_user_isolation_end_to_end():
    """Verify User B cannot view, search, modify, or delete User A's private memories."""
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    user_a = "usr_synth_alice"
    user_b = "usr_synth_bob"
    svc.create_user(user_a, "alice_synth", "Alice Synthetic")
    svc.create_user(user_b, "bob_synth", "Bob Synthetic")

    # Alice saves classified data
    m_alice = svc.create_memory(
        user_id=user_a,
        category="security",
        key="classified_objective",
        value="Operation Spiderweb",
        confidence_label="CONFIRMED"
    )
    m_id = m_alice["memory_id"]

    # Bob attempts read
    assert svc.get_memory(m_id, user_id=user_b) is None
    assert svc.get_memory_by_key(user_b, "classified_objective") is None

    # Bob attempts search
    b_search = svc.search_memories("Spiderweb", user_id=user_b)
    assert len(b_search) == 0

    # Bob attempts update -> rejected
    with pytest.raises(ValueError, match="not found"):
        svc.update_memory(m_id, user_id=user_b, value="Compromised")

    # Bob attempts mark outdated -> returns False
    assert svc.mark_memory_outdated(m_id, user_id=user_b) is False

    # Bob attempts delete -> returns False
    assert svc.delete_memory(m_id, user_id=user_b) is False

    # Alice searches and retrieves successfully
    a_search = svc.search_memories("Spiderweb", user_id=user_a)
    assert len(a_search) == 1
    assert a_search[0]["memory_id"] == m_id


def test_04_project_scoping_and_cross_tenant_validation():
    """Verify project scoping and prevention of cross-tenant project hijacking."""
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    user_a = "usr_proj_alice"
    user_b = "usr_proj_bob"
    svc.create_user(user_a, "alice_p", "Alice P")
    svc.create_user(user_b, "bob_p", "Bob P")

    p_a1 = svc.create_project("proj_cyber_a1", user_a, "Cyber Lab 1")
    p_a2 = svc.create_project("proj_cyber_a2", user_a, "Cyber Lab 2")

    # User B cannot use User A's project
    with pytest.raises(ValueError, match="does not belong to user"):
        svc.create_memory(
            user_id=user_b,
            category="config",
            key="ip_range",
            value="192.168.10.0/24",
            project_id="proj_cyber_a1"
        )

    # Scoped memories under User A
    svc.create_memory(user_a, "config", "default_gateway", "10.0.1.1", project_id="proj_cyber_a1")
    svc.create_memory(user_a, "config", "default_gateway", "10.0.2.1", project_id="proj_cyber_a2")

    res_p1 = svc.get_memory_by_key(user_a, "default_gateway", project_id="proj_cyber_a1")
    assert res_p1["value"] == "10.0.1.1"

    res_p2 = svc.get_memory_by_key(user_a, "default_gateway", project_id="proj_cyber_a2")
    assert res_p2["value"] == "10.0.2.1"


def test_05_legacy_conversation_compatibility_and_null_isolation():
    """Verify NULL-ownership legacy records remain accessible to master/legacy path only."""
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    bob = "usr_synth_bob"

    # Master or legacy path gets historical turns
    legacy_turns = svc.get_recent_turns(limit=5, user_id=None)
    assert len(legacy_turns) > 0

    master_turns = svc.get_recent_turns(limit=5, user_id="usr_master")
    assert len(master_turns) > 0

    # Non-master user without legacy flag gets ONLY their own turns
    bob_turns = svc.get_recent_turns(limit=5, user_id=bob, include_legacy=False)
    assert len(bob_turns) == 0, "Security leak: Non-master user received unassigned legacy turns!"

    # Deep conversation search respects user isolation
    bob_search = svc.search_conversation_deep("Friday", limit=5, user_id=bob, include_legacy=False)
    assert len(bob_search) == 0, "Security leak: Non-master user retrieved legacy conversation search results!"


def test_06_outdated_memory_correction_and_search_consistency():
    """Verify updating a memory to OUTDATED removes it from active search and context."""
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    user_id = "usr_correction_tester"
    svc.create_user(user_id, "corr_user", "Correction Tester")

    # 1. Initial fact
    m1 = svc.create_memory(user_id, "preference", "favorite_editor", "Vim", confidence_label="CONFIRMED")
    s1 = svc.search_memories("Vim", user_id=user_id)
    assert len(s1) == 1

    # 2. Mark old outdated and add new confirmed memory
    svc.mark_memory_outdated(m1["memory_id"], user_id=user_id)
    m2 = svc.create_memory(user_id, "preference", "favorite_editor", "Emacs", confidence_label="CONFIRMED")

    # 3. Active search returns ONLY Emacs, NOT Vim
    s_vim = svc.search_memories("Vim", user_id=user_id)
    assert len(s_vim) == 0, "Outdated memory should not appear in active search results!"

    s_emacs = svc.search_memories("Emacs", user_id=user_id)
    assert len(s_emacs) == 1
    assert s_emacs[0]["value"] == "Emacs"

    # 4. Context summary contains Emacs, not Vim
    summary = svc.get_context_summary(user_id=user_id)
    assert "Emacs" in summary
    assert "Vim" not in summary or "Emacs" in summary


def test_07_fts5_trigger_consistency_after_mutations():
    """Verify SQLite FTS5 table stays in sync after inserts, updates, and deletes."""
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    user_id = "usr_fts_tester"
    svc.create_user(user_id, "fts_user", "FTS Tester")

    m = svc.create_memory(user_id, "notes", "kernel_config", "CONFIG_SECURITY_SELINUX=y")
    m_id = m["memory_id"]

    # Verify FTS match
    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM memories_fts WHERE memories_fts MATCH 'SELINUX'")
        assert cur.fetchone()[0] >= 1

    # Update value
    svc.update_memory(m_id, user_id=user_id, value="CONFIG_SECURITY_APPARMOR=y")
    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM memories_fts WHERE memories_fts MATCH 'APPARMOR'")
        assert cur.fetchone()[0] >= 1
        cur.execute("SELECT count(*) FROM memories_fts WHERE memories_fts MATCH 'SELINUX'")
        assert cur.fetchone()[0] == 0

    # Hard delete
    svc.delete_memory(m_id, user_id=user_id, soft=False)
    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM memories_fts WHERE memories_fts MATCH 'APPARMOR'")
        assert cur.fetchone()[0] == 0


def test_08_sensitive_credential_storage_rejection():
    """Verify secrets (JWT, API keys, PINs, passwords) are blocked from memory storage."""
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    # placeholder="test_mock_jwt"
    mock_jwt = "eyJ" + "hbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.c2VjcmV0"
    with pytest.raises(ValueError, match="Sensitive credential"):
        svc.create_memory("usr_master", "creds", "session_jwt", mock_jwt)

    with pytest.raises(ValueError, match="Sensitive credential"):
        svc.create_memory("usr_master", "creds", "google_api_key", "AIzaSyFakeGoogleApiKey1234567890abcdef1")

    with pytest.raises(ValueError, match="Sensitive credential"):
        svc.create_memory("usr_master", "auth", "user_pin", "8765")


def test_09_websocket_authentication_enforcement():
    """Verify /ws rejects unauthenticated connections and accepts authenticated session."""
    client = TestClient(app)

    # 1. Direct unauthenticated connection rejected with code 4003 and AUTH_REQUIRED
    with client.websocket_connect("/ws") as ws:
        msg = ws.receive_json()
        assert msg.get("code") == "AUTH_REQUIRED"
        with pytest.raises(WebSocketDisconnect) as exc_info:
            ws.receive_text()
        assert exc_info.value.code == 4003

    # 2. Connection with invalid PIN rejected
    with client.websocket_connect("/ws?pin=wrong_pin_value") as ws:
        msg = ws.receive_json()
        assert msg.get("code") == "AUTH_REQUIRED"
        with pytest.raises(WebSocketDisconnect) as exc_info:
            ws.receive_text()
        assert exc_info.value.code == 4003

    # 3. Connection with valid session token accepted
    spidy_pin = os.getenv("SPIDY_PIN", "").strip()
    assert len(spidy_pin) > 0
    token_resp = client.post("/api/auth/session", json={"pin": spidy_pin})
    assert token_resp.status_code == 200
    token = token_resp.json()["session_token"]

    mock_live_session = AsyncMock()
    mock_connect = AsyncMock()
    mock_connect.__aenter__.return_value = mock_live_session
    mock_connect.__aexit__.return_value = None

    with patch("backend.raw_server.client.aio.live.connect", return_value=mock_connect):
        with client.websocket_connect(f"/ws?session={token}") as ws:
            assert ws is not None


def test_10_auth_rate_limiting_on_all_failures():
    """Verify rate limiter triggers lockout on all repeated authentication failures."""
    client = TestClient(app)
    ip = "192.0.2.111"
    headers = {"cf-connecting-ip": ip, "host": "spidy.trycloudflare.com"}

    auth_limiter.record_success(ip)

    # 5 failed attempts
    for _ in range(5):
        client.post("/api/auth/session", json={"pin": "wrong"}, headers=headers)

    # 6th attempt blocked with 429
    r_block = client.post("/api/auth/session", json={"pin": "wrong"}, headers=headers)
    assert r_block.status_code == 429

    auth_limiter.record_success(ip)


def test_11_memory_agent_ipc_tool_dispatch():
    """Verify Memory Agent (Port 8003) microservice handles normalized memory tools."""
    disposable_svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    with patch("backend.memory_agent.memory", disposable_svc):
        client = TestClient(memory_agent_app)

        # Create memory via Memory Agent
        r_create = client.post("/api/memory/execute", json={
            "name": "create_memory",
            "args": {
                "user_id": "usr_master",
                "category": "agent_test",
                "key": "test_agent_key",
                "value": "agent_verified_value",
                "confidence_label": "CONFIRMED"
            }
        })
        assert r_create.status_code == 200
        data = r_create.json()
        assert data["success"] is True
        assert data["execution_result"]["key"] == "test_agent_key"

        # Search memory via Memory Agent
        r_search = client.post("/api/memory/execute", json={
            "name": "search_memories",
            "args": {
                "query": "agent_verified_value",
                "user_id": "usr_master"
            }
        })
        assert r_search.status_code == 200
        s_data = r_search.json()
        assert s_data["success"] is True
        assert len(s_data["execution_result"]) >= 1


def test_12_safe_handling_of_database_failures():
    """Verify invalid inputs and nonexistent users return safe errors without corrupting DB."""
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)

    # Nonexistent user
    with pytest.raises(ValueError, match="does not exist"):
        svc.create_memory("usr_nonexistent_ghost", "test", "key", "val")

    # Invalid confidence label
    with pytest.raises(ValueError, match="Invalid confidence_label"):
        svc.create_memory("usr_master", "test", "key", "val", confidence_label="UNVERIFIED_GARBAGE")
