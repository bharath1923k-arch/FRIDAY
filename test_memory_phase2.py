"""Phase 2 Persistent Memory Test Suite.

Verifies:
1. Migration execution and integrity checks on disposable database copy.
2. 100% preservation of all 2,839 historical turns with NULL user_id / project_id (no guessed attribution).
3. Migration idempotency (no duplicate rows on re-execution).
4. Strict cross-user isolation (User B cannot read, search, update, or delete User A's memories).
5. Project scoping and cross-tenant project validation.
6. Confidence label hierarchy (CONFIRMED > REPORTED > INFERRED) and OUTDATED exclusion from active context.
7. Sensitive credential detection and storage rejection (JWT, API keys, PINs, passwords).
8. 100% backward compatibility for all existing methods and callers.
"""
import pytest
import sqlite3
import shutil
from pathlib import Path
from backend.memory_migrations import run_migrations, get_schema_version
from backend.memory_service import SQLiteMemoryService, is_sensitive_credential

DISPOSABLE_DB = Path(__file__).resolve().parent / "friday_memory_disposable_test.db"
BACKUP_DB = Path(__file__).resolve().parent / "friday_memory_backup_1792094112.db"


@pytest.fixture(scope="session", autouse=True)
def setup_disposable_db():
    """Ensure disposable DB is freshly copied from backup before running test suite."""
    if not BACKUP_DB.exists():
        pytest.fail(f"Backup DB {BACKUP_DB} does not exist!")
    shutil.copy2(BACKUP_DB, DISPOSABLE_DB)
    yield
    # Cleanup disposable DB after tests
    # Keeping the file for inspection if needed or can be removed


def test_01_disposable_migration_and_integrity():
    """Verify migration applies cleanly, sets version 1, and passes SQLite integrity checks."""
    assert DISPOSABLE_DB.exists()

    # Apply migration
    results = run_migrations(DISPOSABLE_DB)
    assert len(results) >= 1
    assert results[0]["version"] == 1
    assert results[0]["status"] in ("applied", "already_applied")

    # Verify SQLite Pragmas
    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check")
        assert cursor.fetchall() == [("ok",)]

        cursor.execute("PRAGMA foreign_key_check")
        assert cursor.fetchall() == []

        assert get_schema_version(conn) == 1

        cursor.execute("SELECT count(*) FROM schema_migrations WHERE version = 1")
        assert cursor.fetchone()[0] == 1


def test_02_historical_data_preservation_and_null_ownership():
    """Verify all 2,839 historical conversation turns remain intact with user_id IS NULL."""
    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cursor = conn.cursor()
        # 1. Total turns exactly 2,839
        cursor.execute("SELECT count(*) FROM conversation_history")
        hist_count = cursor.fetchone()[0]
        assert hist_count == 2839, f"Expected 2839 turns, got {hist_count}"

        # 2. All historical turns have user_id IS NULL and project_id IS NULL
        cursor.execute("SELECT count(*) FROM conversation_history WHERE user_id IS NULL AND project_id IS NULL")
        null_count = cursor.fetchone()[0]
        assert null_count == 2839, f"Expected 2839 turns with NULL user/project, got {null_count}"

        # 3. FTS index matches conversation_history
        cursor.execute("SELECT count(*) FROM conversation_history_fts")
        fts_count = cursor.fetchone()[0]
        assert fts_count == 2839, f"Expected 2839 FTS turns, got {fts_count}"

        # 4. User preferences preserved
        cursor.execute("SELECT count(*) FROM user_preferences")
        pref_count = cursor.fetchone()[0]
        assert pref_count == 9, f"Expected 9 legacy preferences, got {pref_count}"

        # 5. Normalized memories seeded for usr_master from user_preferences
        cursor.execute("SELECT count(*) FROM memories WHERE user_id = 'usr_master' AND category = 'preference'")
        mem_count = cursor.fetchone()[0]
        assert mem_count >= 9, f"Expected at least 9 mirrored memories for usr_master, got {mem_count}"


def test_03_migration_idempotency():
    """Re-running migration on the migrated database must be a no-op with zero duplicates."""
    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM memories")
        mems_before = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM conversation_history")
        hist_before = cur.fetchone()[0]

    results = run_migrations(DISPOSABLE_DB)
    assert len(results) >= 1
    assert results[0]["status"] == "already_applied"

    with sqlite3.connect(DISPOSABLE_DB) as conn:
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM memories")
        assert cur.fetchone()[0] == mems_before
        cur.execute("SELECT count(*) FROM conversation_history")
        assert cur.fetchone()[0] == hist_before


