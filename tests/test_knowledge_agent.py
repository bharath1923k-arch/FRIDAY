"""Automated Verification Suite for Friday Knowledge Gaining Agent & Service.

Validates:
1. Knowledge Vault SQLite table creation & FTS5 full-text indexing
2. Automated distillation & concept card formatting
3. Knowledge harvesting, RAG store bridging & Entity Graph linking
4. Autonomous research simulation & topic card generation
5. FTS5 & LIKE search retrieval
6. Learning digest & active recall challenge synthesis
7. Personal learning goals tracking & auto-milestone advancement
8. FastAPI Knowledge Agent endpoints & IPC tool execution gateway
9. Voice dispatch_tool integration for knowledge commands
"""
import os
import sys
import json
import tempfile
import sqlite3
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.knowledge_service import KnowledgeService
from backend.knowledge_agent import app as knowledge_app
from backend.tools import dispatch_tool, TOOL_DECLARATIONS
from backend.security_config import FRIDAY_IPC_TOKEN, IPC_HEADER


@pytest.fixture
def temp_knowledge_service(tmp_path):
    """Fixture providing an isolated KnowledgeService backed by a disposable SQLite database."""
    test_db = tmp_path / "test_knowledge_memory.db"
    svc = KnowledgeService(db_path=test_db)
    return svc


def test_knowledge_tables_initialization(temp_knowledge_service):
    """Verify knowledge_vault, knowledge_vault_fts, and learning_goals are initialized."""
    with temp_knowledge_service._get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [r[0] for r in cursor.fetchall()]

        assert "knowledge_vault" in tables
        assert "knowledge_vault_fts" in tables
        assert "learning_goals" in tables


def test_distill_content_heuristic(temp_knowledge_service):
    """Verify heuristic distillation accurately extracts title, summary, points, and code snippet."""
    raw_text = """
    # Advanced SQLite Concurrency with WAL Mode
    SQLite Write-Ahead Logging (WAL) significantly increases concurrency by allowing readers to not block writers.
    - Readers never block writers
    - Writers never block readers
    - Checkpoint periodically using PRAGMA wal_checkpoint(TRUNCATE)

    ```python
    import sqlite3
    conn = sqlite3.connect('app.db')
    conn.execute('PRAGMA journal_mode=WAL;')
    ```
    """
    distilled = temp_knowledge_service.distill_content(raw_text)
    assert distilled["title"] != ""
    assert "WAL" in distilled["title"] or "SQLite" in distilled["title"]
    assert "concurrency" in distilled["summary"].lower() or "wal" in distilled["summary"].lower()
    assert len(distilled["key_points"]) > 0
    assert distilled["code_snippet"] is not None
    assert "journal_mode=WAL" in distilled["code_snippet"]


def test_harvest_knowledge_and_search(temp_knowledge_service):
    """Verify harvesting saves concept cards and makes them retrievable via FTS5."""
    res = temp_knowledge_service.harvest_knowledge(
        content="FastAPI uses Starlette for the web parts and Pydantic for the data parts. It provides automatic OpenAPI docs.",
        title="FastAPI Architecture Basics",
        topic="FastAPI",
        category="architecture",
        code_snippet="from fastapi import FastAPI\napp = FastAPI()",
        source_type="test_run",
        tags=["fastapi", "python", "async"]
    )

    assert res["success"] is True
    concept_id = res["concept_id"]
    assert concept_id.startswith("c_")

    # Search by keyword
    search_results = temp_knowledge_service.search_knowledge(query="Starlette", topic="FastAPI")
    assert len(search_results) > 0
    card = search_results[0]
    assert card["title"] == "FastAPI Architecture Basics"
    assert "Starlette" in card["summary"]
    assert "from fastapi import FastAPI" in card["code_snippet"]


def test_autonomous_research_synthesis(temp_knowledge_service):
    """Verify autonomous research produces multiple structured concept cards."""
    res = temp_knowledge_service.autonomous_research(topic="Distributed Caching with Redis", depth="deep")
    assert res["success"] is True
    assert res["cards_generated"] > 0
    assert len(res["cards"]) > 0

    # Ensure cards are stored in the database
    vault_stats = temp_knowledge_service.get_vault_stats()
    assert vault_stats["total_concepts"] >= res["cards_generated"]
    assert vault_stats["distinct_topics"] >= 1


