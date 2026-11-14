"""Database migration engine for Friday/Spidy SQLite Memory System.

Provides versioned, idempotent, and non-destructive schema migrations.
"""
import sqlite3
import logging
import uuid
from pathlib import Path
from typing import Optional, Union, Dict, Any, List
from datetime import datetime, timezone

log = logging.getLogger("memory-migrations")

CURRENT_SCHEMA_VERSION = 1


def get_schema_version(conn: sqlite3.Connection) -> int:
    """Return the current user_version pragma value."""
    cursor = conn.cursor()
    cursor.execute("PRAGMA user_version")
    row = cursor.fetchone()
    return row[0] if row else 0


def set_schema_version(conn: sqlite3.Connection, version: int):
    """Set user_version pragma."""
    conn.execute(f"PRAGMA user_version = {int(version)}")


def migration_001_initial_phase2_schema(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Phase 2 Migration: Normalized Users, Projects, Memories, and Scoping.
    
    Guarantees:
    - Creates schema_migrations tracking table
    - Creates users table and seeds usr_master
    - Creates projects table and seeds proj_friday_core
    - Creates memories table with foreign keys, checks, and indexes
    - Creates memories_fts FTS5 virtual table and synchronization triggers
    - Migrates active preferences from user_preferences into memories
    - Adds nullable user_id and project_id to conversation_history without altering existing data
    """
    cursor = conn.cursor()

    # 1. Tracking table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            migration_name TEXT NOT NULL,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Check if already applied
    cursor.execute("SELECT count(*) FROM schema_migrations WHERE version = 1")
    if cursor.fetchone()[0] > 0:
        return {"version": 1, "status": "already_applied", "name": "001_initial_phase2_schema"}

    log.info("Applying migration 001_initial_phase2_schema...")

    # 2. Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            display_name TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Seed master user if not exists
    cursor.execute("""
        INSERT OR IGNORE INTO users (user_id, username, display_name)
        VALUES ('usr_master', 'bharath', 'Bharath G.')
    """)

    # 3. Projects table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            project_id TEXT PRIMARY KEY,
            owner_user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(owner_user_id, name)
        )
    """)

    # Seed default project if not exists
    cursor.execute("""
        INSERT OR IGNORE INTO projects (project_id, owner_user_id, name, description)
        VALUES ('proj_friday_core', 'usr_master', 'Spidy Friday Voice Assistant', 'Core Spidy AI & Friday Voice Assistant System')
    """)

    # 4. Normalized Memories table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            memory_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            project_id TEXT REFERENCES projects(project_id) ON DELETE SET NULL,
            category TEXT NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            structured_data TEXT DEFAULT NULL,
            source_type TEXT NOT NULL DEFAULT 'explicit',
            source_ref TEXT DEFAULT '',
            confidence_label TEXT NOT NULL DEFAULT 'CONFIRMED' CHECK (confidence_label IN ('CONFIRMED', 'REPORTED', 'INFERRED', 'OUTDATED')),
            confidence_score REAL DEFAULT 1.0 CHECK (confidence_score >= 0.0 AND confidence_score <= 1.0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_confirmed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP DEFAULT NULL,
            is_active INTEGER DEFAULT 1 CHECK (is_active IN (0, 1)),
            is_deleted INTEGER DEFAULT 0 CHECK (is_deleted IN (0, 1))
        )
    """)

    # Indexes on memories
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_user_active ON memories(user_id, is_active, is_deleted)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_user_project ON memories(user_id, project_id, is_active)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_user_key ON memories(user_id, key)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(user_id, category, confidence_label)")

    # 5. Full-Text Search FTS5 for memories
    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
            key,
            value,
            category,
            content='memories',
            content_rowid='rowid'
        )
    """)

    # Triggers for memories_fts
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_memories_ai AFTER INSERT ON memories BEGIN
            INSERT INTO memories_fts(rowid, key, value, category) VALUES (new.rowid, new.key, new.value, new.category);
        END;
    """)

    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_memories_ad AFTER DELETE ON memories BEGIN
            INSERT INTO memories_fts(memories_fts, rowid, key, value, category) VALUES('delete', old.rowid, old.key, old.value, old.category);
        END;
    """)

    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_memories_au AFTER UPDATE ON memories BEGIN
            INSERT INTO memories_fts(memories_fts, rowid, key, value, category) VALUES('delete', old.rowid, old.key, old.value, old.category);
            INSERT INTO memories_fts(rowid, key, value, category) VALUES (new.rowid, new.key, new.value, new.category);
        END;
    """)

    # 6. Evolve conversation_history: add nullable user_id and project_id columns
    cursor.execute("PRAGMA table_info(conversation_history)")
    cols = [col[1] for col in cursor.fetchall()]
    if "user_id" not in cols:
        cursor.execute("ALTER TABLE conversation_history ADD COLUMN user_id TEXT REFERENCES users(user_id) ON DELETE SET NULL")
    if "project_id" not in cols:
        cursor.execute("ALTER TABLE conversation_history ADD COLUMN project_id TEXT REFERENCES projects(project_id) ON DELETE SET NULL")

    # 7. Mirror active preferences from user_preferences into memories for usr_master
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user_preferences'")
    if cursor.fetchone():
        cursor.execute("SELECT pref_key, pref_value, source, confidence, updated_at FROM user_preferences")
        pref_rows = cursor.fetchall()
        for k, v, src, conf, upd in pref_rows:
            source_type = "passive_learned" if src == "passive_learned" else "explicit"
            conf_label = "INFERRED" if source_type == "passive_learned" else "CONFIRMED"
            conf_val = float(conf) if conf is not None else (0.88 if source_type == "passive_learned" else 1.0)
            mem_id = f"mem_legacy_{uuid.uuid5(uuid.NAMESPACE_DNS, k).hex[:12]}"
            upd_ts = upd or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                INSERT OR IGNORE INTO memories (
                    memory_id, user_id, project_id, category, key, value, source_type,
                    confidence_label, confidence_score, created_at, updated_at, last_confirmed_at,
                    is_active, is_deleted
                ) VALUES (?, 'usr_master', NULL, 'preference', ?, ?, ?, ?, ?, ?, ?, ?, 1, 0)
            """, (mem_id, k, v, source_type, conf_label, conf_val, upd_ts, upd_ts, upd_ts))

    # Verify FTS index population
    cursor.execute("SELECT count(*) FROM memories_fts")
    fts_count = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM memories")
    mem_count = cursor.fetchone()[0]
    if mem_count > 0 and fts_count == 0:
        cursor.execute("INSERT INTO memories_fts(rowid, key, value, category) SELECT rowid, key, value, category FROM memories")

    # 8. Record migration completion and update PRAGMA user_version
    cursor.execute("""
        INSERT INTO schema_migrations (version, migration_name)
        VALUES (1, '001_initial_phase2_schema')
    """)
    set_schema_version(conn, 1)

    return {"version": 1, "status": "applied", "name": "001_initial_phase2_schema"}


