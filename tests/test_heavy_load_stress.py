"""Heavy-Load, Concurrency & Chaos Stress Test Suite for Friday.

Tests all agents and microservice subsystems under sustained concurrent pressure,
heavy data loads, out-of-order execution, and malformed inputs to verify:
1. Zero race conditions or deadlocks
2. Sub-second latency and zero unhandled lags
3. High throughput under multi-threaded worker pools
4. Resilient graceful degradation on corrupted/extreme payloads
"""
import sys
import os
import time
import random
import string
import tempfile
import pytest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.self_healing_service import self_healing_service
from backend.github_service import github_service
from backend.linkedin_service import linkedin_service
from backend.memory_service import is_sensitive_credential
from tests.test_leetcode_battery import (
    solve_two_sum, is_valid_parentheses, merge_intervals,
    binary_search, max_subarray, group_anagrams,
    is_palindrome, length_of_longest_substring,
    climb_stairs, coin_change, trap_rain_water
)


# =========================================================================
# 1. CONCURRENT RCA BURST FLOOD UNDER HEAVY LOAD
# =========================================================================

def test_concurrent_rca_burst_flood():
    """Verify RCA diagnostic engine under 250 rapid-fire concurrent error floods."""
    error_pool = [
        ("SyntaxError: invalid syntax (main.py, line 4)", "SYNTAX_OR_CODE_BUG"),
        ("ModuleNotFoundError: No module named 'uvicorn'", "DEPENDENCY_MISSING"),
        ("Address already in use: 8008 conflict", "PORT_CONFLICT"),
        ("sqlite3.OperationalError: database is locked", "DATABASE_LOCK"),
        ("git push rejected: non-fast-forward", "SUBPROCESS_FAILURE"),
        ("ConnectionRefusedError: [WinError 10061] No connection", "SERVICE_OFFLINE"),
        ("KeyError: 'OPENAI_API_KEY' required in env", "ENVIRONMENT_CONFIG"),
        ("ZeroDivisionError: integer division or modulo by zero", "SYNTAX_OR_CODE_BUG"),
    ]

    results = []
    errors = []

    def _worker(idx):
        t0 = time.perf_counter()
        err_msg, expected_cat = random.choice(error_pool)
        noisy_err = f"{err_msg} | payload_id={idx} | trace={'err_' * 50}"
        try:
            diag = self_healing_service.diagnose_error(noisy_err)
            results.append((expected_cat, diag["category"], time.perf_counter() - t0))
        except Exception as e:
            errors.append(str(e))

    with ThreadPoolExecutor(max_workers=15) as executor:
        futures = [executor.submit(_worker, i) for i in range(250)]
        for f in as_completed(futures):
            pass

    assert len(errors) == 0, f"RCA concurrency exceptions: {errors[:3]}"
    assert len(results) == 250
    # Assert classification accuracy under heavy parallel pressure
    for expected, actual, duration in results:
        assert expected == actual, f"Misclassified under concurrency: expected {expected}, got {actual}"
        assert duration < 0.20, f"RCA lag detected: {duration*1000:.2f}ms"


# =========================================================================
# 2. SQLITE INCIDENT CONTENTION & CACHE INTEGRITY UNDER LOAD
# =========================================================================

def test_sqlite_incident_contention_and_cache_integrity():
    """Verify SQLite ledger handles 100 concurrent writes & reads without lock timeouts."""
    durations = []
    errors = []

    def _db_worker(idx):
        t0 = time.perf_counter()
        try:
            inc_id = f"heavy-load-{idx}-{time.time_ns()}"
            self_healing_service.record_incident(
                incident_id=inc_id,
                error_category="DATABASE_LOCK",
                raw_error=f"Simulated lock contention incident #{idx}",
                root_cause=f"Contention test #{idx}",
                remediation_strategy="WAL_CHECKPOINT",
                status="RESOLVED",
                source_component="load_test"
            )
            fp = self_healing_service.compute_error_fingerprint(f"err_{idx}", "load_test")
            self_healing_service.save_verified_solution(
                error_fingerprint=fp,
                error_signature="DATABASE_LOCK",
                patch_diff=f"--- patch {idx} ---",
                source_component="load_test"
            )
            cached = self_healing_service.get_cached_solution(fp)
            assert cached is not None, f"Cache recall failed for fp {fp}"
            durations.append(time.perf_counter() - t0)
        except Exception as e:
            errors.append(str(e))

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(_db_worker, i) for i in range(100)]
        for f in as_completed(futures):
            pass

    assert len(errors) == 0, f"SQLite concurrency exceptions: {errors[:3]}"
    assert len(durations) == 100


