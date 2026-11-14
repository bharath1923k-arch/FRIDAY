"""Karen Tactical Knowledge & Solution Engine for Friday AI Voice Assistant.

Performs multi-source intelligence gathering across Memory, Snippets, Web, and Telemetry,
synthesizes structured 3-part solutions (Diagnosis -> Explanation -> Action Plan),
and archives past solutions into SQLite memory.
"""
import sqlite3
import logging
from typing import Dict, List, Any
from backend.memory_service import DB_FILE, memory
from backend.snippet_service import snippet_service
from backend.search_service import search_web
from backend.system_controls import get_system_telemetry

log = logging.getLogger("karen-engine")


class KarenEngine:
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
                    CREATE TABLE IF NOT EXISTS karen_solutions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        topic TEXT NOT NULL,
                        category TEXT DEFAULT 'general',
                        diagnosis TEXT NOT NULL,
                        action_plan TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.commit()
            log.info("SQLite karen_solutions table initialized.")
        except Exception as e:
            log.error("Error initializing karen_solutions table: %s", e)

    def analyze_problem(self, query: str, category: str = "general_knowledge") -> Dict[str, Any]:
        q_clean = (query or "").strip()
        cat_clean = (category or "general_knowledge").strip().lower()

        if not q_clean:
            return {"success": False, "error": "Query cannot be empty."}

        # 1. Gather Long-term Memory Context
        memory_matches = memory.search_memory(q_clean)

        # 2. Gather Snippet & Formula Context
        snippets = snippet_service.list_snippets().get("snippets", [])
        snippet_matches = [
            s for s in snippets
            if q_clean.lower() in s.get("name", "").lower() or q_clean.lower() in s.get("content", "").lower()
        ]

        # 3. Gather Web Intelligence
        web_info = ""
        try:
            web_info = search_web(q_clean)
        except Exception as e:
            web_info = f"Web search unavailable: {e}"

        # 4. Gather System Telemetry if system related
        telemetry = None
        if cat_clean in ["system_error", "performance"] or any(k in q_clean.lower() for k in ["cpu", "ram", "memory", "slow", "lag"]):
            try:
                telemetry = get_system_telemetry()
            except Exception:
                telemetry = None

        # 5. Synthesize 3-Part Solution Structure
        diagnosis = f"Tactical analysis for '{q_clean}' ({cat_clean}): evaluated memory, web intelligence, and suit metrics."
        explanation = f"Web findings: {web_info[:300]}..." if len(web_info) > 300 else f"Web findings: {web_info}"

        actions = [
            f"Review primary findings for {q_clean}.",
            "Apply target code snippet or configuration fix.",
            "Verify runtime execution and monitor system status."
        ]

        if snippet_matches:
            actions.insert(1, f"Utilize matching web-shooter formula / snippet: '{snippet_matches[0].get('name')}'")

        if telemetry and telemetry.get("cpu_percent", 0) > 80:
            actions.append(f"High CPU detected ({telemetry.get('cpu_percent')}%) - consider focusing or closing resource-heavy processes.")

        action_plan_str = "\n".join([f"{i+1}. {act}" for i, act in enumerate(actions)])

        # 6. Archive Solution to SQLite
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO karen_solutions (topic, category, diagnosis, action_plan) VALUES (?, ?, ?, ?)",
                    (q_clean, cat_clean, diagnosis, action_plan_str)
                )
                conn.commit()
        except Exception as e:
            log.warning("Failed to archive solution to SQLite: %s", e)

        return {
            "success": True,
            "query": q_clean,
            "category": cat_clean,
            "diagnosis": diagnosis,
            "explanation": explanation,
            "action_plan": action_plan_str,
            "memory_context": memory_matches,
            "snippet_matches": snippet_matches,
            "telemetry": telemetry
        }

    def get_past_solutions(self, query: str = "") -> Dict[str, Any]:
        q_clean = (query or "").strip().lower()
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if q_clean:
                    cursor.execute(
                        "SELECT id, topic, category, diagnosis, action_plan, created_at FROM karen_solutions WHERE LOWER(topic) LIKE ? ORDER BY id DESC LIMIT 10",
                        (f"%{q_clean}%",)
                    )
                else:
                    cursor.execute(
                        "SELECT id, topic, category, diagnosis, action_plan, created_at FROM karen_solutions ORDER BY id DESC LIMIT 10"
                    )
                rows = cursor.fetchall()
                results = [
                    {
                        "id": r[0],
                        "topic": r[1],
                        "category": r[2],
                        "diagnosis": r[3],
                        "action_plan": r[4],
                        "created_at": r[5]
                    }
                    for r in rows
                ]
                return {"success": True, "query": q_clean, "solutions": results}
        except Exception as e:
            log.error("Error retrieving past solutions: %s", e)
            return {"success": False, "error": str(e), "solutions": []}


karen_engine = KarenEngine()