MIGRATIONS = [
    (1, "001_initial_phase2_schema", migration_001_initial_phase2_schema),
]


def run_migrations(target_db: Union[str, Path, sqlite3.Connection]) -> List[Dict[str, Any]]:
    """Execute all pending migrations against the target SQLite database."""
    should_close = False
    if isinstance(target_db, (str, Path)):
        conn = sqlite3.connect(str(target_db), timeout=15.0)
        should_close = True
    else:
        conn = target_db

    conn.execute("PRAGMA foreign_keys = ON;")
    results = []

    try:
        with conn:
            cursor = conn.cursor()
            # Ensure tracking table exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    migration_name TEXT NOT NULL,
                    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("SELECT version FROM schema_migrations")
            applied = {row[0] for row in cursor.fetchall()}

            for v, name, func in MIGRATIONS:
                if v not in applied:
                    log.info("Running migration %d: %s", v, name)
                    res = func(conn)
                    results.append(res)
                else:
                    results.append({"version": v, "status": "already_applied", "name": name})

            # Check integrity
            cursor.execute("PRAGMA integrity_check")
            integrity = cursor.fetchall()
            if integrity != [("ok",)]:
                raise RuntimeError(f"Integrity check failed after migration: {integrity}")

            cursor.execute("PRAGMA foreign_key_check")
            fk_check = cursor.fetchall()
            if fk_check:
                raise RuntimeError(f"Foreign key check failed after migration: {fk_check}")

        return results
    finally:
        if should_close:
            conn.close()
