"""Phase 2.5 Multi-Tenant Isolation Remediation Test Suite.

Verifies the remediation of:
- RES-01: Background fact extraction tenant isolation (FridayFactExtractor).
          Non-master tenant facts are stored in `memories` table under tenant user_id,
          never polluting the unpartitioned `user_preferences` table.
          Cross-tenant isolation in get_learned_facts, get_all_preferences, get_preference,
          search_memories, and get_context_summary.
- RES-02: Server-owned tool identity enforcement (raw_server.py and memory_agent.py).
          Unconditional override of caller-supplied or hallucinated user_id / owner_user_id.
          Rejection of unauthenticated tool calls to user-scoped tools.
- RES-03: Android WebView navigation restriction (MainActivity.kt).
          In-app navigation strictly limited to configuredHost and loopback.
          External links dispatched to system browser via Intent.ACTION_VIEW + CATEGORY_BROWSABLE.
          Unsupported custom schemes blocked.

Mandatory Safeguards:
- Uses disposable database cloned from backup.
- Never writes to friday_memory.db or friday_memory_backup_1792094112.db.
- Verifies SHA-256 baseline hashes remain intact.
"""
import pytest
import sqlite3
import shutil
import os
import re
import time
import hashlib
import asyncio
from pathlib import Path
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

from backend.memory_service import SQLiteMemoryService

PROJECT_ROOT = Path(__file__).resolve().parent
DISPOSABLE_DB = PROJECT_ROOT / "friday_memory_disposable_phase2_5.db"
BACKUP_DB = PROJECT_ROOT / "friday_memory_backup_1792094112.db"
LIVE_DB = PROJECT_ROOT / "friday_memory.db"

BASELINE_LIVE_HASH = "CAFA7CB1988379BFF427BBBF85007352BA1B8112B5988D893008724035A8E415"
BASELINE_BACKUP_HASH = "8B5D29A40586715E01C33F56976A7206F4B57B5AA2AA78B6FC37E3D81DA2FAB8"


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().upper()


@pytest.fixture(scope="session", autouse=True)
def setup_phase2_5_environment():
    """Create disposable database cloned from backup and clean up afterwards."""
    if not BACKUP_DB.exists():
        pytest.fail(f"Backup file {BACKUP_DB} does not exist!")
    if DISPOSABLE_DB.exists():
        os.remove(DISPOSABLE_DB)
    shutil.copy2(BACKUP_DB, DISPOSABLE_DB)

    from backend.memory_migrations import run_migrations
    run_migrations(DISPOSABLE_DB)

    yield

    if DISPOSABLE_DB.exists():
        try:
            os.remove(DISPOSABLE_DB)
        except Exception:
            pass


@pytest.fixture
def memory_svc():
    """Provide an isolated SQLiteMemoryService pointing to the disposable database."""
    from backend.memory_service import SQLiteMemoryService
    svc = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    # Seed synthetic test users
    svc.create_user("test_user_alice", "alice", "Alice Wonder")
    svc.create_user("test_user_bob", "bob", "Bob Builder")
    return svc


# =========================================================================
# RES-01: Background Passive Fact Extraction & Preference Isolation
# =========================================================================

def test_res01_background_passive_facts_non_master_isolated(memory_svc):
    """RES-01: Passive facts extracted from turns are scoped to the turn's user_id and do not leak to other users or user_preferences."""
    # Alice states a preference passively
    memory_svc.add_turn("user", "my favorite language is Rust", user_id="test_user_alice")

    # Wait for extractor queue to drain and worker to finish
    memory_svc._extract_queue.join()
    time.sleep(0.4)

    # 1. Alice should have learned facts
    alice_facts = memory_svc.get_learned_facts(user_id="test_user_alice")
    assert len(alice_facts) > 0, "Alice should have at least one learned fact"
    assert any("favorite_language" in f["key"] and f["value"] == "rust" for f in alice_facts)

    # 2. Bob should NOT have Alice's learned facts
    bob_facts = memory_svc.get_learned_facts(user_id="test_user_bob")
    assert not any("favorite_language" in f["key"] for f in bob_facts), "Bob must NOT see Alice's learned facts"

    # 3. Alice can retrieve preference, Bob cannot
    assert memory_svc.get_preference("favorite_language", user_id="test_user_alice") == "rust"
    assert memory_svc.get_preference("favorite_language", user_id="test_user_bob") is None

    # 4. Global unpartitioned user_preferences table MUST NOT contain Alice's fact
    with sqlite3.connect(str(DISPOSABLE_DB)) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT count(*) FROM user_preferences WHERE pref_key LIKE '%favorite_language%'")
        assert cursor.fetchone()[0] == 0, "Non-master tenant fact must NEVER be written to user_preferences table!"


