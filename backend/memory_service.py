"""Persistent SQLite conversation memory, normalized user/project persistent memory, FTS5 recall, and passive fact extraction for Friday."""
import sqlite3
import logging
import re
import threading
import queue
import uuid
import json
from pathlib import Path
from typing import List, Dict, Optional, Any, Union
from datetime import datetime, timezone

log = logging.getLogger("memory-service")
DB_FILE = Path(__file__).resolve().parents[1] / "friday_memory.db"

# Patterns for passive fact extraction from natural conversation
PASSIVE_FACT_PATTERNS = [
    # Favorites: "my favorite color is blue", "my favorite movie is Inception"
    (r"\bmy favorite\s+([a-zA-Z\s]+?)\s+is\s+([a-zA-Z0-9_\-\s\.\,\'\"]+)", "favorite_{0}"),
    # Preferences / Likes: "I love coding in Python", "I prefer dark mode"
    (r"\bi\s+(?:love|really like|prefer)\s+([a-zA-Z0-9_\-\s\.\,\'\"]+)", "preference_{0}"),
    # Names / Identifiers: "my name is Bharath", "call me Tony"
    (r"\bmy name is\s+([a-zA-Z0-9_\-\s]+)", "user_name"),
    (r"\bcall me\s+([a-zA-Z0-9_\-\s]+)", "user_nickname"),
    # Profession / Role: "I am a software engineer", "I work at Google"
    (r"\bi am a\s+([a-zA-Z0-9_\-\s]+)", "occupation"),
    (r"\bi work (?:at|for)\s+([a-zA-Z0-9_\-\s]+)", "workplace"),
    # Location / City: "I live in Chennai", "I'm from Bangalore"
    (r"\bi (?:live in|am from|stay in)\s+([a-zA-Z0-9_\-\s]+)", "location"),
    # Goals / Habits: "I am learning Rust", "I usually wake up at 7"
    (r"\bi am learning\s+([a-zA-Z0-9_\-\s]+)", "learning_goal"),
]

# Sensitive credentials & secret pattern detector
SENSITIVE_CREDENTIAL_PATTERNS = [
    re.compile(r"eyJ[a-zA-Z0-9_\-]{10,}\.eyJ[a-zA-Z0-9_\-]{10,}\.[a-zA-Z0-9_\-]+"),  # JWT
    re.compile(r"AIza[0-9A-Za-z\-_]{30,}"),  # Google API Key
    re.compile(r"(?:ghp_|gho_|github_pat_)[a-zA-Z0-9_]{20,}"),  # GitHub Tokens
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),  # OpenAI/LLM keys
    re.compile(r"(?:api[_-]?key|secret|password|bearer)\s*[:=]\s*['\"]?[a-zA-Z0-9_\-\.]{8,}", re.IGNORECASE),
]

SENSITIVE_KEY_PATTERNS = [
    re.compile(r"^(?:.*_)?(?:pin|password|secret|api_key|token|auth_token|access_token|private_key)$", re.IGNORECASE),
]


def is_sensitive_credential(key: str, value: str) -> bool:
    """Detect whether a key-value pair contains credentials or sensitive authentication material."""
    k_clean = (key or "").strip().lower()
    v_clean = (value or "").strip()

    for kp in SENSITIVE_KEY_PATTERNS:
        if kp.search(k_clean):
            if v_clean and v_clean.lower() not in ("none", "null", "false", "", "masked", "redacted"):
                return True

    for p in SENSITIVE_CREDENTIAL_PATTERNS:
        if p.search(v_clean):
            return True

    return False


def sanitize_dialogue_text(text: str) -> str:
    """Strip model meta-reasoning, bracketed self-corrections, thought tokens, and internal deliberations."""
    if not text:
        return ""
    # Strip markdown/parenthetical self-corrections like *(Self-Correction)* or (Self-Correction)
    t = re.sub(r'\*?\([^\)]*(?:Self-Correction|Self Correction|Thinking|Thought|Note|Correction)[^\)]*\)\*?', '', text, flags=re.IGNORECASE)
    # Strip bracketed tokens like [Thinking], [Thought], [Action]
    t = re.sub(r'\[(?:Thinking|Thought|Internal|Self-Correction|Action)[^\]]*\]', '', t, flags=re.IGNORECASE)
    # Strip meta phrases like "indistinct, I should...", "Let me provide the direct answer based on the context."
    t = re.sub(r'(?:^|\b)indistinct,?\s*(?:I should|let me|we should)?[^\.\n]*[\.\n]?', '', t, flags=re.IGNORECASE)
    t = re.sub(r'(?:^|\b)(?:Let me|I will|We should)\s+provide\s+(?:the\s+)?direct\s+answer[^\.\n]*[\.\n]?', '', t, flags=re.IGNORECASE)
    t = re.sub(r'(?:^|\b)(?:you\s+)?(?:They asked about|The user asked about|User requested)[^\.\n]*[\.\n]?', '', t, flags=re.IGNORECASE)
    t = re.sub(r'(?:^|\b)(?:The user says|The user stated|The user wants|The user mentioned|The user noted|The user is saying)[^\.\n]*[\.\n]?', '', t, flags=re.IGNORECASE)
    t = re.sub(r'(?:^|\b)(?:I need to|I must|I should)\s+(?:focus|paste|type|check|run|open|resolve|reconfigure|switch)[^\.\n]*[\.\n]?', '', t, flags=re.IGNORECASE)
    t = re.sub(r'(?:^|\b)I am trying a different typing method[^\.\n]*[\.\n]?', '', t, flags=re.IGNORECASE)
    t = re.sub(r'(?:^|\b)(?:Based on the context|From the context|Given the context),?\s*', '', t, flags=re.IGNORECASE)
    # Strip residual stray role labels
    t = re.sub(r'^(?:you|friday)\s+', '', t, flags=re.IGNORECASE)
    t = re.sub(r'\s{2,}', ' ', t)
    return t.strip()

