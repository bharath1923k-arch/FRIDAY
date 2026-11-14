"""Web-Shooter Formula & Code Snippet Manager for Friday AI Voice Assistant.

Stores, searches, and recalls reusable code snippets, web formulas, terminal macros, and boilerplate templates.
"""
import sqlite3
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

from backend.memory_service import DB_FILE

log = logging.getLogger("snippet-service")


class SnippetService:
    def __init__(self):
        self.db_path = DB_FILE
        self._init_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_path, timeout=15.0)

    def _init_db(self):
        try:
            with self._get_conn() as conn:
                conn.execute("PRAGMA journal_mode=WAL;")
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS code_snippets (
                        name TEXT PRIMARY KEY,
                        content TEXT NOT NULL,
                        language TEXT DEFAULT 'python',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.commit()
            log.info("SQLite code_snippets table initialized.")
        except Exception as e:
            log.error("Error initializing code_snippets table: %s", e)

    def save_snippet(self, name: str, content: str, language: str = "python") -> Dict[str, Any]:
        n = (name or "").strip().lower()
        if not n or not content:
            return {"success": False, "error": "Snippet name and content cannot be empty."}
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO code_snippets (name, content, language) VALUES (?, ?, ?) ON CONFLICT(name) DO UPDATE SET content=?, language=?, created_at=CURRENT_TIMESTAMP",
                    (n, content.strip(), language.lower(), content.strip(), language.lower())
                )
                conn.commit()
            return {"success": True, "name": n, "language": language, "message": f"Saved snippet '{n}' ({language})."}
        except Exception as e:
            log.warning("Error saving snippet: %s", e)
            return {"success": False, "error": str(e)}

    def get_snippet(self, name: str) -> Dict[str, Any]:
        n = (name or "").strip().lower()
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name, content, language, created_at FROM code_snippets WHERE name LIKE ?", (f"%{n}%",))
                row = cursor.fetchone()
                if row:
                    return {"success": True, "name": row[0], "content": row[1], "language": row[2], "created_at": row[3]}
                return {"success": False, "message": f"No snippet found matching '{n}'."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_snippets(self) -> Dict[str, Any]:
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name, language, created_at FROM code_snippets ORDER BY name ASC")
                snippets = [{"name": r[0], "language": r[1], "created_at": r[2]} for r in cursor.fetchall()]
                return {"success": True, "count": len(snippets), "snippets": snippets}
        except Exception as e:
            return {"success": False, "error": str(e)}


snippet_service = SnippetService()
