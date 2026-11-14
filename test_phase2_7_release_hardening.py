"""Phase 2.7: Release Hardening Regression Suite.

Verifies:
1. HUD overview tenant scoping and unauthenticated blocking (Task 1).
2. Cross-user isolation on all memory tools including delete_memory (Task 2 & 4).
3. Server-owned user identity enforcement and spoofing prevention (Task 2 & 4).
4. Real route and session revocation behavior (Task 4).
5. Database immutability verification (Task 5).

Strictly operates on an isolated disposable SQLite database cloned from the backup.
Never writes to friday_memory.db or friday_memory_backup_1792094112.db.
"""
import os
import shutil
import hashlib
import asyncio
from pathlib import Path
from unittest.mock import patch
import pytest
from starlette.testclient import TestClient

from backend.raw_server import app, session_mgr, auth_limiter, dispatch_tool_via_agent_cluster
from backend.memory_service import SQLiteMemoryService
import backend.tools as tools
import backend.raw_server as raw_server_mod

PROJECT_ROOT = Path(__file__).resolve().parent
BACKUP_DB = PROJECT_ROOT / "friday_memory_backup_1792094112.db"
DISPOSABLE_DB = PROJECT_ROOT / "friday_memory_disposable_phase2_7.db"
LIVE_DB = PROJECT_ROOT / "friday_memory.db"

BASELINE_LIVE_HASH = "CAFA7CB1988379BFF427BBBF85007352BA1B8112B5988D893008724035A8E415"
BASELINE_BACKUP_HASH = "8B5D29A40586715E01C33F56976A7206F4B57B5AA2AA78B6FC37E3D81DA2FAB8"


@pytest.fixture(scope="module")
def disposable_hardening_db():
    """Create an isolated, disposable SQLite database cloned from backup."""
    if not BACKUP_DB.exists():
        pytest.fail(f"Backup file {BACKUP_DB} does not exist!")
    if DISPOSABLE_DB.exists():
        try:
            os.remove(DISPOSABLE_DB)
        except Exception:
            pass
    shutil.copy2(BACKUP_DB, DISPOSABLE_DB)

    from backend.memory_migrations import run_migrations
    run_migrations(DISPOSABLE_DB)

    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    svc.create_user("alice", "alice", "Alice User")
    svc.create_user("bob", "bob", "Bob User")

    old_mem_tools = getattr(tools, "memory", None)
    old_mem_raw = getattr(raw_server_mod, "memory", None)
    tools.memory = svc
    raw_server_mod.memory = svc

    yield svc

    tools.memory = old_mem_tools
    raw_server_mod.memory = old_mem_raw
    if DISPOSABLE_DB.exists():
        try:
            os.remove(DISPOSABLE_DB)
        except Exception:
            pass


@pytest.fixture
def client(disposable_hardening_db):
    """Starlette TestClient with clean rate limiter."""
    auth_limiter._lockouts.clear()
    auth_limiter._failures.clear()
    with TestClient(app) as test_client:
        yield test_client


def test_hud_overview_unauthenticated_blocked(client):
    """Task 1 & 2: Unauthenticated calls to /api/hud/overview must be rejected with 401."""
    res = client.get("/api/hud/overview")
    assert res.status_code == 401
    assert res.json().get("error") == "AUTH_REQUIRED"