def test_res01_direct_set_preference_tenant_isolation(memory_svc):
    """RES-01: set_preference isolates non-master preferences in memories table without touching user_preferences."""
    # Alice sets an explicit preference
    memory_svc.set_preference("editor", "neovim", source="explicit", confidence=1.0, user_id="test_user_alice")

    # Verify Alice has it
    assert memory_svc.get_preference("editor", user_id="test_user_alice") == "neovim"

    # Verify Bob does NOT have it
    assert memory_svc.get_preference("editor", user_id="test_user_bob") is None

    # Verify user_preferences does NOT contain Alice's preference
    with sqlite3.connect(str(DISPOSABLE_DB)) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT count(*) FROM user_preferences WHERE pref_key = 'editor'")
        assert cursor.fetchone()[0] == 0, "Alice's preference must not exist in user_preferences table"

    # Master user sets preference -> updates user_preferences AND mirrors to memories
    memory_svc.set_preference("theme", "dracula", source="explicit", confidence=1.0, user_id="usr_master")
    assert memory_svc.get_preference("theme", user_id="usr_master") == "dracula"
    # Alice cannot see master's preference
    assert memory_svc.get_preference("theme", user_id="test_user_alice") is None

    with sqlite3.connect(str(DISPOSABLE_DB)) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT pref_value FROM user_preferences WHERE pref_key = 'theme'")
        row = cursor.fetchone()
        assert row is not None and row[0] == "dracula", "usr_master preference must be maintained in user_preferences for backward compatibility"


def test_res01_all_preferences_and_forget_isolation(memory_svc):
    """RES-01: get_all_preferences and forget_preference strictly respect tenant boundaries."""
    memory_svc.set_preference("timezone", "UTC+5:30", user_id="test_user_alice")
    memory_svc.set_preference("timezone", "UTC-4", user_id="test_user_bob")

    # get_all_preferences
    alice_prefs = memory_svc.get_all_preferences(user_id="test_user_alice")
    bob_prefs = memory_svc.get_all_preferences(user_id="test_user_bob")

    assert alice_prefs.get("timezone") == "UTC+5:30"
    assert bob_prefs.get("timezone") == "UTC-4"

    # Bob attempts to forget Alice's preference
    res = memory_svc.forget_preference("editor", user_id="test_user_bob")
    assert res is False, "Bob cannot forget a preference that belongs to Alice"

    # Alice still has editor
    assert memory_svc.get_preference("editor", user_id="test_user_alice") == "neovim"

    # Alice forgets her own preference
    res = memory_svc.forget_preference("editor", user_id="test_user_alice")
    assert res is True
    assert memory_svc.get_preference("editor", user_id="test_user_alice") is None


def test_res01_search_and_context_summary_isolation(memory_svc):
    """RES-01: search_memories and get_context_summary never leak data across tenants."""
    memory_svc.create_memory(
        user_id="test_user_alice",
        category="work",
        key="project_codename",
        value="Project Valkyrie Secret Alpha"
    )

    # Bob searches
    bob_search = memory_svc.search_memories("Valkyrie", user_id="test_user_bob")
    assert len(bob_search) == 0, "Bob must not find Alice's memories via search"

    # Alice searches
    alice_search = memory_svc.search_memories("Valkyrie", user_id="test_user_alice")
    assert len(alice_search) == 1
    assert alice_search[0]["value"] == "Project Valkyrie Secret Alpha"

    # Context summary
    bob_summary = memory_svc.get_context_summary(user_id="test_user_bob")
    assert "Valkyrie" not in bob_summary, "Bob's context summary must not leak Alice's memory"

    alice_summary = memory_svc.get_context_summary(user_id="test_user_alice")
    assert "Project Valkyrie Secret Alpha" in alice_summary, "Alice's context summary must include her memory"


# =========================================================================
# RES-02: Server-Owned Tool Identity Enforcement Tests
# =========================================================================

def test_res02_unauthenticated_user_scoped_tool_rejected():
    """RES-02: User-scoped tools called without authentication are rejected with UNAUTHENTICATED error."""
    from backend.raw_server import dispatch_tool_via_agent_cluster

    # Call user-scoped tools without user_id
    tools_to_test = ["create_memory", "search_memories", "list_memories", "create_project", "get_projects", "remember_user_fact", "recall_user_facts"]
    for t_name in tools_to_test:
        cmd, result = asyncio.run(dispatch_tool_via_agent_cluster(t_name, {"key": "k", "value": "v"}, user_id=None))
        assert cmd is None
        assert isinstance(result, dict)
        assert result.get("error") == "UNAUTHENTICATED", f"Tool {t_name} must reject unauthenticated call"