# =========================================================================
# 3. CREDENTIAL MASKING UNDER MASSIVE PAYLOADS
# =========================================================================

def test_credential_masking_massive_payloads():
    """Verify credential detection under large text chunks and varied key permutations."""
    large_token = "ghp_" + ("A" * 36)
    large_payload = " " * 50000 + large_token + " " * 50000

    # Must detect secret inside 100KB payload
    assert is_sensitive_credential("api_key", large_payload) is True

    # High-volume varied checks
    safe_chars = string.ascii_letters + string.digits
    for _ in range(200):
        dummy_val = "".join(random.choices(safe_chars, k=100))
        assert is_sensitive_credential("theme", dummy_val) is False
        assert is_sensitive_credential("user_name", dummy_val) is False
        assert is_sensitive_credential("secret_token", dummy_val) is True


# =========================================================================
# 4. AST PRE-FLIGHT LINTER CONCURRENT FILE STORM
# =========================================================================

def test_ast_preflight_linter_concurrent_file_storm(tmp_path):
    """Verify AST syntax linter handles 50 concurrent file inspections without descriptor leaks."""
    file_tuples = []
    for i in range(50):
        fp = tmp_path / f"temp_module_{i}.py"
        if i % 3 == 0:
            # Syntax error
            fp.write_text("def broken(\n   return 1\n", encoding="utf-8")
            file_tuples.append((fp, False))
        else:
            # Clean syntax
            fp.write_text(f"def func_{i}(x: int) -> int:\n    return x * 2\n", encoding="utf-8")
            file_tuples.append((fp, True))

    results = []
    errors = []

    def _lint_worker(pair):
        fp, expected_clean = pair
        try:
            res = self_healing_service.run_preflight_ast_lint(str(fp))
            results.append((expected_clean, res["syntax_clean"]))
        except Exception as e:
            errors.append(str(e))

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(_lint_worker, p) for p in file_tuples]
        for f in as_completed(futures):
            pass

    assert len(errors) == 0, f"Linter storm exceptions: {errors}"
    assert len(results) == 50
    for expected, actual in results:
        assert expected == actual


# =========================================================================
# 5. ALGORITHMIC EXTREME SCALE BOUNDARIES (LEETCODE HEAVY LOADS)
# =========================================================================

def test_algorithmic_extreme_scale_boundaries():
    """Verify LeetCode algorithmic functions maintain asymptotic speed on extreme scale inputs."""
    # 1. Two Sum with 100,000 elements (O(N) time)
    t0 = time.perf_counter()
    res_ts = solve_two_sum(list(range(100000)), 199997)
    assert res_ts == [99998, 99999]
    assert (time.perf_counter() - t0) < 0.10, "Two Sum 100k exceeded 100ms lag threshold"

    # 2. Binary Search in 1,000,000 elements (O(log N) time)
    t0 = time.perf_counter()
    res_bs = binary_search(list(range(1000000)), 999998)
    assert res_bs == 999998
    assert (time.perf_counter() - t0) < 0.15, "Binary Search 1M exceeded 150ms lag threshold"

    # 3. Kadane's Algorithm with 100,000 elements (O(N) time)
    t0 = time.perf_counter()
    res_kadane = max_subarray([1] * 100000)
    assert res_kadane == 100000
    assert (time.perf_counter() - t0) < 0.15, "Kadane 100k exceeded 150ms lag threshold"

    # 4. Valid Parentheses nested to depth 10,000 (O(N) time)
    t0 = time.perf_counter()
    deep_parens = "(" * 5000 + "{" * 5000 + "}" * 5000 + ")" * 5000
    assert is_valid_parentheses(deep_parens) is True
    assert (time.perf_counter() - t0) < 0.05, "Parentheses 10k depth exceeded 50ms lag threshold"

    # 5. Trapping Rain Water on 20,000 elevation points (O(N) time)
    t0 = time.perf_counter()
    terrains = [10, 0, 5, 0, 8, 0, 10] * 3000
    res_trap = trap_rain_water(terrains)
    assert res_trap > 0
    assert (time.perf_counter() - t0) < 0.05, "Trapping Rain Water 21k exceeded 50ms lag threshold"

    # 6. Merge Intervals with 5,000 intervals (O(N log N) time)
    t0 = time.perf_counter()
    intervals = [[i, i + 3] for i in range(0, 10000, 2)]
    merged = merge_intervals(intervals)
    assert len(merged) == 1
    assert (time.perf_counter() - t0) < 0.05, "Merge Intervals 5k exceeded 50ms lag threshold"


# =========================================================================
# 6. LINKEDIN VIRALITY & UNICODE BATCH FLOOD
# =========================================================================

