"""Friday Autonomous Knowledge Gaining & Continuous Learning Service.

Powers autonomous knowledge harvesting, intelligent concept distillation,
structured topic storage (Knowledge Vault), autonomous curiosity research,
and learning goal tracking for the Friday Multi-Agent Cluster.
"""
import os
import re
import sys
import json
import uuid
import logging
import sqlite3
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

from backend.lru_cache import LRUCache

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

# Optional GenAI Client
try:
    from google import genai
    gemini_client = genai.Client()
except Exception:
    gemini_client = None

# Optional Internal Bridges
try:
    from backend.rag_service import rag_service
except Exception:
    rag_service = None

try:
    from backend.memory_service import memory
except Exception:
    memory = None

try:
    from backend.search_service import search_web
except Exception:
    def search_web(q):
        return f"Web search mock for: {q}"

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("knowledge-service")

DEFAULT_DB_FILE = PROJECT_ROOT / "friday_memory.db"


class KnowledgeService:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DEFAULT_DB_FILE
        # Course 22CCC07: Operating Systems LRU Cache for fast repeat knowledge lookups
        self._search_cache: LRUCache[str, List[Dict[str, Any]]] = LRUCache(capacity=128, default_ttl_seconds=300.0)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self):
        """Initialize Knowledge Vault, Full-Text Search, and Learning Goals tables."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()

                # 1. Main Knowledge Vault Table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS knowledge_vault (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        concept_id TEXT UNIQUE NOT NULL,
                        user_id TEXT DEFAULT 'usr_master',
                        title TEXT NOT NULL,
                        topic TEXT NOT NULL,
                        category TEXT DEFAULT 'general',
                        summary TEXT NOT NULL,
                        key_points TEXT,
                        code_snippet TEXT,
                        source_type TEXT DEFAULT 'manual',
                        source_reference TEXT,
                        confidence_score REAL DEFAULT 1.0,
                        tags TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # 2. Virtual FTS5 Table for fast semantic keyword search
                cursor.execute("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_vault_fts USING fts5(
                        concept_id,
                        title,
                        topic,
                        summary,
                        tags,
                        content='knowledge_vault',
                        content_rowid='id'
                    );
                """)

                # 3. Triggers to keep FTS in sync
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS knowledge_vault_ai AFTER INSERT ON knowledge_vault BEGIN
                        INSERT INTO knowledge_vault_fts(rowid, concept_id, title, topic, summary, tags)
                        VALUES (new.id, new.concept_id, new.title, new.topic, new.summary, new.tags);
                    END;
                """)
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS knowledge_vault_ad AFTER DELETE ON knowledge_vault BEGIN
                        INSERT INTO knowledge_vault_fts(knowledge_vault_fts, rowid, concept_id, title, topic, summary, tags)
                        VALUES('delete', old.id, old.concept_id, old.title, old.topic, old.summary, old.tags);
                    END;
                """)
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS knowledge_vault_au AFTER UPDATE ON knowledge_vault BEGIN
                        INSERT INTO knowledge_vault_fts(knowledge_vault_fts, rowid, concept_id, title, topic, summary, tags)
                        VALUES('delete', old.id, old.concept_id, old.title, old.topic, old.summary, old.tags);
                        INSERT INTO knowledge_vault_fts(rowid, concept_id, title, topic, summary, tags)
                        VALUES (new.id, new.concept_id, new.title, new.topic, new.summary, new.tags);
                    END;
                """)

                # 4. Learning Goals Table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS learning_goals (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        goal_id TEXT UNIQUE NOT NULL,
                        user_id TEXT DEFAULT 'usr_master',
                        topic TEXT NOT NULL,
                        description TEXT,
                        target_date TEXT,
                        status TEXT DEFAULT 'active',
                        progress_pct INTEGER DEFAULT 0,
                        milestones TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # 5. Course 22CCC06: DBMS B-Tree Indexes for sub-millisecond range and topic lookups
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_kv_user_updated ON knowledge_vault(user_id, updated_at DESC);")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_kv_user_topic ON knowledge_vault(user_id, topic);")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_goals_user_status ON learning_goals(user_id, status);")

                conn.commit()
                log.info("Knowledge Vault & Learning Goals database tables initialized successfully.")
        except Exception as e:
            log.error("Failed to initialize knowledge tables: %s", e)

    # -------------------------------------------------------------------------
    # Distillation Engine
    # -------------------------------------------------------------------------
    def distill_content(self, raw_text: str, user_hints: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Distill raw, unstructured content into a structured knowledge card using LLM or heuristic fallback."""
        clean_text = (raw_text or "").strip()
        hints = user_hints or {}

        if not clean_text:
            return {
                "title": hints.get("title", "Untitled Note"),
                "topic": hints.get("topic", "General"),
                "category": hints.get("category", "general"),
                "summary": "Empty content provided.",
                "key_points": [],
                "code_snippet": None,
                "tags": []
            }

        # Try LLM distillation if Gemini client is active
        if gemini_client:
            prompt = f"""You are Friday AI's Knowledge Distillation Engine.
Analyze the following raw technical text, user note, or code snippet and distill it into a structured knowledge card.

User Hints:
- Title hint: {hints.get('title', 'None')}
- Topic hint: {hints.get('topic', 'None')}
- Category hint: {hints.get('category', 'None')}

Raw Content:
\"\"\"
{clean_text[:6000]}
\"\"\"

Respond with STRICT JSON format:
{{
  "title": "A crisp, professional 3-7 word title",
  "topic": "High-level domain (e.g. Python, System Design, FastAPI, AI Agents, Devops, Career)",
  "category": "One of: coding, architecture, concept, debugging, interview, tool",
  "summary": "A 2-3 sentence clear, high-density explanation of the concept or learning",
  "key_points": [
    "Key takeaway or rule of thumb 1",
    "Key takeaway or rule of thumb 2",
    "Key takeaway or rule of thumb 3"
  ],
  "code_snippet": "Extracted code pattern or formula, or null if none",
  "tags": ["tag1", "tag2", "tag3"]
}}
"""
            models_to_try = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-flash-latest"]
            for m in models_to_try:
                try:
                    resp = gemini_client.models.generate_content(
                        model=m,
                        contents=prompt,
                        config={"response_mime_type": "application/json"}
                    )
                    if resp and resp.text:
                        parsed = json.loads(resp.text.strip())
                        return {
                            "title": parsed.get("title") or hints.get("title", "Technical Concept"),
                            "topic": parsed.get("topic") or hints.get("topic", "General"),
                            "category": parsed.get("category") or hints.get("category", "concept"),
                            "summary": parsed.get("summary") or clean_text[:200],
                            "key_points": parsed.get("key_points", []),
                            "code_snippet": parsed.get("code_snippet") or hints.get("code_snippet"),
                            "tags": parsed.get("tags", [])
                        }
                except Exception as ex:
                    log.warning("Gemini distillation error on model %s: %s", m, ex)

        # Heuristic fallback if LLM is unavailable
        lines = [ln.strip() for ln in clean_text.splitlines() if ln.strip()]
        first_line = lines[0] if lines else "Distilled Insight"
        first_line = re.sub(r"^[#\*\-\s]+", "", first_line)[:60]

        code_match = re.search(r"```(?:\w+)?\n([\s\S]+?)```", clean_text)
        code_snip = code_match.group(1).strip() if code_match else None

        return {
            "title": hints.get("title") or first_line,
            "topic": hints.get("topic", "General"),
            "category": hints.get("category", "coding" if code_snip else "concept"),
            "summary": clean_text[:250] + ("..." if len(clean_text) > 250 else ""),
            "key_points": [ln[:120] for ln in lines[1:4]],
            "code_snippet": hints.get("code_snippet") or code_snip,
            "tags": hints.get("tags") or ["distilled", "auto-harvested"]
        }

    # -------------------------------------------------------------------------
    # Knowledge Harvesting & Storage
    # -------------------------------------------------------------------------
    def harvest_knowledge(
        self,
        content: str,
        title: Optional[str] = None,
        topic: Optional[str] = None,
        category: Optional[str] = "general",
        code_snippet: Optional[str] = None,
        source_type: str = "manual",
        source_reference: str = "",
        tags: Optional[List[str]] = None,
        user_id: str = "usr_master",
        auto_distill: bool = True
    ) -> Dict[str, Any]:
        """Harvest and distill raw content into the permanent Knowledge Vault."""
        clean_content = (content or "").strip()
        if not clean_content and not code_snippet:
            return {"success": False, "error": "Content cannot be empty."}

        hints = {
            "title": title,
            "topic": topic,
            "category": category,
            "code_snippet": code_snippet,
            "tags": tags or []
        }

        if auto_distill and (not title or not topic or len(clean_content) > 80):
            distilled = self.distill_content(clean_content, user_hints=hints)
            c_title = title or distilled["title"]
            c_topic = topic or distilled["topic"]
            c_cat = category if (category and category != "general") else (distilled["category"] or "general")
            c_summary = distilled["summary"]
            c_points = distilled["key_points"]
            c_code = code_snippet or distilled["code_snippet"]
            c_tags = tags or distilled["tags"]
        else:
            c_title = title or clean_content[:50]
            c_topic = topic or "General"
            c_cat = category or "general"
            c_summary = clean_content
            c_points = []
            c_code = code_snippet
            c_tags = tags or []

        concept_id = f"c_{uuid.uuid4().hex[:10]}"

        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO knowledge_vault (
                        concept_id, user_id, title, topic, category,
                        summary, key_points, code_snippet, source_type,
                        source_reference, confidence_score, tags
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    concept_id,
                    user_id,
                    c_title,
                    c_topic,
                    c_cat,
                    c_summary,
                    json.dumps(c_points),
                    c_code,
                    source_type,
                    source_reference,
                    1.0,
                    json.dumps(c_tags)
                ))
                conn.commit()

            # Bridge 1: Sync into RAG vector store for instant semantic search
            if rag_service and hasattr(rag_service, "chunks"):
                rag_chunk_text = f"Title: {c_title}\nTopic: {c_topic}\nSummary: {c_summary}\n"
                if c_points:
                    rag_chunk_text += "Key Points:\n" + "\n".join(f"- {p}" for p in c_points) + "\n"
                if c_code:
                    rag_chunk_text += f"Code Pattern:\n{c_code}\n"

                try:
                    embedding = rag_service.compute_embedding_vector(rag_chunk_text) if hasattr(rag_service, "compute_embedding_vector") else None
                    rag_service.chunks.append({
                        "id": f"knowledge_{concept_id}",
                        "source": f"vault://{concept_id}",
                        "filename": f"{c_topic}_{c_title[:20]}.md",
                        "index": 0,
                        "text": rag_chunk_text,
                        "embedding": embedding
                    })
                    rag_service.save_store()
                except Exception as r_err:
                    log.warning("Could not sync knowledge card into RAG: %s", r_err)

            # Bridge 2: Record in Entity Knowledge Graph
            if memory and hasattr(memory, "add_entity_relation"):
                try:
                    memory.add_entity_relation(
                        source=user_id,
                        relation="mastering",
                        target=c_topic,
                        context=f"Harvested concept: {c_title}"
                    )
                    memory.add_entity_relation(
                        source=c_title,
                        relation="belongs_to",
                        target=c_topic,
                        context=c_summary[:100]
                    )
                except Exception as m_err:
                    log.warning("Could not sync entity relation: %s", m_err)

            log.info("Knowledge harvested: '%s' under topic '%s' (%s)", c_title, c_topic, concept_id)
            self._search_cache.clear()
            return {
                "success": True,
                "concept_id": concept_id,
                "title": c_title,
                "topic": c_topic,
                "category": c_cat,
                "summary": c_summary,
                "key_points": c_points,
                "code_snippet": c_code,
                "tags": c_tags,
                "message": f"Successfully learned and vaulted '{c_title}' under {c_topic}."
            }
        except Exception as e:
            log.error("Failed to harvest knowledge: %s", e)
            return {"success": False, "error": str(e)}

    def ingest_vault_document(
        self,
        file_id: str,
        topic: Optional[str] = None,
        user_id: str = "usr_master"
    ) -> Dict[str, Any]:
        """Extract text from an encrypted Vault document/PDF and harvest into Knowledge Cards."""
        from backend.vault_service import vault_service
        f = vault_service.get_file(file_id, decrypt=True)
        if not f:
            return {"success": False, "error": f"Vault file {file_id} not found"}

        filename = f.get("original_name", "document")
        snippet = f.get("text_snippet", "")
        if not snippet:
            return {"success": False, "error": f"No extractable text found in '{filename}'"}

        inferred_topic = topic or Path(filename).stem.replace("_", " ").title()
        return self.harvest_knowledge(
            content=snippet,
            title=f"Notes from {filename}",
            topic=inferred_topic,
            category="document_vault",
            source_type=f"vault_file:{file_id}",
            source_reference=f"/api/vault/files/{file_id}",
            user_id=user_id,
            tags=["vault_document", f.get("file_type", "document")]
        )

    # -------------------------------------------------------------------------
    # Autonomous Curiosity Research Engine
    # -------------------------------------------------------------------------
    def autonomous_research(
        self,
        topic: str,
        depth: str = "deep",
        user_id: str = "usr_master"
    ) -> Dict[str, Any]:
        """Perform autonomous background web/technical research and distill multiple concept cards into the vault."""
        clean_topic = (topic or "").strip()
        if not clean_topic:
            return {"success": False, "error": "Topic cannot be empty."}

        log.info("Commencing autonomous research on: '%s' (depth: %s)", clean_topic, depth)

        # 1. Gather Live Web Intelligence
        search_query = f"{clean_topic} architecture best practices tutorial guide"
        web_context = ""
        try:
            web_context = search_web(search_query)
        except Exception as e:
            web_context = f"Web search returned: {e}"

        # 2. Synthesize with Gemini
        cards = []
        if gemini_client:
            prompt = f"""You are Friday AI's Autonomous Curiosity & Deep Research Engine.
Perform an in-depth technical analysis on the topic '{clean_topic}' based on the provided search context and your authoritative knowledge.

Synthesize exactly 3 distinct, high-value, practical concept cards covering:
1. Core Architectural Concepts & How It Works
2. Practical Implementation Pattern / Code Example
3. Common Gotchas, Production Pitfalls & Best Practices

Search Context:
\"\"\"
{web_context[:4000]}
\"\"\"

Respond with a JSON object:
{{
  "topic": "{clean_topic}",
  "cards": [
    {{
      "title": "Clear Concept Title",
      "category": "architecture" or "coding" or "debugging",
      "summary": "Concise 2-3 sentence core explanation",
      "key_points": ["Point 1", "Point 2", "Point 3"],
      "code_snippet": "Relevant code snippet or architectural diagram pattern, or null",
      "tags": ["tag1", "tag2"]
    }}
  ]
}}
"""
            models_to_try = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-flash-latest"]
            for m in models_to_try:
                try:
                    resp = gemini_client.models.generate_content(
                        model=m,
                        contents=prompt,
                        config={"response_mime_type": "application/json"}
                    )
                    if resp and resp.text:
                        parsed = json.loads(resp.text.strip())
                        cards = parsed.get("cards", [])
                        if cards:
                            break
                except Exception as ex:
                    log.warning("Research synthesis error on model %s: %s", m, ex)

        # Fallback card if LLM is unavailable
        if not cards:
            cards = [{
                "title": f"Fundamentals of {clean_topic}",
                "category": "concept",
                "summary": f"Initial research exploration and overview notes for {clean_topic}.",
                "key_points": [
                    f"Core technology stack for {clean_topic}",
                    "Implementation requirements and dependencies",
                    "Evaluation and testing criteria"
                ],
                "code_snippet": None,
                "tags": [clean_topic.lower().replace(" ", "-"), "research", "auto-generated"]
            }]

        saved_cards = []
        for card in cards:
            res = self.harvest_knowledge(
                content=card.get("summary", ""),
                title=card.get("title"),
                topic=clean_topic,
                category=card.get("category", "general"),
                code_snippet=card.get("code_snippet"),
                source_type="autonomous_research",
                source_reference=f"web://research/{clean_topic.lower().replace(' ', '_')}",
                tags=card.get("tags", []),
                user_id=user_id,
                auto_distill=False
            )
            if res.get("success"):
                saved_cards.append({
                    "concept_id": res.get("concept_id"),
                    "title": res.get("title"),
                    "summary": res.get("summary")
                })

        # Update learning goals progress if there's a goal for this topic
        self._check_and_update_goal_progress(clean_topic, user_id=user_id)

        return {
            "success": True,
            "topic": clean_topic,
            "cards_generated": len(saved_cards),
            "cards": saved_cards,
            "message": f"Autonomous research completed for '{clean_topic}'. Ingested {len(saved_cards)} high-yield concept cards into your Knowledge Vault."
        }

    # -------------------------------------------------------------------------
    # Knowledge Retrieval & Search
    # -------------------------------------------------------------------------
    def search_knowledge(
        self,
        query: str,
        topic: Optional[str] = None,
        user_id: str = "usr_master",
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search the Knowledge Vault using Full-Text Search (FTS5) with fuzzy LIKE fallback."""
        q_clean = (query or "").strip()
        cache_key = f"{user_id}::{topic or '*'}::{q_clean}::{limit}"
        cached = self._search_cache.get(cache_key)
        if cached is not None:
            return cached

        results = []

        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()

                # 1. Attempt FTS5 Search
                if q_clean:
                    # Sanitize for FTS5 syntax
                    sanitized = re.sub(r"[^\w\s]", "", q_clean).strip()
                    if sanitized:
                        fts_query = f"{sanitized}*"
                        try:
                            cursor.execute("""
                                SELECT v.id, v.concept_id, v.title, v.topic, v.category,
                                       v.summary, v.key_points, v.code_snippet, v.tags, v.created_at
                                FROM knowledge_vault_fts f
                                JOIN knowledge_vault v ON f.rowid = v.id
                                WHERE knowledge_vault_fts MATCH ? AND v.user_id = ?
                                ORDER BY rank LIMIT ?
                            """, (fts_query, user_id, limit))
                            rows = cursor.fetchall()
                            for r in rows:
                                results.append(self._format_card_row(r))
                        except Exception as fts_err:
                            log.warning("FTS search fallback to LIKE: %s", fts_err)

                # 2. Fallback to LIKE if FTS returned nothing or query is empty/topic-filtered
                if not results:
                    params = [user_id]
                    sql = """
                        SELECT id, concept_id, title, topic, category,
                               summary, key_points, code_snippet, tags, created_at
                        FROM knowledge_vault
                        WHERE user_id = ?
                    """
                    if topic:
                        sql += " AND topic LIKE ?"
                        params.append(f"%{topic}%")
                    if q_clean:
                        sql += " AND (title LIKE ? OR summary LIKE ? OR tags LIKE ?)"
                        params.extend([f"%{q_clean}%", f"%{q_clean}%", f"%{q_clean}%"])

                    sql += " ORDER BY updated_at DESC LIMIT ?"
                    params.append(limit)

                    cursor.execute(sql, tuple(params))
                    rows = cursor.fetchall()
                    for r in rows:
                        results.append(self._format_card_row(r))

            self._search_cache.put(cache_key, results)
            return results
        except Exception as e:
            log.error("Knowledge search failed: %s", e)
            return []

    def _format_card_row(self, r: tuple) -> Dict[str, Any]:
        """Convert a database row into a structured concept card dict."""
        try:
            pts = json.loads(r[6]) if r[6] else []
        except Exception:
            pts = []
        try:
            tgs = json.loads(r[8]) if r[8] else []
        except Exception:
            tgs = []

        return {
            "id": r[0],
            "concept_id": r[1],
            "title": r[2],
            "topic": r[3],
            "category": r[4],
            "summary": r[5],
            "key_points": pts,
            "code_snippet": r[7],
            "tags": tgs,
            "created_at": r[9]
        }

    # -------------------------------------------------------------------------
    # Learning Digest & Flashcards
    # -------------------------------------------------------------------------
    def get_learning_digest(self, user_id: str = "usr_master", days: int = 7) -> Dict[str, Any]:
        """Generate an executive learning digest of recently harvested knowledge and an active recall challenge."""
        since_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        cards = []

        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, concept_id, title, topic, category,
                           summary, key_points, code_snippet, tags, created_at
                    FROM knowledge_vault
                    WHERE user_id = ? AND created_at >= ?
                    ORDER BY created_at DESC LIMIT 20
                """, (user_id, since_date))
                rows = cursor.fetchall()
                cards = [self._format_card_row(r) for r in rows]

            if not cards:
                return {
                    "success": True,
                    "count": 0,
                    "summary": f"No new concepts harvested in the last {days} days. Give Friday a topic to research or save your technical notes!",
                    "topics": [],
                    "cards": [],
                    "recall_challenge": None
                }

            # Group topics
            topic_counts: Dict[str, int] = {}
            for c in cards:
                top = c.get("topic", "General")
                topic_counts[top] = topic_counts.get(top, 0) + 1

            # Build recall challenge using one random card
            import random
            test_card = random.choice(cards)
            recall_challenge = {
                "concept": test_card.get("title"),
                "topic": test_card.get("topic"),
                "question": f"What are the core advantages or trade-offs of {test_card.get('title')}?",
                "reference_answer": test_card.get("summary")
            }

            return {
                "success": True,
                "count": len(cards),
                "timeframe_days": days,
                "top_topics": topic_counts,
                "recent_cards": [{"title": c["title"], "topic": c["topic"], "summary": c["summary"][:100]} for c in cards[:5]],
                "recall_challenge": recall_challenge,
                "message": f"Over the past {days} days, Friday gained {len(cards)} knowledge cards across: {', '.join(topic_counts.keys())}."
            }
        except Exception as e:
            log.error("Failed to build learning digest: %s", e)
            return {"success": False, "error": str(e)}

    # -------------------------------------------------------------------------
    # Learning Goals Tracker
    # -------------------------------------------------------------------------
    def set_learning_goal(
        self,
        topic: str,
        description: str = "",
        target_date: str = "",
        milestones: Optional[List[str]] = None,
        user_id: str = "usr_master"
    ) -> Dict[str, Any]:
        """Establish or update a personal technical learning goal."""
        t_clean = (topic or "").strip()
        if not t_clean:
            return {"success": False, "error": "Topic cannot be empty."}

        goal_id = f"g_{uuid.uuid4().hex[:8]}"
        m_list = milestones or ["Master core syntax", "Build a working prototype", "Perform system benchmark"]

        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO learning_goals (
                        goal_id, user_id, topic, description, target_date,
                        status, progress_pct, milestones
                    ) VALUES (?, ?, ?, ?, ?, 'active', 0, ?)
                """, (
                    goal_id,
                    user_id,
                    t_clean,
                    description,
                    target_date,
                    json.dumps(m_list)
                ))
                conn.commit()

            log.info("Learning goal set: '%s' (%s)", t_clean, goal_id)
            return {
                "success": True,
                "goal_id": goal_id,
                "topic": t_clean,
                "description": description,
                "target_date": target_date,
                "milestones": m_list,
                "message": f"Learning goal '{t_clean}' registered. Friday will track your progress and research insights."
            }
        except Exception as e:
            log.error("Failed to set learning goal: %s", e)
            return {"success": False, "error": str(e)}

    def update_goal_progress(
        self,
        goal_id: str,
        progress_pct: int,
        status: Optional[str] = None,
        user_id: str = "usr_master"
    ) -> Dict[str, Any]:
        """Update percentage and completion status for a learning goal."""
        pct = max(0, min(100, int(progress_pct)))
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if status:
                    cursor.execute("""
                        UPDATE learning_goals
                        SET progress_pct = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE goal_id = ? AND user_id = ?
                    """, (pct, status, goal_id, user_id))
                else:
                    new_status = "completed" if pct >= 100 else "active"
                    cursor.execute("""
                        UPDATE learning_goals
                        SET progress_pct = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE goal_id = ? AND user_id = ?
                    """, (pct, new_status, goal_id, user_id))
                conn.commit()
            return {"success": True, "goal_id": goal_id, "progress_pct": pct}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_learning_goals(
        self,
        user_id: str = "usr_master",
        status: Optional[str] = "active"
    ) -> List[Dict[str, Any]]:
        """List personal learning goals and their completion progress."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                if status and status != "all":
                    cursor.execute("""
                        SELECT goal_id, topic, description, target_date, status, progress_pct, milestones, created_at
                        FROM learning_goals
                        WHERE user_id = ? AND status = ?
                        ORDER BY updated_at DESC
                    """, (user_id, status))
                else:
                    cursor.execute("""
                        SELECT goal_id, topic, description, target_date, status, progress_pct, milestones, created_at
                        FROM learning_goals
                        WHERE user_id = ?
                        ORDER BY updated_at DESC
                    """, (user_id,))
                rows = cursor.fetchall()

                goals = []
                for r in rows:
                    try:
                        ms = json.loads(r[6]) if r[6] else []
                    except Exception:
                        ms = []
                    goals.append({
                        "goal_id": r[0],
                        "topic": r[1],
                        "description": r[2],
                        "target_date": r[3],
                        "status": r[4],
                        "progress_pct": r[5],
                        "milestones": ms,
                        "created_at": r[7]
                    })
                return goals
        except Exception as e:
            log.error("Failed to list learning goals: %s", e)
            return []

    def _check_and_update_goal_progress(self, topic: str, user_id: str = "usr_master"):
        """Automatically advance goal progress when new cards are researched on a target topic."""
        try:
            goals = self.list_learning_goals(user_id=user_id, status="active")
            for g in goals:
                if g["topic"].lower() in topic.lower() or topic.lower() in g["topic"].lower():
                    new_pct = min(100, g["progress_pct"] + 25)
                    self.update_goal_progress(g["goal_id"], new_pct, user_id=user_id)
                    log.info("Advanced learning goal '%s' to %d%%", g["topic"], new_pct)
        except Exception as e:
            log.warning("Goal progress update error: %s", e)

    def get_vault_stats(self, user_id: str = "usr_master") -> Dict[str, Any]:
        """Get aggregate counts and statistics for the Knowledge Vault."""
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM knowledge_vault WHERE user_id = ?", (user_id,))
                total_cards = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(DISTINCT topic) FROM knowledge_vault WHERE user_id = ?", (user_id,))
                total_topics = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM learning_goals WHERE user_id = ? AND status = 'active'", (user_id,))
                active_goals = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT topic, COUNT(*) as cnt 
                    FROM knowledge_vault 
                    WHERE user_id = ? 
                    GROUP BY topic 
                    ORDER BY cnt DESC LIMIT 5
                """, (user_id,))
                top_topics = {r[0]: r[1] for r in cursor.fetchall()}

            return {
                "success": True,
                "total_concepts": total_cards,
                "distinct_topics": total_topics,
                "active_goals": active_goals,
                "top_topics": top_topics
            }
        except Exception as e:
            return {"success": False, "error": str(e), "total_concepts": 0}


# Singleton instance
knowledge_service = KnowledgeService()