class SQLiteMemoryService:
    def __init__(self, limit: int = 15, db_path: Optional[Union[str, Path]] = None, auto_migrate: bool = True):
        self.limit = limit
        self.db_path = Path(db_path) if db_path else DB_FILE
        self._init_db(auto_migrate=auto_migrate)
        self._extract_queue = queue.Queue()
        self._start_background_extractor()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self, auto_migrate: bool = True):
        try:
            with self._get_conn() as conn:
                conn.execute("PRAGMA journal_mode=WAL;")
                conn.execute("PRAGMA synchronous=NORMAL;")
                cursor = conn.cursor()

                # Table 1: History
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS conversation_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        role TEXT NOT NULL,
                        text TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Table 2: User Preferences & Learned Facts (Legacy)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_preferences (
                        pref_key TEXT PRIMARY KEY,
                        pref_value TEXT NOT NULL,
                        source TEXT DEFAULT 'explicit',
                        confidence REAL DEFAULT 1.0,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                try:
                    cursor.execute("PRAGMA table_info(user_preferences)")
                    cols = [col[1] for col in cursor.fetchall()]
                    if "source" not in cols:
                        cursor.execute("ALTER TABLE user_preferences ADD COLUMN source TEXT DEFAULT 'explicit'")
                    if "confidence" not in cols:
                        cursor.execute("ALTER TABLE user_preferences ADD COLUMN confidence REAL DEFAULT 1.0")
                except Exception as me:
                    log.debug("Migration check notice: %s", me)

                # Table 3: Daily Agenda / Reminders
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS daily_agenda (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task TEXT NOT NULL,
                        status TEXT DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Table 4: FTS5 Full-Text Virtual Table for deep conversation search
                cursor.execute("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS conversation_history_fts USING fts5(
                        role,
                        text,
                        content='conversation_history',
                        content_rowid='id'
                    )
                """)

                # Triggers to keep conversation FTS synchronized
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_history_ai AFTER INSERT ON conversation_history BEGIN
                        INSERT INTO conversation_history_fts(rowid, role, text) VALUES (new.id, new.role, new.text);
                    END;
                """)

                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_history_ad AFTER DELETE ON conversation_history BEGIN
                        INSERT INTO conversation_history_fts(conversation_history_fts, rowid, role, text) VALUES('delete', old.id, old.role, old.text);
                    END;
                """)

                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_history_au AFTER UPDATE ON conversation_history BEGIN
                        INSERT INTO conversation_history_fts(conversation_history_fts, rowid, role, text) VALUES('delete', old.id, old.role, old.text);
                        INSERT INTO conversation_history_fts(rowid, role, text) VALUES (new.id, new.role, new.text);
                    END;
                """)

                # Check if FTS index needs initial population
                cursor.execute("SELECT count(*) FROM conversation_history_fts")
                fts_count = cursor.fetchone()[0]
                cursor.execute("SELECT count(*) FROM conversation_history")
                hist_count = cursor.fetchone()[0]
                if hist_count > 0 and fts_count == 0:
                    cursor.execute("INSERT INTO conversation_history_fts(rowid, role, text) SELECT id, role, text FROM conversation_history")

                # Table 5: Episodic Memory & Daily Journaling
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS episodic_journals (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        journal_date TEXT NOT NULL,
                        title TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        tags TEXT DEFAULT '',
                        key_learnings TEXT DEFAULT '',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Table 6: Entity Relationship Knowledge Graph
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS entity_graph (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        source_entity TEXT NOT NULL,
                        relation TEXT NOT NULL,
                        target_entity TEXT NOT NULL,
                        context TEXT DEFAULT '',
                        confidence REAL DEFAULT 1.0,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(source_entity, relation, target_entity)
                    )
                """)

                # Table 7: Active Working Memory & Task Scratchpad Stack
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS active_task_scratchpad (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_name TEXT NOT NULL,
                        status TEXT DEFAULT 'active',
                        priority INTEGER DEFAULT 1,
                        notes TEXT DEFAULT '',
                        step_index INTEGER DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Table 8: Adaptive Personality & Mood State Tracking
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS persona_mood_state (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        mode TEXT DEFAULT 'tactical_copilot',
                        urgency_level TEXT DEFAULT 'normal',
                        user_tone TEXT DEFAULT 'focused',
                        verbosity TEXT DEFAULT 'concise',
                        pacing TEXT DEFAULT 'standard',
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                cursor.execute("SELECT count(*) FROM persona_mood_state")
                if cursor.fetchone()[0] == 0:
                    cursor.execute("INSERT INTO persona_mood_state (mode, urgency_level, user_tone, verbosity, pacing) VALUES ('tactical_copilot', 'normal', 'focused', 'concise', 'standard')")

                conn.commit()

            if auto_migrate:
                from backend.memory_migrations import run_migrations
                run_migrations(self.db_path)

            log.info("SQLite Friday Memory DB Initialized at %s", self.db_path)
        except Exception as e:
            log.error("Error initializing SQLite memory DB: %s", e)

    def _start_background_extractor(self):
        """Worker thread to extract passive facts without blocking conversation latency."""
        def _worker():
            while True:
                try:
                    item = self._extract_queue.get()
                    if item is None:
                        break
                    if len(item) == 3:
                        role, text, turn_user_id = item
                    else:
                        role, text = item
                        turn_user_id = "usr_master"
                    if role == "user":
                        self._extract_passive_facts(text, user_id=turn_user_id)
                except Exception as ex:
                    log.debug("Background fact extractor error: %s", ex)
                finally:
                    self._extract_queue.task_done()

        t = threading.Thread(target=_worker, daemon=True, name="FridayFactExtractor")
        t.start()

    def _extract_passive_facts(self, text: str, user_id: str = "usr_master"):
        """Analyze text using heuristics to extract implicit preferences with user scoping."""
        if not text or len(text.strip()) < 8:
            return
        cleaned = text.strip()
        lower_cleaned = cleaned.lower()

        # Stop words / command filtering (don't learn assistant commands as facts)
        if lower_cleaned.startswith(("friday", "hey friday", "open ", "close ", "run ", "commit ", "what is", "search ")):
            return

        for pattern, key_template in PASSIVE_FACT_PATTERNS:
            match = re.search(pattern, lower_cleaned, re.IGNORECASE)
            if match:
                groups = match.groups()
                if len(groups) == 2:
                    sub_key = re.sub(r"[^a-zA-Z0-9_]", "_", groups[0].strip()).strip("_")
                    val = groups[1].strip().strip(".,!?:;")
                    if 1 < len(val) < 80:
                        fact_key = key_template.format(sub_key)
                        try:
                            self.set_preference(fact_key, val, source="passive_learned", confidence=0.88, user_id=user_id)
                            log.info("Passively learned fact for %s: %s -> %s", user_id, fact_key, val)
                        except Exception as e:
                            log.debug("Skipping invalid fact: %s", e)
                elif len(groups) == 1:
                    val = groups[0].strip().strip(".,!?:;")
                    if 1 < len(val) < 80:
                        fact_key = key_template
                        try:
                            self.set_preference(fact_key, val, source="passive_learned", confidence=0.88, user_id=user_id)
                            log.info("Passively learned fact for %s: %s -> %s", user_id, fact_key, val)
                        except Exception as e:
                            log.debug("Skipping invalid fact: %s", e)

    # =========================================================================
    # USER & PROJECT IDENTITY MANAGEMENT (Phase 2)
    # =========================================================================
    def create_user(self, user_id: str, username: str, display_name: str = "") -> Dict[str, Any]:
        """Register or update an isolated user identity."""
        u_id = user_id.strip()
        u_name = username.strip()
        d_name = display_name.strip()
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO users (user_id, username, display_name)
                   VALUES (?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET
                       username=excluded.username,
                       display_name=excluded.display_name,
                       updated_at=CURRENT_TIMESTAMP""",
                (u_id, u_name, d_name)
            )
            conn.commit()
            return {"user_id": u_id, "username": u_name, "display_name": d_name}

    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Fetch user by user_id."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, username, display_name, created_at, updated_at FROM users WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return {
                    "user_id": row[0],
                    "username": row[1],
                    "display_name": row[2],
                    "created_at": row[3],
                    "updated_at": row[4]
                }
            return None

    def create_project(self, project_id: str, owner_user_id: str, name: str, description: str = "") -> Dict[str, Any]:
        """Create or update a project owned by a specific user."""
        p_id = project_id.strip()
        u_id = owner_user_id.strip()
        p_name = name.strip()
        desc = description.strip()
        if not self.get_user(u_id):
            raise ValueError(f"Owner user '{u_id}' does not exist.")
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO projects (project_id, owner_user_id, name, description)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(project_id) DO UPDATE SET
                       name=excluded.name,
                       description=excluded.description,
                       updated_at=CURRENT_TIMESTAMP""",
                (p_id, u_id, p_name, desc)
            )
            conn.commit()
            return {"project_id": p_id, "owner_user_id": u_id, "name": p_name, "description": desc}

    def get_projects(self, user_id: str) -> List[Dict[str, Any]]:
        """Retrieve all projects owned by a user."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT project_id, owner_user_id, name, description, created_at, updated_at FROM projects WHERE owner_user_id = ? ORDER BY name ASC",
                (user_id,)
            )
            return [
                {
                    "project_id": r[0],
                    "owner_user_id": r[1],
                    "name": r[2],
                    "description": r[3],
                    "created_at": r[4],
                    "updated_at": r[5]
                }
                for r in cursor.fetchall()
            ]

    # =========================================================================
    # NORMALIZED MEMORY CRUD & SEARCH (Phase 2)
    # =========================================================================
    def create_memory(
        self,
        user_id: str,
        category: str,
        key: str,
        value: str,
        project_id: Optional[str] = None,
        confidence_label: str = "CONFIRMED",
        confidence_score: Optional[float] = None,
        source_type: str = "explicit",
        source_ref: str = "",
        structured_data: Optional[Dict[str, Any]] = None,
        expires_at: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new normalized memory item with strict user isolation, validation, and screening."""
        if not user_id or not self.get_user(user_id):
            raise ValueError(f"Cannot store memory: User '{user_id}' does not exist.")

        if is_sensitive_credential(key, value):
            raise ValueError("Sensitive credential detected in memory key or value; storage rejected.")

        valid_labels = ("CONFIRMED", "REPORTED", "INFERRED", "OUTDATED")
        c_label = confidence_label.upper()
        if c_label not in valid_labels:
            raise ValueError(f"Invalid confidence_label: {confidence_label}. Must be one of {valid_labels}")

        if project_id:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT owner_user_id FROM projects WHERE project_id = ?", (project_id,))
                row = cursor.fetchone()
                if not row or row[0] != user_id:
                    raise ValueError(f"Project '{project_id}' does not exist or does not belong to user '{user_id}'.")

        c_score = float(confidence_score) if confidence_score is not None else (
            1.0 if c_label == "CONFIRMED" else (0.85 if c_label == "REPORTED" else (0.65 if c_label == "INFERRED" else 0.0))
        )
        c_score = max(0.0, min(1.0, c_score))

        mem_id = f"mem_{uuid.uuid4().hex[:12]}"
        struct_json = json.dumps(structured_data) if structured_data else None

        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO memories (
                    memory_id, user_id, project_id, category, key, value, structured_data,
                    source_type, source_ref, confidence_label, confidence_score,
                    expires_at, is_active, is_deleted
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0)""",
                (
                    mem_id, user_id, project_id, category.strip(), key.strip(), value.strip(),
                    struct_json, source_type, source_ref, c_label, c_score, expires_at
                )
            )
            # Sync backward-compatible preference for usr_master
            if category == "preference" and user_id == "usr_master":
                cursor.execute(
                    """INSERT INTO user_preferences (pref_key, pref_value, source, confidence)
                       VALUES (?, ?, ?, ?)
                       ON CONFLICT(pref_key) DO UPDATE SET
                           pref_value=excluded.pref_value, source=excluded.source,
                           confidence=excluded.confidence, updated_at=CURRENT_TIMESTAMP""",
                    (key.strip(), value.strip(), source_type, c_score)
                )
            conn.commit()

        return {
            "memory_id": mem_id,
            "user_id": user_id,
            "project_id": project_id,
            "category": category.strip(),
            "key": key.strip(),
            "value": value.strip(),
            "confidence_label": c_label,
            "confidence_score": c_score,
            "source_type": source_type,
            "is_active": 1,
            "is_deleted": 0
        }

    def update_memory(
        self,
        memory_id: str,
        user_id: str,
        value: Optional[str] = None,
        confidence_label: Optional[str] = None,
        confidence_score: Optional[float] = None,
        category: Optional[str] = None,
        structured_data: Optional[Dict[str, Any]] = None,
        project_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update an existing memory with strict user isolation."""
        existing = self.get_memory(memory_id, user_id=user_id)
        if not existing:
            raise ValueError(f"Memory '{memory_id}' not found for user '{user_id}'.")

        val = value if value is not None else existing["value"]
        if is_sensitive_credential(existing["key"], val):
            raise ValueError("Sensitive credential detected in memory update; storage rejected.")

        c_label = confidence_label.upper() if confidence_label else existing["confidence_label"]
        valid_labels = ("CONFIRMED", "REPORTED", "INFERRED", "OUTDATED")
        if c_label not in valid_labels:
            raise ValueError(f"Invalid confidence_label: {confidence_label}. Must be one of {valid_labels}")

        c_score = float(confidence_score) if confidence_score is not None else existing["confidence_score"]
        c_score = max(0.0, min(1.0, c_score))
        cat = category if category is not None else existing["category"]
        p_id = project_id if project_id is not None else existing["project_id"]

        if p_id and p_id != existing["project_id"]:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT owner_user_id FROM projects WHERE project_id = ?", (p_id,))
                row = cursor.fetchone()
                if not row or row[0] != user_id:
                    raise ValueError(f"Project '{p_id}' does not exist or does not belong to user '{user_id}'.")

        struct_json = json.dumps(structured_data) if structured_data is not None else existing.get("structured_data")
        is_active = 0 if c_label == "OUTDATED" else existing["is_active"]

        with self._get_conn() as conn:
            cursor = conn.cursor()
            if c_label == "CONFIRMED":
                cursor.execute(
                    """UPDATE memories SET
                        value = ?, confidence_label = ?, confidence_score = ?, category = ?,
                        project_id = ?, structured_data = ?, is_active = ?,
                        updated_at = CURRENT_TIMESTAMP, last_confirmed_at = CURRENT_TIMESTAMP
                    WHERE memory_id = ? AND user_id = ?""",
                    (val, c_label, c_score, cat, p_id, struct_json, is_active, memory_id, user_id)
                )
            else:
                cursor.execute(
                    """UPDATE memories SET
                        value = ?, confidence_label = ?, confidence_score = ?, category = ?,
                        project_id = ?, structured_data = ?, is_active = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE memory_id = ? AND user_id = ?""",
                    (val, c_label, c_score, cat, p_id, struct_json, is_active, memory_id, user_id)
                )
            if cat == "preference" and user_id == "usr_master":
                cursor.execute(
                    """INSERT INTO user_preferences (pref_key, pref_value, source, confidence)
                       VALUES (?, ?, ?, ?)
                       ON CONFLICT(pref_key) DO UPDATE SET
                           pref_value=excluded.pref_value, confidence=excluded.confidence, updated_at=CURRENT_TIMESTAMP""",
                    (existing["key"], val, existing["source_type"], c_score)
                )
            conn.commit()

        res = self.get_memory(memory_id, user_id=user_id)
        if not res:
            raise RuntimeError("Memory not found immediately after update.")
        return res

    def mark_memory_outdated(self, memory_id: str, user_id: str) -> bool:
        """Mark memory as outdated and inactive. Enforces user isolation."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE memories SET
                    confidence_label = 'OUTDATED',
                    is_active = 0,
                    updated_at = CURRENT_TIMESTAMP
                   WHERE memory_id = ? AND user_id = ?""",
                (memory_id, user_id)
            )
            conn.commit()
            return cursor.rowcount > 0

    def delete_memory(self, memory_id: str, user_id: str, soft: bool = True) -> bool:
        """Soft delete (or hard delete) a memory with strict user isolation."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            if soft:
                cursor.execute(
                    """UPDATE memories SET
                        is_deleted = 1,
                        is_active = 0,
                        updated_at = CURRENT_TIMESTAMP
                       WHERE memory_id = ? AND user_id = ?""",
                    (memory_id, user_id)
                )
            else:
                cursor.execute("DELETE FROM memories WHERE memory_id = ? AND user_id = ?", (memory_id, user_id))
            conn.commit()
            return cursor.rowcount > 0

    def get_memory(self, memory_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Fetch single memory by ID, optionally verifying user ownership."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            if user_id:
                cursor.execute(
                    """SELECT memory_id, user_id, project_id, category, key, value, structured_data,
                              source_type, source_ref, confidence_label, confidence_score,
                              created_at, updated_at, last_confirmed_at, expires_at, is_active, is_deleted
                       FROM memories WHERE memory_id = ? AND user_id = ?""",
                    (memory_id, user_id)
                )
            else:
                cursor.execute(
                    """SELECT memory_id, user_id, project_id, category, key, value, structured_data,
                              source_type, source_ref, confidence_label, confidence_score,
                              created_at, updated_at, last_confirmed_at, expires_at, is_active, is_deleted
                       FROM memories WHERE memory_id = ?""",
                    (memory_id,)
                )
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "memory_id": row[0],
                "user_id": row[1],
                "project_id": row[2],
                "category": row[3],
                "key": row[4],
                "value": row[5],
                "structured_data": row[6],
                "source_type": row[7],
                "source_ref": row[8],
                "confidence_label": row[9],
                "confidence_score": row[10],
                "created_at": row[11],
                "updated_at": row[12],
                "last_confirmed_at": row[13],
                "expires_at": row[14],
                "is_active": row[15],
                "is_deleted": row[16],
            }

    def get_memory_by_key(
        self,
        user_id: str,
        key: str,
        project_id: Optional[str] = None,
        include_outdated: bool = False
    ) -> Optional[Dict[str, Any]]:
        """Retrieve the most relevant active memory for a given key, prioritizing project scope over global."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            query = """
                SELECT memory_id, user_id, project_id, category, key, value, structured_data,
                       source_type, source_ref, confidence_label, confidence_score,
                       created_at, updated_at, last_confirmed_at, expires_at, is_active, is_deleted
                FROM memories
                WHERE user_id = ? AND key = ? AND is_deleted = 0
            """
            params: List[Any] = [user_id, key]
            if not include_outdated:
                query += " AND is_active = 1 AND confidence_label != 'OUTDATED'"
            if project_id:
                query += " AND (project_id = ? OR project_id IS NULL) ORDER BY (project_id IS NOT NULL) DESC, confidence_score DESC, updated_at DESC LIMIT 1"
                params.append(project_id)
            else:
                query += " ORDER BY confidence_score DESC, updated_at DESC LIMIT 1"
            cursor.execute(query, tuple(params))
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "memory_id": row[0],
                "user_id": row[1],
                "project_id": row[2],
                "category": row[3],
                "key": row[4],
                "value": row[5],
                "structured_data": row[6],
                "source_type": row[7],
                "source_ref": row[8],
                "confidence_label": row[9],
                "confidence_score": row[10],
                "created_at": row[11],
                "updated_at": row[12],
                "last_confirmed_at": row[13],
                "expires_at": row[14],
                "is_active": row[15],
                "is_deleted": row[16],
            }

    def list_memories(
        self,
        user_id: str,
        project_id: Optional[str] = None,
        category: Optional[str] = None,
        include_outdated: bool = False,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List memories strictly isolated by user_id and optionally filtered by project/category."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            query = """
                SELECT memory_id, user_id, project_id, category, key, value, structured_data,
                       source_type, source_ref, confidence_label, confidence_score,
                       created_at, updated_at, last_confirmed_at, expires_at, is_active, is_deleted
                FROM memories
                WHERE user_id = ? AND is_deleted = 0
            """
            params: List[Any] = [user_id]
            if not include_outdated:
                query += " AND is_active = 1 AND confidence_label != 'OUTDATED'"
            if project_id is not None:
                query += " AND project_id = ?"
                params.append(project_id)
            if category is not None:
                query += " AND category = ?"
                params.append(category)
            query += " ORDER BY updated_at DESC LIMIT ?"
            params.append(limit)
            cursor.execute(query, tuple(params))
            return [
                {
                    "memory_id": r[0],
                    "user_id": r[1],
                    "project_id": r[2],
                    "category": r[3],
                    "key": r[4],
                    "value": r[5],
                    "structured_data": r[6],
                    "source_type": r[7],
                    "source_ref": r[8],
                    "confidence_label": r[9],
                    "confidence_score": r[10],
                    "created_at": r[11],
                    "updated_at": r[12],
                    "last_confirmed_at": r[13],
                    "expires_at": r[14],
                    "is_active": r[15],
                    "is_deleted": r[16],
                }
                for r in cursor.fetchall()
            ]

    def search_memories(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Deep full-text search across memories using memories_fts with user isolation."""
        q = (query or "").strip()
        if not q or not user_id:
            return []
        results = []
        try:
            tokens = [t for t in re.findall(r"\w+", q) if t]
            if tokens:
                fts_query = " AND ".join(f'"{t}"*' for t in tokens)
            else:
                fts_query = f'"{q}"'

            with self._get_conn() as conn:
                cursor = conn.cursor()
                sql = """
                    SELECT m.memory_id, m.user_id, m.project_id, m.category, m.key, m.value,
                           m.confidence_label, m.confidence_score, m.updated_at, bm25(memories_fts) as rank
                    FROM memories_fts fts
                    JOIN memories m ON fts.rowid = m.rowid
                    WHERE memories_fts MATCH ? AND m.user_id = ? AND m.is_deleted = 0 AND m.is_active = 1 AND m.confidence_label != 'OUTDATED'
                """
                params: List[Any] = [fts_query, user_id]
                if project_id:
                    sql += " AND (m.project_id = ? OR m.project_id IS NULL)"
                    params.append(project_id)
                sql += " ORDER BY rank ASC, m.confidence_score DESC LIMIT ?"
                params.append(limit)
                cursor.execute(sql, tuple(params))
                for r in cursor.fetchall():
                    results.append({
                        "memory_id": r[0],
                        "user_id": r[1],
                        "project_id": r[2],
                        "category": r[3],
                        "key": r[4],
                        "value": r[5],
                        "confidence_label": r[6],
                        "confidence_score": r[7],
                        "updated_at": r[8],
                        "relevance_score": round(float(-r[9]), 2) if r[9] else 1.0
                    })
        except Exception as e:
            log.warning("FTS5 memory search fallback: %s", e)

        # Fallback to substring LIKE search if no results found
        if not results:
            pattern = f"%{q.lower()}%"
            with self._get_conn() as conn:
                cursor = conn.cursor()
                sql = """
                    SELECT memory_id, user_id, project_id, category, key, value,
                           confidence_label, confidence_score, updated_at
                    FROM memories
                    WHERE user_id = ? AND is_deleted = 0 AND is_active = 1 AND confidence_label != 'OUTDATED'
                      AND (LOWER(key) LIKE ? OR LOWER(value) LIKE ?)
                """
                params = [user_id, pattern, pattern]
                if project_id:
                    sql += " AND (project_id = ? OR project_id IS NULL)"
                    params.append(project_id)
                sql += " ORDER BY confidence_score DESC LIMIT ?"
                params.append(limit)
                cursor.execute(sql, tuple(params))
                for r in cursor.fetchall():
                    results.append({
                        "memory_id": r[0],
                        "user_id": r[1],
                        "project_id": r[2],
                        "category": r[3],
                        "key": r[4],
                        "value": r[5],
                        "confidence_label": r[6],
                        "confidence_score": r[7],
                        "updated_at": r[8],
                        "relevance_score": 1.0
                    })
        return results

    # =========================================================================
    # BACKWARD COMPATIBILITY & CONVERSATION METHODS
    # =========================================================================
    def add_turn(self, role: str, text: str, user_id: Optional[str] = None, project_id: Optional[str] = None):
        """Append turn to conversation history. Keeps historical turns unassigned when user_id is None."""
        if not text or not text.strip():
            return
        cleaned = sanitize_dialogue_text(text)
        if not cleaned:
            return
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if user_id:
                    cursor.execute(
                        "INSERT OR IGNORE INTO users (user_id, username, display_name) VALUES (?, ?, ?)",
                        (user_id, user_id, user_id)
                    )
                cursor.execute(
                    "INSERT INTO conversation_history (role, text, user_id, project_id) VALUES (?, ?, ?, ?)",
                    (role, cleaned, user_id, project_id)
                )
                conn.commit()

            # Enqueue turn for non-blocking passive learning with tenant isolation
            if role == "user":
                self._extract_queue.put((role, cleaned, user_id or "usr_master"))
        except Exception as e:
            log.warning("Error saving turn to SQLite: %s", e)

    def set_preference(self, key: str, value: str, source: str = "explicit", confidence: float = 1.0, user_id: Optional[str] = None):
        """Save preference to user_preferences table (usr_master only) and memories table for specific user."""
        if is_sensitive_credential(key, value):
            raise ValueError("Sensitive credential detected in preference key or value; storage rejected.")
        target_user = user_id or "usr_master"
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                # Ensure target user exists in users table to satisfy foreign keys
                cursor.execute(
                    "INSERT OR IGNORE INTO users (user_id, username, display_name) VALUES (?, ?, ?)",
                    (target_user, target_user, target_user)
                )

                # usr_master updates legacy user_preferences table for backward compatibility
                if target_user == "usr_master":
                    cursor.execute(
                        """INSERT INTO user_preferences (pref_key, pref_value, source, confidence) 
                           VALUES (?, ?, ?, ?) 
                           ON CONFLICT(pref_key) DO UPDATE SET 
                               pref_value=?, source=?, confidence=?, updated_at=CURRENT_TIMESTAMP""",
                        (key, value, source, confidence, value, source, confidence)
                    )

                # Mirror/upsert to normalized memories table for target_user
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                if cursor.fetchone():
                    conf_label = "INFERRED" if source == "passive_learned" else "CONFIRMED"
                    cursor.execute(
                        "SELECT memory_id FROM memories WHERE user_id = ? AND key = ? AND is_deleted = 0",
                        (target_user, key)
                    )
                    existing = cursor.fetchone()
                    if existing:
                        cursor.execute(
                            """UPDATE memories SET
                                value = ?, source_type = ?, confidence_label = ?, confidence_score = ?,
                                updated_at = CURRENT_TIMESTAMP, last_confirmed_at = CURRENT_TIMESTAMP, is_active = 1
                               WHERE memory_id = ? AND user_id = ?""",
                            (value, source, conf_label, confidence, existing[0], target_user)
                        )
                    else:
                        mem_id = f"mem_pref_{uuid.uuid4().hex[:12]}"
                        cursor.execute(
                            """INSERT INTO memories (
                                memory_id, user_id, project_id, category, key, value, source_type,
                                confidence_label, confidence_score, is_active, is_deleted
                            ) VALUES (?, ?, NULL, 'preference', ?, ?, ?, ?, ?, 1, 0)""",
                            (mem_id, target_user, key, value, source, conf_label, confidence)
                        )
                conn.commit()
        except Exception as e:
            log.warning("Error saving preference to SQLite: %s", e)
            raise

    def get_preference(self, key: str, user_id: Optional[str] = None) -> Optional[str]:
        """Retrieve preference value by key with strict tenant isolation."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if user_id and user_id != "usr_master":
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                    if cursor.fetchone():
                        cursor.execute(
                            "SELECT value FROM memories WHERE user_id = ? AND key = ? AND is_deleted = 0 AND is_active = 1 ORDER BY updated_at DESC LIMIT 1",
                            (user_id, key)
                        )
                        row = cursor.fetchone()
                        return row[0] if row else None
                    return None

                # For usr_master or unassigned: check user_preferences, then memories
                cursor.execute("SELECT pref_value FROM user_preferences WHERE pref_key = ?", (key,))
                row = cursor.fetchone()
                if row:
                    return row[0]
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                if cursor.fetchone():
                    cursor.execute(
                        "SELECT value FROM memories WHERE user_id = 'usr_master' AND key = ? AND is_deleted = 0 AND is_active = 1",
                        (key,)
                    )
                    row = cursor.fetchone()
                    return row[0] if row else None
                return None
        except Exception as e:
            log.warning("Error getting preference %s: %s", key, e)
            return None

    def get_all_preferences(self, include_metadata: bool = False, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Retrieve all preferences with strict tenant isolation."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if user_id and user_id != "usr_master":
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                    if not cursor.fetchone():
                        return {}
                    cursor.execute(
                        "SELECT key, value, source_type, confidence_score FROM memories WHERE user_id = ? AND category = 'preference' AND is_deleted = 0 AND is_active = 1 ORDER BY key ASC",
                        (user_id,)
                    )
                    if include_metadata:
                        return {
                            row[0]: {"value": row[1], "source": row[2], "confidence": row[3]}
                            for row in cursor.fetchall()
                        }
                    return {row[0]: row[1] for row in cursor.fetchall()}

                # usr_master or unassigned
                cursor.execute("SELECT pref_key, pref_value, source, confidence FROM user_preferences ORDER BY pref_key ASC")
                if include_metadata:
                    return {
                        row[0]: {"value": row[1], "source": row[2], "confidence": row[3]}
                        for row in cursor.fetchall()
                    }
                return {row[0]: row[1] for row in cursor.fetchall()}
        except Exception as e:
            log.warning("Error fetching preferences: %s", e)
            return {}

    def get_learned_facts(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve facts passively learned from conversations with strict tenant isolation."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if user_id and user_id != "usr_master":
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                    if not cursor.fetchone():
                        return []
                    cursor.execute(
                        "SELECT key, value, source_type, confidence_score, updated_at FROM memories WHERE user_id = ? AND source_type = 'passive_learned' AND is_deleted = 0 AND is_active = 1 ORDER BY updated_at DESC",
                        (user_id,)
                    )
                    return [
                        {"key": r[0], "value": r[1], "source": r[2], "confidence": r[3], "updated_at": r[4]}
                        for r in cursor.fetchall()
                    ]

                if user_id == "usr_master":
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                    if cursor.fetchone():
                        cursor.execute(
                            "SELECT key, value, source_type, confidence_score, updated_at FROM memories WHERE user_id = 'usr_master' AND source_type = 'passive_learned' AND is_deleted = 0 AND is_active = 1 ORDER BY updated_at DESC"
                        )
                        rows = cursor.fetchall()
                        if rows:
                            return [
                                {"key": r[0], "value": r[1], "source": r[2], "confidence": r[3], "updated_at": r[4]}
                                for r in rows
                            ]

                cursor.execute(
                    "SELECT pref_key, pref_value, source, confidence, updated_at FROM user_preferences WHERE source='passive_learned' ORDER BY updated_at DESC"
                )
                return [
                    {"key": r[0], "value": r[1], "source": r[2], "confidence": r[3], "updated_at": r[4]}
                    for r in cursor.fetchall()
                ]
        except Exception as e:
            log.warning("Error fetching learned facts: %s", e)
            return []

    def forget_preference(self, key: str, user_id: Optional[str] = None) -> bool:
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if user_id and user_id != "usr_master":
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                    if cursor.fetchone():
                        cursor.execute(
                            "UPDATE memories SET is_active = 0, is_deleted = 1, updated_at = CURRENT_TIMESTAMP WHERE user_id = ? AND key = ?",
                            (user_id, key)
                        )
                        conn.commit()
                        return cursor.rowcount > 0
                    return False

                cursor.execute("DELETE FROM user_preferences WHERE pref_key=?", (key,))
                cnt = cursor.rowcount
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                if cursor.fetchone():
                    cursor.execute(
                        "UPDATE memories SET is_active = 0, is_deleted = 1, updated_at = CURRENT_TIMESTAMP WHERE user_id = 'usr_master' AND key = ?",
                        (key,)
                    )
                conn.commit()
                return cnt > 0
        except Exception as e:
            log.warning("Error deleting preference %s: %s", key, e)
            return False

    def search_conversation_deep(
        self,
        query: str,
        limit: int = 8,
        user_id: Optional[str] = None,
        include_legacy: bool = False
    ) -> List[Dict[str, Any]]:
        """Deep semantic full-text search across historical conversations using SQLite FTS5."""
        q = (query or "").strip()
        if not q:
            return []
        results = []
        try:
            tokens = [t for t in re.findall(r"\w+", q) if t]
            if not tokens:
                fts_query = f'"{q}"'
            else:
                fts_query = " OR ".join(f'"{t}"*' for t in tokens if len(t) > 1) or f'"{q}"'

            with self._get_conn() as conn:
                cursor = conn.cursor()
                sql = """
                    SELECT h.id, h.role, h.text, h.created_at, bm25(conversation_history_fts) as rank
                    FROM conversation_history_fts fts
                    JOIN conversation_history h ON fts.rowid = h.id
                    WHERE conversation_history_fts MATCH ?
                """
                params: List[Any] = [fts_query]
                if user_id:
                    if include_legacy or user_id == "usr_master":
                        sql += " AND (h.user_id = ? OR h.user_id IS NULL)"
                    else:
                        sql += " AND h.user_id = ?"
                    params.append(user_id)

                sql += " ORDER BY rank ASC, h.id DESC LIMIT ?"
                params.append(limit)
                cursor.execute(sql, tuple(params))
                for row in cursor.fetchall():
                    speaker = "User" if row[1] == "user" else "Friday"
                    results.append({
                        "id": row[0],
                        "role": row[1],
                        "speaker": speaker,
                        "text": row[2],
                        "created_at": row[3],
                        "relevance_score": round(float(-row[4]), 2) if row[4] else 1.0
                    })
        except Exception as e:
            log.warning("FTS5 conversation search warning: %s. Falling back to LIKE search.", e)
            try:
                pattern = f"%{q.lower()}%"
                with self._get_conn() as conn:
                    cursor = conn.cursor()
                    sql = "SELECT id, role, text, created_at FROM conversation_history WHERE LOWER(text) LIKE ?"
                    params = [pattern]
                    if user_id:
                        if include_legacy or user_id == "usr_master":
                            sql += " AND (user_id = ? OR user_id IS NULL)"
                        else:
                            sql += " AND user_id = ?"
                        params.append(user_id)
                    sql += " ORDER BY id DESC LIMIT ?"
                    params.append(limit)
                    cursor.execute(sql, tuple(params))
                    for r in cursor.fetchall():
                        results.append({
                            "id": r[0],
                            "role": r[1],
                            "speaker": "User" if r[1] == "user" else "Friday",
                            "text": r[2],
                            "created_at": r[3],
                            "relevance_score": 1.0
                        })
            except Exception as e2:
                log.error("Fallback search failed: %s", e2)

        return results

    def search_memory(
        self,
        query: str,
        user_id: Optional[str] = None,
        project_id: Optional[str] = None,
        include_legacy: bool = False
    ) -> List[Dict[str, str]]:
        """Unified search across preferences and recent conversations with user scoping."""
        q = (query or "").strip().lower()
        if not q:
            return []
        results = []
        try:
            if user_id:
                mems = self.search_memories(query, user_id=user_id, project_id=project_id, limit=5)
                for m in mems:
                    results.append({"type": "memory", "key": m["key"], "value": m["value"], "text": f"[{m['confidence_label']}] {m['key']}: {m['value']}"})
            else:
                pattern = f"%{q}%"
                with self._get_conn() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "SELECT pref_key, pref_value, source FROM user_preferences WHERE LOWER(pref_key) LIKE ? OR LOWER(pref_value) LIKE ?",
                        (pattern, pattern)
                    )
                    for k, v, src in cursor.fetchall():
                        src_tag = "Auto-Learned" if src == "passive_learned" else "Saved"
                        results.append({"type": "preference", "key": k, "value": v, "text": f"{src_tag} [{k}]: {v}"})

            # 2. Deep Search Historical Conversations respecting user boundary
            hist_matches = self.search_conversation_deep(query, limit=5, user_id=user_id, include_legacy=include_legacy)
            for m in hist_matches:
                results.append({
                    "type": "history",
                    "role": m["role"],
                    "text": f"[{m['created_at']}] {m['speaker']}: {m['text']}"
                })
        except Exception as e:
            log.warning("Error searching memory: %s", e)
        return results

    def add_agenda_item(self, task: str):
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO daily_agenda (task) VALUES (?)", (task.strip(),))
                conn.commit()
        except Exception as e:
            log.warning("Error adding agenda item: %s", e)

    def get_agenda(self) -> List[str]:
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT task FROM daily_agenda WHERE status='pending' ORDER BY id DESC LIMIT 10")
                return [r[0] for r in cursor.fetchall()]
        except Exception as e:
            return []

    def get_recent_turns(
        self,
        limit: Optional[int] = None,
        user_id: Optional[str] = None,
        project_id: Optional[str] = None,
        include_legacy: bool = False
    ) -> List[Dict[str, str]]:
        lim = limit or self.limit
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if user_id:
                    if project_id:
                        cursor.execute(
                            "SELECT role, text FROM conversation_history WHERE user_id = ? AND project_id = ? ORDER BY id DESC LIMIT ?",
                            (user_id, project_id, lim)
                        )
                    else:
                        if include_legacy or user_id == "usr_master":
                            cursor.execute(
                                "SELECT role, text FROM conversation_history WHERE (user_id = ? OR user_id IS NULL) ORDER BY id DESC LIMIT ?",
                                (user_id, lim)
                            )
                        else:
                            cursor.execute(
                                "SELECT role, text FROM conversation_history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                                (user_id, lim)
                            )
                else:
                    cursor.execute(
                        "SELECT role, text FROM conversation_history ORDER BY id DESC LIMIT ?",
                        (lim,)
                    )
                rows = cursor.fetchall()
                rows.reverse()
                return [{"role": r[0], "text": r[1]} for r in rows]
        except Exception as e:
            return []

    # =========================================================================
    # UPGRADE 1: Episodic Memory & Daily Journaling
    # =========================================================================
    def record_journal_entry(self, title: str, summary: str, tags: str = "", key_learnings: str = "") -> Dict[str, Any]:
        """Record a structured episodic journal / daily summary entry."""
        today = datetime.now().strftime("%Y-%m-%d")
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO episodic_journals (journal_date, title, summary, tags, key_learnings)
                       VALUES (?, ?, ?, ?, ?)""",
                    (today, title.strip(), summary.strip(), tags.strip(), key_learnings.strip())
                )
                conn.commit()
                return {
                    "success": True,
                    "date": today,
                    "title": title,
                    "message": f"Episodic memory logged for {today}: '{title}'."
                }
        except Exception as e:
            log.warning("Error recording episodic journal: %s", e)
            return {"success": False, "error": str(e)}

    def get_recent_journals(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Retrieve recent episodic memory journals."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT id, journal_date, title, summary, tags, key_learnings, created_at 
                       FROM episodic_journals ORDER BY id DESC LIMIT ?""",
                    (limit,)
                )
                return [
                    {
                        "id": r[0],
                        "date": r[1],
                        "title": r[2],
                        "summary": r[3],
                        "tags": r[4],
                        "key_learnings": r[5],
                        "created_at": r[6]
                    }
                    for r in cursor.fetchall()
                ]
        except Exception as e:
            log.warning("Error fetching journals: %s", e)
            return []

    # =========================================================================
    # UPGRADE 2: Entity Relationship Knowledge Graph
    # =========================================================================
    def add_entity_relation(self, source: str, relation: str, target: str, context: str = "") -> Dict[str, Any]:
        """Add or update an entity relationship in the knowledge graph."""
        src = source.strip().lower()
        rel = relation.strip().lower()
        tgt = target.strip().lower()
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO entity_graph (source_entity, relation, target_entity, context)
                       VALUES (?, ?, ?, ?)
                       ON CONFLICT(source_entity, relation, target_entity) DO UPDATE SET
                           context=?, updated_at=CURRENT_TIMESTAMP""",
                    (src, rel, tgt, context.strip(), context.strip())
                )
                conn.commit()
                return {
                    "success": True,
                    "relation": f"[{src}] --{rel}--> [{tgt}]",
                    "message": f"Added entity relationship: {source} is {relation} {target}."
                }
        except Exception as e:
            log.warning("Error adding entity relation: %s", e)
            return {"success": False, "error": str(e)}

    def query_entity_graph(self, entity_name: str) -> List[Dict[str, Any]]:
        """Search entity graph for relationships related to an entity."""
        ent = entity_name.strip().lower()
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT source_entity, relation, target_entity, context 
                       FROM entity_graph 
                       WHERE source_entity LIKE ? OR target_entity LIKE ?
                       ORDER BY updated_at DESC LIMIT 15""",
                    (f"%{ent}%", f"%{ent}%")
                )
                return [
                    {
                        "source": r[0],
                        "relation": r[1],
                        "target": r[2],
                        "context": r[3],
                        "statement": f"{r[0].title()} {r[1]} {r[2].title()}" + (f" ({r[3]})" if r[3] else "")
                    }
                    for r in cursor.fetchall()
                ]
        except Exception as e:
            log.warning("Error querying entity graph: %s", e)
            return []

    # =========================================================================
    # UPGRADE 3: Working Memory & Active Task Scratchpad Stack
    # =========================================================================
    def push_active_task(self, task_name: str, notes: str = "", priority: int = 1) -> Dict[str, Any]:
        """Push an active multi-step task onto working memory scratchpad stack."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO active_task_scratchpad (task_name, notes, priority, status)
                       VALUES (?, ?, ?, 'active')""",
                    (task_name.strip(), notes.strip(), priority)
                )
                conn.commit()
                return {
                    "success": True,
                    "task": task_name,
                    "message": f"Active task scratchpad updated: '{task_name}' is now active."
                }
        except Exception as e:
            log.warning("Error pushing task: %s", e)
            return {"success": False, "error": str(e)}

    def get_active_tasks(self) -> List[Dict[str, Any]]:
        """Retrieve current active tasks from working memory stack."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT id, task_name, status, notes, priority, updated_at 
                       FROM active_task_scratchpad WHERE status IN ('active', 'paused')
                       ORDER BY priority DESC, id DESC LIMIT 5"""
                )
                return [
                    {"id": r[0], "task": r[1], "status": r[2], "notes": r[3], "priority": r[4], "updated_at": r[5]}
                    for r in cursor.fetchall()
                ]
        except Exception as e:
            return []

    def pop_or_complete_task(self, task_id: Optional[int] = None, task_name: Optional[str] = None) -> Dict[str, Any]:
        """Mark an active task completed or pop it from the stack."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if task_id:
                    cursor.execute("UPDATE active_task_scratchpad SET status='completed', updated_at=CURRENT_TIMESTAMP WHERE id=?", (task_id,))
                elif task_name:
                    cursor.execute("UPDATE active_task_scratchpad SET status='completed', updated_at=CURRENT_TIMESTAMP WHERE LOWER(task_name) LIKE ?", (f"%{task_name.lower()}%",))
                else:
                    cursor.execute("UPDATE active_task_scratchpad SET status='completed', updated_at=CURRENT_TIMESTAMP WHERE id = (SELECT id FROM active_task_scratchpad WHERE status='active' ORDER BY id DESC LIMIT 1)")
                conn.commit()
                return {"success": True, "message": "Task marked completed on scratchpad."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # =========================================================================
    # UPGRADE 4: Adaptive Personality & Mood State Tracking
    # =========================================================================
    def get_mood_state(self) -> Dict[str, Any]:
        """Get Friday's current adaptive personality and mood resonance state."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT mode, urgency_level, user_tone, verbosity, pacing FROM persona_mood_state ORDER BY id DESC LIMIT 1")
                row = cursor.fetchone()
                if row:
                    return {
                        "mode": row[0],
                        "urgency_level": row[1],
                        "user_tone": row[2],
                        "verbosity": row[3],
                        "pacing": row[4]
                    }
        except Exception as e:
            log.warning("Error fetching mood state: %s", e)
        return {"mode": "tactical_copilot", "urgency_level": "normal", "user_tone": "focused", "verbosity": "concise", "pacing": "standard"}

    def set_mood_state(self, mode: Optional[str] = None, urgency: Optional[str] = None, verbosity: Optional[str] = None) -> Dict[str, Any]:
        """Update personality resonance mode (e.g. 'tactical_copilot', 'brainstorming', 'chill_chat', 'high_urgency')."""
        current = self.get_mood_state()
        new_mode = mode or current["mode"]
        new_urgency = urgency or current["urgency_level"]
        new_verb = verbosity or current["verbosity"]
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO persona_mood_state (mode, urgency_level, user_tone, verbosity, pacing)
                       VALUES (?, ?, ?, ?, ?)""",
                    (new_mode, new_urgency, "adaptive", new_verb, "fast" if new_urgency == "high" else "standard")
                )
                conn.commit()
                return {
                    "success": True,
                    "mode": new_mode,
                    "urgency": new_urgency,
                    "verbosity": new_verb,
                    "message": f"Personality resonance shifted to mode: '{new_mode}' (urgency: {new_urgency}, verbosity: {new_verb})."
                }
        except Exception as e:
            return {"success": False, "error": str(e)}

    # =========================================================================
    # CONTEXT SUMMARY GENERATION (Multi-user & Project Scoped)
    # =========================================================================
    def get_context_summary(self, user_id: str = "usr_master", project_id: Optional[str] = None) -> str:
        lines = []

        # 1. Inject Normalized Memories for User (excluding OUTDATED, prioritizing CONFIRMED/REPORTED)
        try:
            memories = self.list_memories(user_id=user_id, project_id=project_id, include_outdated=False, limit=30)
            if memories:
                lines.append("\n--- SAVED USER PREFERENCES & CONFIRMED MEMORIES ---")
                confirmed = [m for m in memories if m["confidence_label"] == "CONFIRMED"]
                reported = [m for m in memories if m["confidence_label"] == "REPORTED"]
                inferred = [m for m in memories if m["confidence_label"] == "INFERRED"]

                for m in confirmed:
                    lines.append(f"• [CONFIRMED] {m['key']}: {m['value']}")
                for m in reported:
                    lines.append(f"• [REPORTED] {m['key']}: {m['value']}")
                for m in inferred:
                    lines.append(f"• [INFERRED] {m['key']}: {m['value']}")
                lines.append("--- END OF MEMORIES ---")
            else:
                prefs = self.get_all_preferences(include_metadata=True, user_id=user_id)
                if prefs:
                    lines.append("\n--- SAVED USER PREFERENCES & FACTS (NEVER FORGET THIS) ---")
                    for k, meta in prefs.items():
                        val = meta.get("value", "")
                        src = meta.get("source", "explicit")
                        tag = " (Passively Learned)" if src == "passive_learned" else ""
                        lines.append(f"• {k}: {val}{tag}")
                    lines.append("--- END OF USER PREFERENCES ---")
        except Exception as me:
            log.warning("Error fetching memories for context summary: %s", me)

        # 2. Inject Active Working Memory Tasks (Scratchpad)
        active_tasks = self.get_active_tasks()
        if active_tasks:
            lines.append("\n--- ACTIVE WORKING MEMORY (CURRENT USER TASKS) ---")
            for at in active_tasks:
                lines.append(f"• [{at['status'].upper()}] {at['task']}" + (f" (Notes: {at['notes']})" if at['notes'] else ""))
            lines.append("--- END OF ACTIVE TASKS ---")

        # 3. Inject Mood / Resonance State
        mood = self.get_mood_state()
        if mood:
            lines.append(f"\n--- CO-PILOT RESONANCE STATE: mode={mood['mode']} | urgency={mood['urgency_level']} | verbosity={mood['verbosity']} ---")

        # 4. Inject Recent Conversation History
        turns = self.get_recent_turns(user_id=user_id, project_id=project_id)
        if turns:
            history_lines = []
            for h in turns:
                cleaned = sanitize_dialogue_text(h.get("text", ""))
                if cleaned:
                    speaker = "User" if h["role"] == "user" else "Friday"
                    history_lines.append(f"{speaker}: {cleaned}")
            if history_lines:
                lines.append("\n--- RECENT CONVERSATION HISTORY ---")
                lines.extend(history_lines)
                lines.append("--- END OF HISTORY ---")

        # 5. Inject Daily Agenda
        agenda = self.get_agenda()
        if agenda:
            lines.append("\n--- USER DAILY AGENDA ---")
            for item in agenda:
                lines.append(f"• {item}")
            lines.append("--- END OF AGENDA ---")

        return "\n".join(lines)


memory = SQLiteMemoryService(auto_migrate=True)