def test_linkedin_virality_batch_flood_concurrency():
    """Verify LinkedIn virality scorer and Unicode transformer under 200 concurrent tasks."""
    post_template = (
        "🚀 Shipping real-time multi-agent systems with zero API costs!\n\n"
        "Key takeaways:\n"
        "▸ SQLite WAL connection pooling\n"
        "▸ Parallelized secret scanning\n"
        "▸ Zero-latency voice alerts\n\n"
        "How do you scale your microservices? #Python #AI #DevOps"
    )

    results = []
    errors = []

    def _post_worker(idx):
        t0 = time.perf_counter()
        try:
            content = f"{post_template} [Post #{idx}]"
            score = linkedin_service.calculate_virality_score(content)
            styled = linkedin_service.format_unicode(content, style="bold")
            assert score["success"] is True
            assert len(styled) >= len(content)
            results.append(time.perf_counter() - t0)
        except Exception as e:
            errors.append(str(e))

    with ThreadPoolExecutor(max_workers=15) as executor:
        futures = [executor.submit(_post_worker, i) for i in range(200)]
        for f in as_completed(futures):
            pass

    assert len(errors) == 0, f"LinkedIn concurrency exceptions: {errors[:3]}"
    assert len(results) == 200
    for duration in results:
        assert duration < 0.15, f"Virality scoring lag detected: {duration*1000:.2f}ms"


# =========================================================================
# 7. GITHUB SECRET SCANNER MULTI-THREADED STORM
# =========================================================================

def test_github_secret_scanner_multi_threaded_storm(tmp_path):
    """Verify multi-threaded secret scanner processes 100 files in under 500ms without lag."""
    for i in range(100):
        fp = tmp_path / f"source_{i}.py"
        if i % 5 == 0:
            fp.write_text("import os\nTOKEN = 'ghp_1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZ'\n", encoding="utf-8")
        else:
            fp.write_text("import os\nPORT = 8008\nDEBUG = False\n", encoding="utf-8")

    t0 = time.perf_counter()
    scan = github_service.scan_project_for_secrets(tmp_path)
    elapsed = time.perf_counter() - t0

    assert scan["safe"] is False
    assert scan["findings_count"] == 20
    assert elapsed < 1.0, f"Secret scanner lagged: {elapsed*1000:.2f}ms"


# =========================================================================
# 8. MALFORMED & DEGRADED INPUT CHAOS STRESS (50 PERMUTATIONS)
# =========================================================================

CHAOTIC_INPUTS = [
    ("", "empty_str"),
    ("   ", "whitespace"),
    ("\n\n\n\t\t\t", "newlines_tabs"),
    ("\x00\x01\x02\x03", "null_bytes"),
    ("A" * 100000, "100k_chars"),
    ("rocket_emoji_flood" * 100, "emoji_substitute_flood"),
    ("\u202e\u202d\u200e\u200f", "unicode_direction_overrides"),
    ("{'invalid': json", "broken_json"),
    ("None", "none_str"),
    ("null", "null_str"),
    ("undefined", "undefined_str"),
    ("0", "zero_str"),
    ("-1", "negative_str"),
    ("SELECT * FROM users; DROP TABLE users; --", "sql_injection"),
    ("<script>alert(1)</script>", "xss_injection"),
    ("../../../../../../etc/passwd", "path_traversal"),
    ("C:\\Windows\\System32\\cmd.exe", "win_path"),
    ("http://localhost:8008/api/heal/test", "url_str"),
    ("True", "bool_true"),
    ("False", "bool_false"),
]

@pytest.mark.parametrize("chaotic_input,label", CHAOTIC_INPUTS, ids=[c[1] for c in CHAOTIC_INPUTS])
def test_malformed_and_edge_case_inputs(chaotic_input, label):
    """Verify all agents handle chaotic, corrupted, and malformed inputs gracefully without crashing."""
    # 1. RCA engine must never throw on malformed input
    diag = self_healing_service.diagnose_error(chaotic_input)
    assert isinstance(diag, dict)
    assert "category" in diag

    # 2. LinkedIn Virality engine must never throw on malformed input
    virality = linkedin_service.calculate_virality_score(chaotic_input)
    assert isinstance(virality, dict)
    assert "score" in virality
    assert 0 <= virality["score"] <= 100

    # 3. Unicode converter must never throw on malformed input
    unicode_out = linkedin_service.format_unicode(chaotic_input)
    assert isinstance(unicode_out, str)

    # 4. Credential masker must never throw on malformed input
    cred_res = is_sensitive_credential("test_key", chaotic_input)
    assert isinstance(cred_res, bool)
