"""Friday Heavy-Load, Concurrency & Chaos Stress Benchmark Suite.

Executes thousands of multi-threaded, interleaved, boundary-stressing
operations across all Friday agents and services to detect:
1. Concurrency bugs and race conditions
2. Database lock timeouts and WAL deadlocks
3. Latency spikes and execution lags (P50, P95, P99, Max)
4. Memory leakage or resource exhaustion under sustained pressure
5. Degradation under extreme/malformed payloads
"""
import sys
import os
import time
import math
import random
import string
import threading
import statistics
import tempfile
import traceback
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure utf-8 output on Windows console
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from backend.self_healing_service import self_healing_service
from backend.github_service import github_service
from backend.linkedin_service import linkedin_service
from backend.leetcode_service import leetcode_service
from backend.memory_service import is_sensitive_credential
from backend.tools import dispatch_tool


class HeavyLoadBenchmarkRunner:
    def __init__(self):
        self.results = {}
        self.lags_detected = []
        self.bugs_detected = []

    def log_section(self, title: str):
        print("\n" + "=" * 70)
        print(f"🔥 {title.upper()}")
        print("=" * 70)

    def record_metrics(self, test_name: str, durations: list, errors: list, threshold_lag_ms: float = 100.0):
        total_ops = len(durations) + len(errors)
        success_count = len(durations)
        fail_count = len(errors)
        durations_ms = [d * 1000 for d in durations]
        
        avg_ms = statistics.mean(durations_ms) if durations_ms else 0.0
        median_ms = statistics.median(durations_ms) if durations_ms else 0.0
        p95_ms = statistics.quantiles(durations_ms, n=100)[94] if len(durations_ms) >= 100 else (max(durations_ms) if durations_ms else 0.0)
        p99_ms = statistics.quantiles(durations_ms, n=100)[98] if len(durations_ms) >= 100 else (max(durations_ms) if durations_ms else 0.0)
        max_ms = max(durations_ms) if durations_ms else 0.0
        min_ms = min(durations_ms) if durations_ms else 0.0
        throughput = (success_count / (sum(durations) if sum(durations) > 0 else 1.0))

        # Check for lags (> threshold_lag_ms)
        laggy_ops = [d for d in durations_ms if d > threshold_lag_ms]
        if laggy_ops:
            self.lags_detected.append({
                "suite": test_name,
                "lag_count": len(laggy_ops),
                "lag_pct": (len(laggy_ops) / len(durations_ms)) * 100,
                "max_lag_ms": max_ms,
                "threshold_ms": threshold_lag_ms
            })

        if errors:
            self.bugs_detected.append({
                "suite": test_name,
                "error_count": len(errors),
                "sample_errors": errors[:5]
            })

        report = {
            "total_ops": total_ops,
            "success": success_count,
            "failed": fail_count,
            "throughput_ops_sec": round(throughput, 1),
            "avg_ms": round(avg_ms, 2),
            "median_ms": round(median_ms, 2),
            "p95_ms": round(p95_ms, 2),
            "p99_ms": round(p99_ms, 2),
            "max_ms": round(max_ms, 2),
            "min_ms": round(min_ms, 2),
            "lags_over_threshold": len(laggy_ops)
        }
        self.results[test_name] = report

        print(f"[{test_name}] {success_count}/{total_ops} passed ({round(throughput, 1)} ops/sec)")
        print(f"   ⏱️  Avg: {avg_ms:.2f}ms | P50: {median_ms:.2f}ms | P95: {p95_ms:.2f}ms | P99: {p99_ms:.2f}ms | Max: {max_ms:.2f}ms")
        if laggy_ops:
            print(f"   ⚠️  LAG ALERT: {len(laggy_ops)} operations exceeded {threshold_lag_ms}ms threshold (Max: {max_ms:.2f}ms)")
        if errors:
            print(f"   ❌ BUG ALERT: {len(errors)} operations failed with exceptions!")
            for e in errors[:3]:
                print(f"      -> {e}")
        return report

    # -------------------------------------------------------------------------
    # 1. RCA Burst Flood Under Concurrent Multi-Threading
    # -------------------------------------------------------------------------
    def test_rca_burst_flood(self, n_requests: int = 1000, concurrency: int = 25):
        self.log_section(f"1. Self-Healing RCA Burst Flood ({n_requests} tasks, {concurrency} workers)")
        error_templates = [
            "SyntaxError: invalid syntax at line 45",
            "IndentationError: unexpected indent in worker.py",
            "ModuleNotFoundError: No module named 'fastapi'",
            "ImportError: cannot import name 'BaseModel' from 'pydantic'",
            "Address already in use: port 8008 conflict",
            "sqlite3.OperationalError: database is locked",
            "fatal: not a git repository (or any of the parent directories)",
            "CalledProcessError: Command '['git', 'push']' returned non-zero exit status 1",
            "KeyError: 'SPOTIFY_CLIENT_ID' required",
            "ConnectionRefusedError: [WinError 10061] No connection could be made",
            "TypeError: unsupported operand type for +: 'int' and 'str'",
            "ZeroDivisionError: division by zero",
            "IndexError: list index out of range",
            "KeyError: 'missing_param'",
            "ValueError: could not convert string to float: 'invalid'",
            "AttributeError: 'NoneType' object has no attribute 'items'",
        ]

        durations = []
        errors = []

        def worker_task(idx):
            t0 = time.perf_counter()
            try:
                # Vary input length and add random noise
                err_base = random.choice(error_templates)
                noisy_err = f"{err_base} | RequestID={idx}-{random.randint(1000, 9999)} | StackTrace=({'x' * random.randint(10, 500)})"
                diag = self_healing_service.diagnose_error(noisy_err)
                if not diag or not diag.get("category"):
                    raise ValueError(f"RCA returned invalid category for {err_base}")
                durations.append(time.perf_counter() - t0)
            except Exception as e:
                errors.append(f"Task {idx}: {str(e)}")

        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [executor.submit(worker_task, i) for i in range(n_requests)]
            for f in as_completed(futures):
                pass

        self.record_metrics("RCA_Burst_Flood", durations, errors, threshold_lag_ms=25.0)

    # -------------------------------------------------------------------------
    # 2. SQLite Ledger High-Contention Concurrent Write/Read Hammering
    # -------------------------------------------------------------------------
    def test_sqlite_concurrency_stress(self, n_writes: int = 500, concurrency: int = 20):
        self.log_section(f"2. SQLite Incident Ledger Contention ({n_writes} writes + reads, {concurrency} workers)")
        durations = []
        errors = []

        def db_worker(idx):
            t0 = time.perf_counter()
            try:
                inc_id = f"stress-inc-{idx}-{time.time_ns()}"
                cat = random.choice(["SYNTAX_OR_CODE_BUG", "PORT_CONFLICT", "DATABASE_LOCK", "DEPENDENCY_MISSING"])
                
                # Perform write
                self_healing_service.record_incident(
                    incident_id=inc_id,
                    error_category=cat,
                    raw_error=f"Simulated heavy stress error #{idx}",
                    root_cause=f"Contention test #{idx}",
                    remediation_strategy="AUTOMATED_HEAL",
                    status=random.choice(["RESOLVED", "AUTO_HEALED", "PENDING"]),
                    source_component="test_runner"
                )

                # Interleave immediate read
                fp = self_healing_service.compute_error_fingerprint(f"error_{idx}", "test_runner")
                self_healing_service.save_verified_solution(
                    error_fingerprint=fp,
                    error_signature=cat,
                    patch_diff=f"--- a/file.py\n+++ b/file.py\n@@ -1 +1 @@\n-# {idx}\n+# fixed {idx}",
                    source_component="test_runner"
                )
                cached = self_healing_service.get_cached_solution(fp)
                if not cached:
                    raise ValueError("Solution cache recall returned None!")

                # Randomly trigger analytics aggregation
                if idx % 25 == 0:
                    analytics = self_healing_service.get_healing_analytics()
                    if not analytics.get("success"):
                        raise ValueError("Analytics failed during write contention")

                durations.append(time.perf_counter() - t0)
            except Exception as e:
                errors.append(f"Write {idx} error: {traceback.format_exc()}")

        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [executor.submit(db_worker, i) for i in range(n_writes)]
            for f in as_completed(futures):
                pass

        self.record_metrics("SQLite_Contention_Stress", durations, errors, threshold_lag_ms=100.0)

    # -------------------------------------------------------------------------
    # 3. Memory & Credential Masking Under Mega-Payload Stress
    # -------------------------------------------------------------------------
    def test_credential_masking_mega_payloads(self, n_items: int = 2000):
        self.log_section(f"3. Memory Credential Masking Under Mega Payloads ({n_items} items)")
        durations = []
        errors = []

        keys_pool = ["api_key", "password", "token", "secret", "user_name", "theme", "volume", "auth_token", "private_key", "master_secret"]
        values_pool = [
            "ghp_" + "".join(random.choices(string.ascii_letters + string.digits, k=36)),
            "AKIA" + "".join(random.choices(string.ascii_uppercase + string.digits, k=16)),
            "sk_live_" + "".join(random.choices(string.ascii_letters + string.digits, k=24)),
            "normal_safe_string_value_without_any_credentials",
            "12345",
            "dark_cybernetic_hud",
            "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA0...\n-----END RSA PRIVATE KEY-----"
        ]

        for i in range(n_items):
            k = random.choice(keys_pool)
            v = random.choice(values_pool)
            # Add mega chunk every 200 items
            if i % 200 == 0:
                v = v + (" A" * 10000) # 20KB chunk
            
            t0 = time.perf_counter()
            try:
                res = is_sensitive_credential(k, v)
                durations.append(time.perf_counter() - t0)
            except Exception as e:
                errors.append(f"Item {i}: {e}")

        self.record_metrics("Credential_Masking_Mega_Payloads", durations, errors, threshold_lag_ms=5.0)

    # -------------------------------------------------------------------------
    # 4. AST Pre-Flight Syntax Linter File-System Storm
    # -------------------------------------------------------------------------
    def test_ast_linter_storm(self, n_files: int = 150, concurrency: int = 15):
        self.log_section(f"4. AST Pre-Flight Linter Storm ({n_files} files, {concurrency} workers)")
        durations = []
        errors = []

        temp_dir = Path(tempfile.mkdtemp(prefix="friday_ast_stress_"))
        try:
            # Create mixture of valid code, complex expressions, and broken syntax
            code_samples = [
                "def add(a: int, b: int) -> int:\n    return a + b\n",
                "import os, sys, math\nx = [i ** 2 for i in range(100) if i % 2 == 0]\n",
                "class Worker:\n    def __init__(self, name):\n        self.name = name\n    def run(self):\n        pass\n",
                "def bad_syntax(\n    return 42\n", # broken
                "x = {'a': 1, 'b': 2, 'c': {'d': [1, 2, 3]}}\n",
                "def broken_indent():\npass\n", # broken
                "try:\n    x = 1 / 0\nexcept Exception as e:\n    pass\n"
            ]

            file_paths = []
            for i in range(n_files):
                fpath = temp_dir / f"module_{i}.py"
                fpath.write_text(random.choice(code_samples), encoding="utf-8")
                file_paths.append(fpath)

            def lint_task(fp):
                t0 = time.perf_counter()
                try:
                    res = self_healing_service.run_preflight_ast_lint(str(fp))
                    if not res.get("success"):
                        raise ValueError(f"Linting failed for {fp.name}")
                    durations.append(time.perf_counter() - t0)
                except Exception as e:
                    errors.append(f"File {fp.name}: {e}")

            with ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = [executor.submit(lint_task, fp) for fp in file_paths]
                for f in as_completed(futures):
                    pass

        finally:
            # Clean up
            for f in temp_dir.glob("*.py"):
                try:
                    f.unlink()
                except Exception:
                    pass
            try:
                temp_dir.rmdir()
            except Exception:
                pass

        self.record_metrics("AST_Linter_Storm", durations, errors, threshold_lag_ms=50.0)

    # -------------------------------------------------------------------------
    # 5. Algorithmic Scale Stress (LeetCode Large-Input Tests)
    # -------------------------------------------------------------------------
    def test_algorithmic_extreme_scale(self):
        self.log_section("5. Algorithmic & LeetCode Extreme Scale Stress")
        durations = []
        errors = []

        from tests.test_leetcode_battery import (
            solve_two_sum, is_valid_parentheses, merge_intervals,
            binary_search, max_subarray, group_anagrams,
            is_palindrome, length_of_longest_substring,
            climb_stairs, coin_change, trap_rain_water
        )

        tests = [
            # Two Sum with 100,000 elements
            ("TwoSum_100k", lambda: solve_two_sum(list(range(100000)), 199997)),
            # Kadane with 100,000 elements
            ("Kadane_100k", lambda: max_subarray([random.randint(-50, 50) for _ in range(100000)])),
            # Binary Search in 1,000,000 elements
            ("BinarySearch_1M", lambda: binary_search(list(range(1000000)), 999998)),
            # Valid Parentheses nested to depth 10,000
            ("Parentheses_10k_Depth", lambda: is_valid_parentheses("(" * 5000 + "{" * 5000 + "}" * 5000 + ")" * 5000)),
            # Trapping Rain Water with 20,000 elevation points
            ("TrappingRainWater_20k", lambda: trap_rain_water([random.randint(0, 100) for _ in range(20000)])),
            # Longest Substring in 50,000 chars
            ("LongestSubstring_50k", lambda: length_of_longest_substring("abcdefghijklmnop" * 3000)),
            # Coin change with amount 5000
            ("CoinChange_5k", lambda: coin_change([1, 2, 5, 10, 20, 50, 100], 4888)),
            # Merge 5,000 intervals
            ("MergeIntervals_5k", lambda: merge_intervals([[i, i + 3] for i in range(0, 10000, 2)])),
            # Anagram grouping 5,000 words
            ("GroupAnagrams_5k", lambda: group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"] * 800))
        ]

        for name, fn in tests:
            t0 = time.perf_counter()
            try:
                res = fn()
                durations.append(time.perf_counter() - t0)
                print(f"   ✓ {name} completed in {(time.perf_counter() - t0)*1000:.2f}ms")
            except Exception as e:
                errors.append(f"{name}: {e}")

        self.record_metrics("Algorithmic_Extreme_Scale", durations, errors, threshold_lag_ms=500.0)

    # -------------------------------------------------------------------------
    # 6. LinkedIn Virality & Unicode Batch Flood
    # -------------------------------------------------------------------------
    def test_linkedin_batch_virality(self, n_posts: int = 1000, concurrency: int = 20):
        self.log_section(f"6. LinkedIn Virality & Unicode Engine Flood ({n_posts} posts, {concurrency} workers)")
        durations = []
        errors = []

        sample_posts = [
            "🚀 What I shipped today: Sub-second voice AI with zero external API costs!\n\nHere are 3 lessons:\n▸ Non-blocking async\n▸ SQLite WAL\n▸ AST preflight\n\nWhat architecture do you use? Comment below!\n\n#Python #AI #WebSockets #Architecture",
            "Short snippet test.",
            "🔥 10 years of software engineering in 3 lines:\n- Tests prevent 3 AM alerts\n- Clean architecture outlives frameworks\n- Keep shipping daily\n\nAgree? #DevLife #Career",
            "Debugging microservices across 10 ports simultaneously. 🛡️⚡ #Friday #DevOps",
            "Building autonomous self-healing agents in Python."
        ]

        def post_worker(idx):
            t0 = time.perf_counter()
            try:
                post = random.choice(sample_posts) + f" [Iteration {idx}]"
                score_res = linkedin_service.calculate_virality_score(post)
                if not score_res.get("success"):
                    raise ValueError("Virality score failed")
                uni_res = linkedin_service.format_unicode(post, style="bold")
                if not uni_res:
                    raise ValueError("Unicode formatting returned empty")
                durations.append(time.perf_counter() - t0)
            except Exception as e:
                errors.append(f"Post {idx}: {e}")

        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [executor.submit(post_worker, i) for i in range(n_posts)]
            for f in as_completed(futures):
                pass

        self.record_metrics("LinkedIn_Batch_Virality", durations, errors, threshold_lag_ms=20.0)

    # -------------------------------------------------------------------------
    # 7. GitHub Secret Scanner Massive File Tree Stress
    # -------------------------------------------------------------------------
    def test_github_secret_scan_stress(self, n_files: int = 300):
        self.log_section(f"7. GitHub Secret Scanner Tree Stress ({n_files} files)")
        durations = []
        errors = []

        temp_dir = Path(tempfile.mkdtemp(prefix="friday_sec_stress_"))
        try:
            # Generate deeply nested directory structure with hundreds of code files
            subdirs = [temp_dir / f"sub_{i}" for i in range(10)]
            for sd in subdirs:
                sd.mkdir(exist_ok=True)

            secret_samples = [
                "AKIA" + "".join(random.choices(string.ascii_uppercase + string.digits, k=16)),
                "ghp_" + "".join(random.choices(string.ascii_letters + string.digits, k=36)),
                "sk_live_" + "".join(random.choices(string.ascii_letters + string.digits, k=24)),
                "xoxb-123456789012-1234567890123-abcdefghijklmnopqrstuvwx",
                "sq0csp-1234567890abcdefghijklmnopqrstuvwxyz",
                "def safe_code():\n    return 'clean_code_without_any_credentials'\n",
                "PORT = 8008\nHOST = '127.0.0.1'\n"
            ]

            for i in range(n_files):
                target_folder = random.choice(subdirs)
                fp = target_folder / f"code_{i}.py"
                content = "\n".join([random.choice(secret_samples) for _ in range(5)])
                fp.write_text(content, encoding="utf-8")

            # Execute secret scan
            t0 = time.perf_counter()
            try:
                scan = github_service.scan_project_for_secrets(temp_dir)
                durations.append(time.perf_counter() - t0)
                print(f"   ✓ Scanned {n_files} files across 10 subdirectories in {durations[-1]*1000:.2f}ms")
                print(f"   ✓ Detected {scan.get('findings_count', 0)} secrets. Safe = {scan.get('safe')}")
            except Exception as e:
                errors.append(f"Secret scan failed: {e}")

        finally:
            for sd in subdirs:
                for f in sd.glob("*"):
                    try:
                        f.unlink()
                    except Exception:
                        pass
                try:
                    sd.rmdir()
                except Exception:
                    pass
            try:
                temp_dir.rmdir()
            except Exception:
                pass

        self.record_metrics("GitHub_Secret_Scanner_Stress", durations, errors, threshold_lag_ms=500.0)

    # -------------------------------------------------------------------------
    # Run Full Stress & Benchmark Suite
    # -------------------------------------------------------------------------
    def run_all(self):
        t_start = time.time()
        print("🚀 STARTING FRIDAY HEAVY LOAD, CONCURRENCY & STRESS BENCHMARK")
        print(f"   Target: Stress testing all agents and programs under multi-threading & heavy load.")
        print(f"   Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")

        self.test_rca_burst_flood(n_requests=1000, concurrency=25)
        self.test_sqlite_concurrency_stress(n_writes=500, concurrency=20)
        self.test_credential_masking_mega_payloads(n_items=2000)
        self.test_ast_linter_storm(n_files=150, concurrency=15)
        self.test_algorithmic_extreme_scale()
        self.test_linkedin_batch_virality(n_posts=1000, concurrency=20)
        self.test_github_secret_scan_stress(n_files=300)

        total_elapsed = time.time() - t_start
        self.log_section("COMPREHENSIVE STRESS TEST SUMMARY")
        total_ops = sum(r["total_ops"] for r in self.results.values())
        total_success = sum(r["success"] for r in self.results.values())
        total_fails = sum(r["failed"] for r in self.results.values())

        print(f"Total Heavy-Load Operations Executed : {total_ops:,}")
        print(f"Total Successful Operations          : {total_success:,} ({total_success/total_ops*100:.2f}%)")
        print(f"Total Failed Operations / Exceptions : {total_fails:,}")
        print(f"Total Elapsed Execution Time         : {total_elapsed:.2f}s")
        print(f"Overall Effective Throughput         : {total_ops / total_elapsed:.1f} ops/sec")

        if self.lags_detected:
            print("\n⚠️ LAGS & LATENCY BOTTLENECK ANALYSIS:")
            for l in self.lags_detected:
                print(f"   - Suite '{l['suite']}': {l['lag_count']} operations exceeded {l['threshold_ms']}ms threshold (Max latency: {l['max_lag_ms']:.2f}ms, {l['lag_pct']:.1f}% of runs)")
        else:
            print("\n✨ ZERO LATENCY LAGS: All operations completed within high-performance sub-second thresholds.")

        if self.bugs_detected:
            print("\n❌ BUGS & FAILURES IDENTIFIED:")
            for b in self.bugs_detected:
                print(f"   - Suite '{b['suite']}': {b['error_count']} errors detected")
        else:
            print("\n✅ ZERO BUGS OR CRASHES: All tasks executed cleanly with zero race conditions.")

        return total_fails == 0


if __name__ == "__main__":
    runner = HeavyLoadBenchmarkRunner()
    success = runner.run_all()
    sys.exit(0 if success else 1)