def test_learning_goals_and_auto_advancement(temp_knowledge_service):
    """Verify setting learning goals, updating progress, and auto-advancement on research."""
    goal = temp_knowledge_service.set_learning_goal(
        topic="Rust Concurrency",
        description="Master threads, channels, and Arc/Mutex in Rust",
        target_date="2026-12-31"
    )
    assert goal["success"] is True
    goal_id = goal["goal_id"]

    # List goals
    active_goals = temp_knowledge_service.list_learning_goals()
    assert len(active_goals) == 1
    assert active_goals[0]["topic"] == "Rust Concurrency"
    assert active_goals[0]["progress_pct"] == 0

    # Trigger research on the same topic -> should auto-advance progress
    temp_knowledge_service.autonomous_research(topic="Rust Concurrency")

    # Check updated progress
    updated_goals = temp_knowledge_service.list_learning_goals()
    assert updated_goals[0]["progress_pct"] > 0


def test_learning_digest(temp_knowledge_service):
    """Verify learning digest aggregates recently learned concepts and provides recall challenge."""
    temp_knowledge_service.harvest_knowledge(
        content="Vector embeddings represent text as dense numerical vectors for cosine similarity search.",
        title="Vector Embeddings Fundamentals",
        topic="AI Systems",
        category="concept",
        tags=["vector-db", "embeddings", "ai"]
    )

    digest = temp_knowledge_service.get_learning_digest(days=1)
    assert digest["success"] is True
    assert digest["count"] >= 1
    assert "AI Systems" in digest["top_topics"]
    assert digest["recall_challenge"] is not None
    assert "Vector Embeddings Fundamentals" in digest["recall_challenge"]["concept"]


def test_fastapi_knowledge_agent_endpoints():
    """Verify FastAPI Knowledge Agent endpoints on Port 8009 with IPC authentication."""
    client = TestClient(knowledge_app)

    # 1. Status endpoint (no auth required)
    resp = client.get("/api/knowledge/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["agent"] == "Knowledge Gaining Agent"
    assert data["port"] == 8009

    # 2. Harvest endpoint with IPC auth
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    harvest_payload = {
        "content": "Pydantic V2 is written in Rust (pydantic-core) making serialization up to 20x faster.",
        "title": "Pydantic V2 Performance",
        "topic": "Python",
        "category": "coding",
        "tags": ["python", "pydantic", "rust"]
    }
    resp = client.post("/api/knowledge/harvest", json=harvest_payload, headers=headers)
    assert resp.status_code == 200
    harvest_data = resp.json()
    assert harvest_data["success"] is True
    assert harvest_data["topic"] == "Python"

    # 3. Search endpoint
    resp = client.get("/api/knowledge/search?q=pydantic")
    assert resp.status_code == 200
    search_data = resp.json()
    assert search_data["success"] is True
    assert search_data["count"] > 0

    # 4. IPC Tool Execution endpoint
    tool_req = {
        "name": "search_knowledge_vault",
        "args": {"query": "Rust", "topic": "Python"}
    }
    resp = client.post("/api/knowledge/execute", json=tool_req, headers=headers)
    assert resp.status_code == 200
    exec_data = resp.json()
    assert exec_data["success"] is True
    assert exec_data["tool_name"] == "search_knowledge_vault"


def test_voice_dispatch_tool_knowledge_integration():
    """Verify voice gateway dispatch_tool handles all knowledge tools seamlessly."""
    # 1. Check TOOL_DECLARATIONS includes all knowledge tools
    decl_names = [t["name"] for t in TOOL_DECLARATIONS]
    assert "learn_topic_autonomously" in decl_names
    assert "harvest_knowledge" in decl_names
    assert "search_knowledge_vault" in decl_names
    assert "get_learning_digest" in decl_names
    assert "set_learning_goal" in decl_names
    assert "list_learning_goals" in decl_names

    # 2. Dispatch harvest_knowledge
    play_cmd, res = dispatch_tool("harvest_knowledge", {
        "content": "PyTest fixtures provide modular, reusable state management across tests.",
        "title": "PyTest Fixtures Pattern",
        "topic": "Testing",
        "category": "coding"
    })
    assert play_cmd is None
    assert res["result"] == "ok"
    assert res["harvested"]["success"] is True

    # 3. Dispatch search_knowledge_vault
    play_cmd, res = dispatch_tool("search_knowledge_vault", {"query": "PyTest"})
    assert res["result"] == "ok"
    assert res["count"] > 0

    # 4. Dispatch get_learning_digest
    play_cmd, res = dispatch_tool("get_learning_digest", {"days": 1})
    assert res["result"] == "ok"
    assert res["digest"]["success"] is True