def test_res02_server_owned_tool_identity_override():
    """RES-02: User-scoped tools unconditionally override caller-supplied user_id with server authenticated identity."""
    from backend.raw_server import dispatch_tool_via_agent_cluster

    # Patch global memory service to use disposable DB for this test
    disposable_mem = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    with patch("backend.raw_server.memory", disposable_mem), \
         patch("backend.tools.memory", disposable_mem), \
         patch("urllib.request.urlopen", side_effect=Exception("Test mock IPC offline")):
        disposable_mem.create_user("test_user_alice", "alice", "Alice")
        disposable_mem.create_user("test_user_bob", "bob", "Bob")

        # Caller attempts to create memory for Bob while authenticated as Alice
        spoofed_args = {
            "user_id": "test_user_bob",
            "category": "note",
            "key": "alice_confidential",
            "value": "top_secret_plan"
        }
        cmd, res = asyncio.run(dispatch_tool_via_agent_cluster("create_memory", spoofed_args, user_id="test_user_alice"))

        # Verify that spoofed_args["user_id"] was overridden to test_user_alice
        assert spoofed_args["user_id"] == "test_user_alice"

        # Verify memory in DB belongs to Alice, not Bob
        with sqlite3.connect(str(DISPOSABLE_DB)) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, value FROM memories WHERE key = 'alice_confidential'")
            row = cursor.fetchone()
            assert row is not None
            assert row[0] == "test_user_alice", f"Memory must belong to authenticated user Alice, got {row[0]}"
            assert row[1] == "top_secret_plan"

        # Caller attempts to create project for Bob while authenticated as Alice
        spoofed_project_args = {
            "project_id": "proj_alice_test_01",
            "owner_user_id": "test_user_bob",
            "name": "Alice App",
            "description": "Created by Alice"
        }
        cmd, res = asyncio.run(dispatch_tool_via_agent_cluster("create_project", spoofed_project_args, user_id="test_user_alice"))

        # Verify project in DB is owned by Alice
        with sqlite3.connect(str(DISPOSABLE_DB)) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT owner_user_id FROM projects WHERE project_id = 'proj_alice_test_01'")
            row = cursor.fetchone()
            assert row is not None
            assert row[0] == "test_user_alice", f"Project owner must be Alice, got {row[0]}"


def test_res02_memory_agent_tool_execution_isolation():
    """RES-02: memory_agent endpoints forward and respect user_id for remember_user_fact and recall_user_facts."""
    from backend.memory_agent import app as agent_app

    # Patch memory_agent's memory instance to point to disposable DB
    with patch("backend.memory_agent.memory", SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)):
        client = TestClient(agent_app)

        # Alice remembers fact via memory agent
        resp = client.post("/api/memory/execute", json={
            "name": "remember_user_fact",
            "args": {"key": "shell", "value": "zsh", "user_id": "test_user_alice"}
        })
        assert resp.status_code == 200
        assert resp.json().get("success") is True

        # Alice recalls fact
        resp_alice = client.post("/api/memory/execute", json={
            "name": "recall_user_facts",
            "args": {"key": "shell", "user_id": "test_user_alice"}
        })
        assert resp_alice.status_code == 200
        assert resp_alice.json().get("execution_result") == "zsh"

        # Bob recalls same key -> must be None
        resp_bob = client.post("/api/memory/execute", json={
            "name": "recall_user_facts",
            "args": {"key": "shell", "user_id": "test_user_bob"}
        })
        assert resp_bob.status_code == 200
        assert resp_bob.json().get("execution_result") is None


# =========================================================================
# RES-03: Android WebView Navigation Restrictions Tests
# =========================================================================

def test_res03_android_navigation_static_verification():
    """RES-03: Android MainActivity.kt restricts shouldOverrideUrlLoading to trusted origins and browsable intent."""
    main_activity_path = PROJECT_ROOT / "android_app" / "app" / "src" / "main" / "java" / "com" / "example" / "friday" / "MainActivity.kt"
    assert main_activity_path.exists(), "MainActivity.kt must exist"

    content = main_activity_path.read_text(encoding="utf-8")

    # 1. Verification of shouldOverrideUrlLoading implementation
    assert "shouldOverrideUrlLoading" in content, "MainActivity must implement shouldOverrideUrlLoading"
    assert "isTrustedOrigin" in content, "MainActivity must verify origin against isTrustedOrigin"

    # 2. Verification of external browser intent dispatch
    assert "CATEGORY_BROWSABLE" in content, "External browser intent MUST include Intent.CATEGORY_BROWSABLE"
    assert "Intent.ACTION_VIEW" in content, "External browser intent MUST use Intent.ACTION_VIEW"

    # 3. Verification of file access disabled (SEC-05 regression safeguard)
    assert "allowFileAccess = false" in content, "allowFileAccess MUST remain disabled"

    # 4. Verification that non-http/https schemes are blocked
    override_pattern = re.search(r"fun shouldOverride\(uri: Uri\): Boolean \{(.*?)\n            \}", content, re.DOTALL)
    assert override_pattern is not None, "shouldOverride helper must be present in WebViewClient"
    override_body = override_pattern.group(1)
    assert 'scheme == "http" || scheme == "https"' in override_body, "Navigation logic must explicitly check http/https schemes"


# =========================================================================
# Baseline Database Immutability Check
# =========================================================================

def test_baseline_database_immutability():
    """Verify that live database and backup database remain completely untouched and identical to baselines."""
    live_hash = compute_file_sha256(LIVE_DB)
    backup_hash = compute_file_sha256(BACKUP_DB)

    assert live_hash == BASELINE_LIVE_HASH, f"LIVE DB HASH CHANGED! Expected {BASELINE_LIVE_HASH}, got {live_hash}"
    assert backup_hash == BASELINE_BACKUP_HASH, f"BACKUP DB HASH CHANGED! Expected {BASELINE_BACKUP_HASH}, got {backup_hash}"