def test_hud_overview_alice_bob_tenant_isolation(client, disposable_hardening_db):
    """Task 1: HUD overview must scope learned facts and preferences strictly to the authenticated user."""
    svc = disposable_hardening_db

    # Store Alice's private preference and learned fact
    svc.set_preference("favorite_ide", "Neovim", source="passive_learned", user_id="alice")
    svc.set_preference("coffee", "Espresso", source="explicit", user_id="alice")

    # Store Bob's private preference and learned fact
    svc.set_preference("favorite_ide", "VSCode", source="passive_learned", user_id="bob")
    svc.set_preference("coffee", "Latte", source="explicit", user_id="bob")

    # Create sessions for Alice and Bob
    alice_token = session_mgr.create_session(ttl_seconds=3600, user_id="alice")
    bob_token = session_mgr.create_session(ttl_seconds=3600, user_id="bob")

    # Alice accesses HUD
    client.cookies.set("spidy_session", alice_token)
    res_alice = client.get("/api/hud/overview")
    assert res_alice.status_code == 200
    data_alice = res_alice.json()
    assert data_alice["success"] is True
    assert data_alice["user_id"] == "alice"
    alice_facts = [f["value"] for f in data_alice["learned_facts"]]
    assert "Neovim" in alice_facts
    assert "VSCode" not in alice_facts
    assert data_alice["preferences"].get("coffee") == "Espresso"

    # Bob accesses HUD
    client.cookies.set("spidy_session", bob_token)
    res_bob = client.get("/api/hud/overview")
    assert res_bob.status_code == 200
    data_bob = res_bob.json()
    assert data_bob["success"] is True
    assert data_bob["user_id"] == "bob"
    bob_facts = [f["value"] for f in data_bob["learned_facts"]]
    assert "VSCode" in bob_facts
    assert "Neovim" not in bob_facts
    assert data_bob["preferences"].get("coffee") == "Latte"

    # Bob attempts to spoof Alice's data via query param ?user_id=alice
    res_spoof = client.get("/api/hud/overview?user_id=alice")
    assert res_spoof.status_code == 200
    data_spoof = res_spoof.json()
    assert data_spoof["user_id"] == "bob"  # Server-verified session user takes absolute precedence
    assert "Neovim" not in [f["value"] for f in data_spoof["learned_facts"]]


def test_tool_dispatch_delete_memory_ownership_enforcement(disposable_hardening_db):
    """Task 2 & 4: delete_memory must enforce ownership; Bob cannot delete Alice's memory."""
    svc = disposable_hardening_db

    # Alice creates a memory
    m = svc.create_memory(
        user_id="alice",
        category="security",
        key="master_vault_key",
        value="super_secret_token"
    )
    mem_id = m["memory_id"]

    # Bob attempts to delete Alice's memory via dispatch
    with patch("urllib.request.urlopen", side_effect=Exception("Test mock IPC offline")):
        cmd, res_bob = asyncio.run(dispatch_tool_via_agent_cluster("delete_memory", {"memory_id": mem_id}, user_id="bob"))
    assert res_bob.get("result") == "error" or res_bob.get("deleted") is False

    # Alice's memory must remain undeleted and active
    alice_check = svc.get_memory(mem_id, user_id="alice")
    assert alice_check is not None
    assert alice_check["is_deleted"] == 0
    assert alice_check["is_active"] == 1

    # Alice deletes her own memory
    with patch("urllib.request.urlopen", side_effect=Exception("Test mock IPC offline")):
        cmd, res_alice = asyncio.run(dispatch_tool_via_agent_cluster("delete_memory", {"memory_id": mem_id}, user_id="alice"))
    assert res_alice.get("result") == "ok"
    assert res_alice.get("deleted") is True

    # Memory is now soft-deleted
    alice_post = svc.get_memory(mem_id, user_id="alice")
    assert alice_post["is_deleted"] == 1
    assert alice_post["is_active"] == 0


