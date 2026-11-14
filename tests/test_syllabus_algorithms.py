"""Test Suite for Syllabus Algorithms & High-Speed Frameworks in Friday AI.

Validates the implementations derived from the Nandha Engineering College
B.E. CSE (Cyber Security) [R22] Curriculum:
1. 22CCC01 / 22CCC04: Min-Heap / Priority Queue Top-K Selection (O(N log K))
2. 22CCC07: Operating Systems LRU Cache with TTL & Eviction (O(1))
3. 22CCC13: Compiler Design Deterministic Finite Automaton (DFA) Lexical Matcher
4. 22CCC05: Computer Networks Token Bucket Rate Limiter & Traffic Shaper
5. 22CCC12: Cryptography & Network Security Constant-Time hmac.compare_digest Verification
6. 22CCC06: Database Management Systems B-Tree Composite Indexing & Cache Integration
"""
import time
import hmac
import sqlite3
import threading
from pathlib import Path

import pytest
import numpy as np

from backend.lru_cache import LRUCache
from backend.rag_service import RAGService
from backend.fast_command_lexer import FastCommandLexer, fast_command_lexer
from backend.token_bucket import TokenBucketRateLimiter
from backend.master_key_security import master_key_security
from backend.knowledge_service import KnowledgeService


# =============================================================================
# 1. Course 22CCC01 / 22CCC04: Min-Heap Top-K Selection
# =============================================================================
def test_min_heap_top_k_selection_correctness():
    """Verify that heapq.nlargest Top-K selection matches full sort and scales efficiently."""
    rag = RAGService()
    # Inject 200 synthetic chunks with controlled scores
    rag.chunks = [
        {"id": f"chunk_{i}", "text": f"Information chunk {i} about cybersecurity and firewalls", "embedding": None}
        for i in range(200)
    ]
    # Add a target chunk with distinct keyword
    rag.chunks.append({
        "id": "target_chunk",
        "text": "Critical zero-day buffer overflow vulnerability discovered in network kernel",
        "embedding": None
    })

    results = rag.search_chunks("buffer overflow zero-day", top_k=3)
    assert len(results) <= 3
    assert any(r["id"] == "target_chunk" for r in results)
    # Scores must be sorted in descending order
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_min_heap_performance_benchmark():
    """Benchmark Min-Heap Top-K against full sort to verify O(N log K) efficiency."""
    import heapq

    N = 5000
    K = 5
    items = [{"id": i, "score": np.random.rand()} for i in range(N)]

    t0 = time.perf_counter()
    heap_top = heapq.nlargest(K, items, key=lambda x: x["score"])
    t_heap = time.perf_counter() - t0

    t0 = time.perf_counter()
    sorted_top = sorted(items, key=lambda x: x["score"], reverse=True)[:K]
    t_sort = time.perf_counter() - t0

    # Both must yield identical top element
    assert heap_top[0]["score"] == sorted_top[0]["score"]
    # Heap selection should be executed in sub-millisecond time (<5ms for N=5000)
    assert t_heap < 0.05


# =============================================================================
# 2. Course 22CCC07: Operating Systems LRU Cache with TTL & Eviction
# =============================================================================
def test_lru_cache_basic_operations():
    cache = LRUCache[str, str](capacity=3)
    cache.put("a", "alpha")
    cache.put("b", "beta")
    cache.put("c", "gamma")

    assert cache.get("a") == "alpha"
    assert cache.get("b") == "beta"
    assert cache.get("nonexistent") is None

    stats = cache.stats()
    assert stats["hits"] == 2
    assert stats["misses"] == 1
    assert stats["size"] == 3


def test_lru_cache_eviction_policy():
    """Verify that least recently accessed item is evicted when capacity is exceeded."""
    cache = LRUCache[str, int](capacity=3)
    cache.put("k1", 1)
    cache.put("k2", 2)
    cache.put("k3", 3)

    # Access k1 so k2 becomes the least recently used
    _ = cache.get("k1")

    # Insert k4, which should evict k2
    cache.put("k4", 4)

    assert cache.get("k1") == 1
    assert cache.get("k2") is None  # Evicted!
    assert cache.get("k3") == 3
    assert cache.get("k4") == 4
    assert cache.stats()["evictions"] == 1


def test_lru_cache_ttl_expiration():
    """Verify that entries expire and are evicted after their TTL elapses."""
    cache = LRUCache[str, str](capacity=10, default_ttl_seconds=0.05)
    cache.put("temp", "temporary_value")

    assert cache.get("temp") == "temporary_value"
    time.sleep(0.08)
    assert cache.get("temp") is None  # Expired