def test_04_cross_user_isolation():
    """Verify strict isolation between users: read, update, delete, search."""
    service = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)

    # 1. Create two separate users
    service.create_user("usr_sec_alice", "alice", "Alice Security")
    service.create_user("usr_sec_bob", "bob", "Bob Auditor")

    # 2. Alice creates confidential memory
    alice_mem = service.create_memory(
        user_id="usr_sec_alice",
        category="security_note",
        key="target_ip",
        value="10.200.0.45",
        confidence_label="CONFIRMED",
        source_type="explicit"
    )
    alice_mem_id = alice_mem["memory_id"]

    # 3. Bob attempts direct get -> returns None
    assert service.get_memory(alice_mem_id, user_id="usr_sec_bob") is None

    # 4. Bob attempts search -> returns empty list
    bob_search = service.search_memories("10.200.0.45", user_id="usr_sec_bob")
    assert len(bob_search) == 0

    # 5. Alice search -> returns the memory
    alice_search = service.search_memories("10.200.0.45", user_id="usr_sec_alice")
    assert len(alice_search) == 1
    assert alice_search[0]["memory_id"] == alice_mem_id

    # 6. Bob attempts update -> raises ValueError
    with pytest.raises(ValueError, match="not found"):
        service.update_memory(alice_mem_id, user_id="usr_sec_bob", value="hacked")

    # 7. Bob attempts mark outdated -> returns False
    assert service.mark_memory_outdated(alice_mem_id, user_id="usr_sec_bob") is False

    # 8. Bob attempts delete -> returns False
    assert service.delete_memory(alice_mem_id, user_id="usr_sec_bob", soft=True) is False

    # 9. Verify Alice's memory remains unchanged
    verified = service.get_memory(alice_mem_id, user_id="usr_sec_alice")
    assert verified["value"] == "10.200.0.45"
    assert verified["is_active"] == 1
    assert verified["is_deleted"] == 0


def test_05_project_scoping_and_cross_tenant_validation():
    """Verify memories can be scoped to specific projects and cross-tenant project assignment is blocked."""
    service = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)

    # Create users & projects
    service.create_user("usr_proj_tester", "proj_user", "Project User")
    service.create_user("usr_proj_other", "other_user", "Other User")

    proj1 = service.create_project("proj_cyber_lab", "usr_proj_tester", "Cyber Lab", "HTB testing")
    proj2 = service.create_project("proj_web_sec", "usr_proj_tester", "Web Security", "PortSwigger testing")
    other_proj = service.create_project("proj_foreign", "usr_proj_other", "Foreign Project", "Belongs to other")

    # Test cross-tenant project assignment rejected
    with pytest.raises(ValueError, match="does not belong to user"):
        service.create_memory(
            user_id="usr_proj_tester",
            category="config",
            key="scope",
            value="invalid",
            project_id="proj_foreign"
        )

    # Scoped memories
    service.create_memory(
        user_id="usr_proj_tester",
        category="config",
        key="primary_tool",
        value="nmap",
        project_id="proj_cyber_lab"
    )
    service.create_memory(
        user_id="usr_proj_tester",
        category="config",
        key="primary_tool",
        value="Burp Suite",
        project_id="proj_web_sec"
    )

    # Query key with project scoping
    res1 = service.get_memory_by_key("usr_proj_tester", "primary_tool", project_id="proj_cyber_lab")
    assert res1 is not None
    assert res1["value"] == "nmap"

    res2 = service.get_memory_by_key("usr_proj_tester", "primary_tool", project_id="proj_web_sec")
    assert res2 is not None
    assert res2["value"] == "Burp Suite"