def test_full_synthetic_alice_bob_lifecycle_end_to_end(disposable_hardening_db):
    """Task 4: Comprehensive end-to-end multi-tenant lifecycle testing across all user-scoped tools."""
    svc = disposable_hardening_db

    with patch("urllib.request.urlopen", side_effect=Exception("Test mock IPC offline")):
        # 1. Create Memory: Alice
        _, res_c = asyncio.run(dispatch_tool_via_agent_cluster(
            "create_memory",
            {"key": "cloud_provider", "value": "AWS", "category": "infra"},
            user_id="alice"
        ))
        alice_mem_id = res_c["memory"]["memory_id"]
        assert res_c["memory"]["user_id"] == "alice"

        # 2. Search Memory: Bob cannot find Alice's memory
        _, res_s = asyncio.run(dispatch_tool_via_agent_cluster("search_memories", {"query": "AWS"}, user_id="bob"))
        assert len(res_s["memories"]) == 0

        # 3. List Memories: Bob's list contains only Bob's memories, zero of Alice's
        _, res_l = asyncio.run(dispatch_tool_via_agent_cluster("list_memories", {}, user_id="bob"))
        assert all(m["user_id"] == "bob" for m in res_l["memories"])
        assert not any(m["key"] == "cloud_provider" for m in res_l["memories"])

        # 4. Update Memory: Bob cannot update Alice's memory
        _, res_u = asyncio.run(dispatch_tool_via_agent_cluster(
            "update_memory",
            {"memory_id": alice_mem_id, "value": "GCP"},
            user_id="bob"
        ))
        # Target memory remains unchanged
        assert svc.get_memory(alice_mem_id, user_id="alice")["value"] == "AWS"

        # 5. Mark Outdated: Bob cannot mark Alice's memory outdated
        _, res_o = asyncio.run(dispatch_tool_via_agent_cluster(
            "mark_memory_outdated",
            {"memory_id": alice_mem_id},
            user_id="bob"
        ))
        assert res_o.get("outdated") is False
        assert svc.get_memory(alice_mem_id, user_id="alice")["is_active"] == 1

        # 6. Projects: Bob cannot create project owned by Alice
        _, res_p = asyncio.run(dispatch_tool_via_agent_cluster(
            "create_project",
            {"project_id": "proj_secret_harden", "owner_user_id": "alice", "name": "Secret Project"},
            user_id="bob"
        ))
        assert res_p["project"]["owner_user_id"] == "bob"
        assert len(svc.get_projects("alice")) == 0
        assert len(svc.get_projects("bob")) == 1

        # 7. Remember and recall facts
        asyncio.run(dispatch_tool_via_agent_cluster("remember_user_fact", {"key": "fruit", "value": "apple"}, user_id="alice"))
        asyncio.run(dispatch_tool_via_agent_cluster("remember_user_fact", {"key": "fruit", "value": "banana"}, user_id="bob"))
        _, res_r_alice = asyncio.run(dispatch_tool_via_agent_cluster("recall_user_facts", {"key": "fruit"}, user_id="alice"))
        _, res_r_bob = asyncio.run(dispatch_tool_via_agent_cluster("recall_user_facts", {"key": "fruit"}, user_id="bob"))
        assert res_r_alice["facts"] == "apple"
        assert res_r_bob["facts"] == "banana"


def test_logout_and_session_revocation_real_behavior(client):
    """Task 4: Calling logout revokes session and blocks subsequent requests."""
    token = session_mgr.create_session(ttl_seconds=3600, user_id="alice")
    client.cookies.set("spidy_session", token)

    # First request succeeds
    r1 = client.get("/api/auth/verify")
    assert r1.status_code == 200
    assert r1.json().get("authenticated") is True

    # Logout
    r_logout = client.post("/api/auth/logout")
    assert r_logout.status_code == 200
    assert r_logout.json().get("success") is True

    # Subsequent request fails
    assert session_mgr.validate_session(token) is False
    r2 = client.get("/api/hud/overview")
    assert r2.status_code == 401


def test_database_immutability_baseline_check():
    """Task 5: Pre- and post-test database immutability verification."""
    baseline_hashes = {
        LIVE_DB: BASELINE_LIVE_HASH,
        BACKUP_DB: BASELINE_BACKUP_HASH
    }
    for path, expected in baseline_hashes.items():
        assert path.exists(), f"{path} is missing!"
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        actual = h.hexdigest().upper()
        assert actual == expected, f"{path} SHA-256 hash modified! Expected {expected}, got {actual}"