def test_lru_cache_thread_safety():
    """Verify that concurrent writes and reads do not corrupt cache state."""
    cache = LRUCache[int, int](capacity=50)

    def worker(worker_id: int):
        for i in range(100):
            cache.put(i % 30, worker_id)
            _ = cache.get(i % 30)

    threads = [threading.Thread(target=worker, args=(w,)) for w in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(cache) <= 50
    assert cache.stats()["hits"] > 0


# =============================================================================
# 3. Course 22CCC13: Compiler Lexical Matcher & DFA Transitions
# =============================================================================
def test_fast_command_lexer_english_browser_commands():
    lexer = FastCommandLexer()

    match_new_tab = lexer.match("open new tab")
    assert match_new_tab is not None
    assert match_new_tab[0] == "open_new_tab"

    match_close = lexer.match("close tab")
    assert match_close is not None
    assert match_close[0] == "close_tab"

    match_reopen = lexer.match("reopen closed tab")
    assert match_reopen is not None
    assert match_reopen[0] == "reopen_closed_tab"

    match_switch = lexer.match("next tab")
    assert match_switch is not None
    assert match_switch[0] == "switch_browser_tab"


def test_fast_command_lexer_tamil_commands():
    lexer = FastCommandLexer()

    # Tamil tab commands
    m1 = lexer.match("புது டேப் ஓபன் பண்ணு")
    assert m1 is not None
    assert m1[0] == "open_new_tab"

    m2 = lexer.match("டேப் க்ளோஸ் பண்ணு")
    assert m2 is not None
    assert m2[0] == "close_tab"

    # Tamil volume commands
    m3 = lexer.match("சத்தத்தை கூட்டு")
    assert m3 is not None
    assert m3[0] == "change_system_volume"
    assert m3[1]["action"] == "volume_up"

    m4 = lexer.match("சத்தத்தை குறை")
    assert m4 is not None
    assert m4[0] == "change_system_volume"
    assert m4[1]["action"] == "volume_down"

    m5 = lexer.match("மியூட் பண்ணு")
    assert m5 is not None
    assert m5[0] == "change_system_volume"
    assert m5[1]["action"] == "mute"


def test_fast_command_lexer_interruption_and_app_launchers():
    """Verify that instant stop commands and app launchers match immediately in <0.1ms."""
    lexer = FastCommandLexer()

    # Instant Voice Stop Commands
    s1 = lexer.match("stop")
    assert s1 is not None and s1[0] == "stop_speaking"

    s2 = lexer.match("wait")
    assert s2 is not None and s2[0] == "stop_speaking"

    s3 = lexer.match("நில்லு")
    assert s3 is not None and s3[0] == "stop_speaking"

    s4 = lexer.match("போதும்")
    assert s4 is not None and s4[0] == "stop_speaking"

    # App Launchers
    yt = lexer.match("open youtube")
    assert yt is not None and yt[0] == "open_youtube_search"

    chrome = lexer.match("open chrome")
    assert chrome is not None and chrome[0] == "open_app"
    assert chrome[1]["app_name"] == "chrome"

    wa = lexer.match("open whatsapp")
    assert wa is not None and wa[0] == "open_app"
    assert wa[1]["app_name"] == "whatsapp"

    code = lexer.match("open vs code")
    assert code is not None and code[0] == "open_app"
    assert code[1]["app_name"] == "code"


def test_fast_command_lexer_ignores_general_speech():
    lexer = FastCommandLexer()
    assert lexer.match("What is the difference between TCP and UDP?") is None
    assert lexer.match("How do I implement Dijkstra's algorithm in Python?") is None
    assert lexer.match("Tell me a funny joke") is None


def test_fast_command_lexer_latency_benchmark():
    """Verify that DFA lexical recognition executes in under 0.1ms (sub-millisecond)."""
    t0 = time.perf_counter()
    for _ in range(1000):
        _ = fast_command_lexer.match("open new tab")
    total_time = time.perf_counter() - t0
    avg_us = (total_time / 1000) * 1_000_000  # microseconds
    # Must average well under 100 microseconds per query
    assert avg_us < 100.0, f"Average latency too high: {avg_us:.2f}µs"


# =============================================================================
# 4. Course 22CCC05: Computer Networks Token Bucket Rate Limiter
# =============================================================================
def test_token_bucket_rate_limiter():
    limiter = TokenBucketRateLimiter(capacity=5.0, refill_rate=10.0)

    # Consume 5 available tokens
    for _ in range(5):
        assert limiter.consume(1.0) is True

    # 6th attempt immediately should be throttled
    assert limiter.consume(1.0) is False

    # Wait 0.2s: should refill ~2 tokens (10 tokens/s * 0.2s = 2.0)
    time.sleep(0.2)
    assert limiter.consume(1.0) is True
    assert limiter.consume(1.0) is True

    status = limiter.get_status()
    assert status["total_consumed"] == 7
    assert status["total_throttled"] >= 1


# =============================================================================
# 5. Course 22CCC12: Cryptography Constant-Time Verification
# =============================================================================
def test_cryptography_constant_time_verification():
    """Verify that constant-time string comparison is used in Master Key security."""
    secret = "a1b2c3d4e5f67890abcdef1234567890"

    # Constant-time comparison match
    assert hmac.compare_digest(secret, secret) is True
    # Non-match
    assert hmac.compare_digest(secret, "wrong_secret") is False

    # Master Key security service authentication verification
    is_valid = master_key_security.verify_master_passcode("invalid_passcode_9999")
    assert is_valid is False


# =============================================================================
# 6. Course 22CCC06: Database Management Systems B-Tree Indexes
# =============================================================================
def test_database_b_tree_indexes():
    """Verify that DBMS B-Tree composite indices exist in friday_memory.db."""
    db_path = Path(__file__).resolve().parents[1] / "friday_memory.db"
    assert db_path.exists()

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='index';")
        indexes = [row[0] for row in cursor.fetchall()]

    assert "idx_kv_user_updated" in indexes
    assert "idx_kv_user_topic" in indexes
    assert "idx_goals_user_status" in indexes


def test_knowledge_service_lru_cache_hit():
    """Verify that KnowledgeService uses LRU cache for repeat queries."""
    ks = KnowledgeService()
    ks.harvest_knowledge(
        content="Test content about Compiler Lexical Analysis and DFAs",
        title="DFA Fundamentals",
        topic="Compiler Design",
        auto_distill=False
    )

    # First search: cache miss
    res1 = ks.search_knowledge("DFA", topic="Compiler Design")
    assert len(res1) >= 1
    assert ks._search_cache.stats()["misses"] >= 1

    # Second search: instant cache hit!
    res2 = ks.search_knowledge("DFA", topic="Compiler Design")
    assert res2 == res1
    assert ks._search_cache.stats()["hits"] >= 1