def test_06_confidence_hierarchy_and_outdated_exclusion():
    """Verify CONFIRMED, REPORTED, INFERRED labels, and exclusion of OUTDATED from active context."""
    service = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    user_id = "usr_conf_tester"
    service.create_user(user_id, "conf_user", "Confidence Tester")

    # 1. Create memories with different confidence levels
    m_conf = service.create_memory(user_id, "skill", "linux_os", "Arch Linux", confidence_label="CONFIRMED")
    m_rep = service.create_memory(user_id, "skill", "network_scan", "Masscan", confidence_label="REPORTED")
    m_inf = service.create_memory(user_id, "interest", "cloud_provider", "GCP", confidence_label="INFERRED")
    m_temp = service.create_memory(user_id, "tool", "old_editor", "Nano", confidence_label="CONFIRMED")

    # 2. Context summary includes CONFIRMED, REPORTED, INFERRED
    summary = service.get_context_summary(user_id=user_id)
    assert "[CONFIRMED] linux_os: Arch Linux" in summary
    assert "[REPORTED] network_scan: Masscan" in summary
    assert "[INFERRED] cloud_provider: GCP" in summary
    assert "[CONFIRMED] old_editor: Nano" in summary

    # 3. Mark old_editor as OUTDATED
    service.mark_memory_outdated(m_temp["memory_id"], user_id=user_id)

    # 4. Outdated memory is strictly excluded from active context summary
    updated_summary = service.get_context_summary(user_id=user_id)
    assert "old_editor" not in updated_summary
    assert "[CONFIRMED] linux_os: Arch Linux" in updated_summary

    # 5. List memories respects include_outdated flag
    active_only = service.list_memories(user_id=user_id, include_outdated=False)
    assert not any(m["key"] == "old_editor" for m in active_only)

    all_mems = service.list_memories(user_id=user_id, include_outdated=True)
    assert any(m["key"] == "old_editor" and m["confidence_label"] == "OUTDATED" for m in all_mems)


def test_07_sensitive_credential_rejection():
    """Verify secrets and authentication material are rejected before persistence."""
    service = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)
    user_id = "usr_master"

    # 1. JWT token placeholder="test_mock_token"
    jwt = "eyJ" + "hbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    with pytest.raises(ValueError, match="Sensitive credential"):
        service.create_memory(user_id, "credential", "auth_jwt", jwt)

    # 2. Google API key
    with pytest.raises(ValueError, match="Sensitive credential"):
        service.create_memory(user_id, "keys", "gemini_key", "AIzaSyD-1234567890abcdefghijklmnopqrstuv")

    # 3. Explicit PIN key
    with pytest.raises(ValueError, match="Sensitive credential"):
        service.create_memory(user_id, "security", "pin", "4321")

    # 4. Explicit password key
    with pytest.raises(ValueError, match="Sensitive credential"):
        service.create_memory(user_id, "security", "user_password", "SuperSecretPass123!")

    # 5. Backward-compatible set_preference also rejects credentials
    with pytest.raises(ValueError, match="Sensitive credential"):
        service.set_preference("pin", "9876")

    # 6. Valid non-credential keys are accepted
    safe_mem = service.create_memory(user_id, "profile", "primary_handle", "bharath1923k")
    assert safe_mem["key"] == "primary_handle"


def test_08_backward_compatibility():
    """Verify all legacy caller methods work seamlessly without regressions."""
    service = SQLiteMemoryService(db_path=DISPOSABLE_DB, auto_migrate=False)

    # 1. set_preference & get_preference
    service.set_preference("favorite_ide", "Neovim")
    assert service.get_preference("favorite_ide") == "Neovim"

    # 2. get_all_preferences
    all_prefs = service.get_all_preferences()
    assert isinstance(all_prefs, dict)
    assert all_prefs.get("favorite_ide") == "Neovim"

    # 3. search_conversation_deep
    deep = service.search_conversation_deep("Friday", limit=3)
    assert isinstance(deep, list)

    # 4. search_memory
    unified = service.search_memory("Neovim")
    assert any("Neovim" in str(u) for u in unified)

    # 5. add_turn & get_recent_turns
    service.add_turn("user", "Testing phase 2 backward compatibility.")
    service.add_turn("friday", "Compatibility verified, sir.")
    recent = service.get_recent_turns(limit=2)
    assert len(recent) == 2
    assert recent[-1]["text"] == "Compatibility verified, sir."

    # 6. Working memory scratchpad
    push_res = service.push_active_task("Audit phase 2 schema", "Verify foreign keys and triggers")
    assert push_res["success"] is True
    tasks = service.get_active_tasks()
    assert any("Audit phase 2 schema" in t["task"] for t in tasks)
    service.pop_or_complete_task(task_name="Audit phase 2 schema")

    # 7. Mood state
    mood_res = service.set_mood_state("tactical_copilot", "high", "concise")
    assert mood_res["success"] is True
    mood = service.get_mood_state()
    assert mood["mode"] == "tactical_copilot"

    # 8. forget_preference
    forgotten = service.forget_preference("favorite_ide")
    assert forgotten is True
    assert service.get_preference("favorite_ide") is None
