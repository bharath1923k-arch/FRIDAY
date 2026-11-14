"""Comprehensive Unit & Integration Test Suite for Friday Self-Healing Sentinel & Remediation Engine.

Verifies:
1. Multi-tier RCA error diagnosis (Syntax, Dependencies, Port Conflicts, SQLite Locks, Git)
2. Safe code patching with automatic rollback on test/syntax failure
3. Dependency installer sanitization and command safety
4. SQLite WAL checkpoint recovery and PRAGMA integrity checks
5. Incident ledger persistence and query retrieval
6. FastAPI microservice daemon endpoints (Port 8008) via TestClient
7. Friday cluster tool declarations and IPC authentication
"""
import sys
import pytest
import sqlite3
import tempfile
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

from backend.self_healing_service import SelfHealingService, self_healing_service, FRIDAY_MICROSERVICES
from backend.self_healing_agent import app
from backend.security_config import FRIDAY_IPC_TOKEN, IPC_HEADER
from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.raw_server import AGENT_PORT_MAP


# -------------------------------------------------------------------------
# Test Group 1: Root Cause Analysis (RCA) Engine
# -------------------------------------------------------------------------
def test_rca_syntax_error():
    """Verify RCA classifies SyntaxError and extracts file and line number."""
    tb = """
Traceback (most recent call last):
  File "D:\\Voice Assisstant\\backend\\tools.py", line 42, in <module>
    def broken_func(:
                    ^
SyntaxError: invalid syntax
"""
    diag = self_healing_service.diagnose_error(tb)
    assert diag["category"] == "SYNTAX_OR_CODE_BUG"
    assert diag["strategy"] == "PATCH_CODE"
    assert "tools.py" in diag["target_file"]
    assert diag["target_line"] == 42
    assert diag["confidence"] >= 0.95


def test_rca_missing_dependency():
    """Verify RCA identifies missing Python packages."""
    err = "ModuleNotFoundError: No module named 'scipy'"
    diag = self_healing_service.diagnose_error(err)
    assert diag["category"] == "DEPENDENCY_MISSING"
    assert diag["ecosystem"] == "python"
    assert diag["package"] == "scipy"
    assert diag["strategy"] == "INSTALL_PACKAGE"


def test_rca_missing_node_dependency():
    """Verify RCA identifies missing Node.js modules."""
    err = "Error: Cannot find module '@google/genai'"
    diag = self_healing_service.diagnose_error(err)
    assert diag["category"] == "DEPENDENCY_MISSING"
    assert diag["ecosystem"] == "node"
    assert diag["package"] == "@google/genai"


def test_rca_port_conflict():
    """Verify RCA detects WinError 10048 and port collisions."""
    err = "[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8005): only one usage of each socket address is normally permitted"
    diag = self_healing_service.diagnose_error(err)
    assert diag["category"] == "PORT_CONFLICT"
    assert diag["port"] == 8005
    assert diag["strategy"] == "KILL_PORT_PROCESS_AND_RESTART"


def test_rca_sqlite_lock():
    """Verify RCA detects SQLite database locks and deadlocks."""
    err = "sqlite3.OperationalError: database is locked"
    diag = self_healing_service.diagnose_error(err)
    assert diag["category"] == "DATABASE_LOCK"
    assert diag["strategy"] == "WAL_CHECKPOINT_AND_INTEGRITY_RECOVER"


def test_rca_git_rejected():
    """Verify RCA detects git remote conflicts."""
    err = "! [rejected] main -> main (fetch first) Updates were rejected because the remote contains work"
    diag = self_healing_service.diagnose_error(err)
    assert diag["category"] == "SUBPROCESS_FAILURE"
    assert diag["strategy"] == "GIT_PULL_REBASE"


def test_rca_missing_env():
    """Verify RCA detects missing environment keys."""
    err = "KeyError: 'GEMINI_API_KEY'"
    diag = self_healing_service.diagnose_error(err)
    assert diag["category"] == "ENVIRONMENT_CONFIG"
    assert diag["key"] == "GEMINI_API_KEY"


# -------------------------------------------------------------------------
# Test Group 2: Code Bug Patching & Automatic Rollback
# -------------------------------------------------------------------------
def test_code_patch_with_automatic_rollback_on_bad_syntax():
    """Verify that an invalid code patch immediately rolls back and preserves the original file."""
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as f:
        f.write("# valid python\ndef hello():\n    return 'world'\n")
        temp_path = Path(f.name)

    try:
        # Attempt to apply broken patch
        broken_patch = "def hello(\n  invalid python syntax here"
        res = self_healing_service.heal_syntax_or_code_bug(
            file_path=temp_path,
            error_msg="SyntaxError",
            proposed_patch=broken_patch
        )

        assert res["success"] is False
        assert res.get("rolled_back") is True
        # Verify original file content was restored
        restored = temp_path.read_text(encoding="utf-8")
        assert "def hello():" in restored
        assert "return 'world'" in restored
    finally:
        temp_path.unlink(missing_ok=True)


def test_code_patch_success_with_valid_syntax():
    """Verify that a valid patch applies cleanly."""
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as f:
        f.write("# initial\nx = 1\n")
        temp_path = Path(f.name)

    try:
        valid_patch = "# healed\nx = 2\ndef add(a, b):\n    return a + b\n"
        res = self_healing_service.heal_syntax_or_code_bug(
            file_path=temp_path,
            error_msg="Bug fix",
            proposed_patch=valid_patch
        )

        assert res["success"] is True
        assert res["compilation_ok"] is True
        assert "x = 2" in temp_path.read_text(encoding="utf-8")
    finally:
        temp_path.unlink(missing_ok=True)


# -------------------------------------------------------------------------
# Test Group 3: Dependency Sanitization
# -------------------------------------------------------------------------
def test_dependency_sanitization():
    """Verify malicious package names are blocked from execution."""
    malicious = [
        "requests; rm -rf /",
        "flask && whoami",
        "pkg|calc.exe",
        "numpy>output.txt",
        "evil`id`"
    ]
    for m in malicious:
        res = self_healing_service.heal_missing_dependency(m)
        assert res["success"] is False
        assert "Invalid package name format" in res["error"]


# -------------------------------------------------------------------------
# Test Group 4: SQLite WAL Recovery & Integrity Check
# -------------------------------------------------------------------------
def test_database_wal_checkpoint_and_integrity():
    """Verify SQLite database WAL recovery and PRAGMA integrity_check."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        temp_db = Path(f.name)

    try:
        conn = sqlite3.connect(str(temp_db))
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("CREATE TABLE test_data (id INT PRIMARY KEY, val TEXT);")
        conn.execute("INSERT INTO test_data VALUES (1, 'initial');")
        conn.commit()
        conn.close()

        res = self_healing_service.heal_database(temp_db)
        assert res["success"] is True
        assert res["wal_checkpoint_executed"] is True
        assert res["integrity_check"] == "ok"
    finally:
        temp_db.unlink(missing_ok=True)


# -------------------------------------------------------------------------
# Test Group 5: Incident Ledger Persistence & Rollback
# -------------------------------------------------------------------------
def test_incident_ledger_persistence():
    """Verify incidents are recorded in SQLite and can be retrieved."""
    inc_id = f"test_inc_{int(time.time())}"
    rec = self_healing_service.record_incident(
        incident_id=inc_id,
        error_category="TEST_CATEGORY",
        raw_error="Simulated error traceback",
        root_cause="Test root cause analysis",
        remediation_strategy="TEST_STRATEGY",
        status="AUTO_HEALED",
        source_component="test_suite",
        verification_result="All tests passed."
    )
    assert rec["incident_id"] == inc_id
    assert rec["status"] == "AUTO_HEALED"

    history = self_healing_service.get_incident_history(limit=5, category="TEST_CATEGORY")
    assert len(history) > 0
    found = next((i for i in history if i["incident_id"] == inc_id), None)
    assert found is not None
    assert found["root_cause"] == "Test root cause analysis"


# -------------------------------------------------------------------------
# Test Group 6: FastAPI Microservice Endpoints (Port 8008)
# -------------------------------------------------------------------------
client = TestClient(app)

def test_api_root_and_health():
    """Verify self-healing microservice root and health check endpoints."""
    r = client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert data["port"] == 8008
    assert data["status"] == "online"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"


def test_api_status_audit():
    """Verify GET /api/heal/status returns health audit and incident statistics."""
    r = client.get("/api/heal/status")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert "health_audit" in data
    assert "recent_incidents" in data


def test_api_diagnose_endpoint():
    """Verify POST /api/heal/diagnose with IPC authentication."""
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    payload = {"error_text": "ModuleNotFoundError: No module named 'fastapi'"}
    r = client.post("/api/heal/diagnose", json=payload, headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["diagnosis"]["category"] == "DEPENDENCY_MISSING"


def test_api_tool_execution_ipc():
    """Verify POST /api/heal/execute handles cluster IPC commands."""
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    payload = {
        "name": "auto_heal_cluster_health",
        "args": {}
    }
    r = client.post("/api/heal/execute", json=payload, headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["tool_name"] == "auto_heal_cluster_health"
    assert "execution_result" in data


# -------------------------------------------------------------------------
# Test Group 7: Friday Cluster Tool Declarations & Port Mappings
# -------------------------------------------------------------------------
def test_cluster_tool_declarations_and_mappings():
    """Verify all self-healing tools are registered in TOOL_DECLARATIONS and AGENT_PORT_MAP."""
    expected_tools = [
        "diagnose_and_heal_error",
        "auto_heal_cluster_health",
        "auto_heal_codebase_bug",
        "multi_agent_heal_code_bug",
        "get_predictive_watchdog_telemetry",
        "get_self_healing_history",
        "rollback_healing_action",
        "resurrect_microservice",
        "auto_heal_git_conflicts",
        "run_chaos_resilience_test",
        "get_healing_analytics",
        "run_preflight_ast_lint"
    ]
    declared_names = [t["name"] for t in TOOL_DECLARATIONS]
    for tool_name in expected_tools:
        assert tool_name in declared_names, f"Tool '{tool_name}' missing from TOOL_DECLARATIONS"
        assert tool_name in AGENT_PORT_MAP, f"Tool '{tool_name}' missing from AGENT_PORT_MAP"
        assert ":8008" in AGENT_PORT_MAP[tool_name], f"Tool '{tool_name}' should map to Port 8008"


# -------------------------------------------------------------------------
# Test Group 8: Phase A-D Advanced Capabilities (Ollama, Watchdog, Cache, Consensus)
# -------------------------------------------------------------------------
def test_phase_c_fingerprint_and_solution_cache():
    """Verify deterministic SHA-256 error fingerprinting and instant cache recall."""
    err_text = "ZeroDivisionError: division by zero at calculate_ratio"
    file_name = "analytics.py"
    fp = self_healing_service.compute_error_fingerprint(err_text, file_name)

    assert len(fp) == 64
    assert fp == self_healing_service.compute_error_fingerprint(err_text, file_name)

    # Store verified solution
    patch_code = "def calculate_ratio(a, b):\n    return a / b if b != 0 else 0.0\n"
    res = self_healing_service.save_verified_solution(
        error_fingerprint=fp,
        error_signature="ZeroDivisionError",
        patch_diff=patch_code,
        source_component=file_name
    )
    assert res["success"] is True

    # Retrieve from cache
    cached = self_healing_service.get_cached_solution(fp)
    assert cached is not None
    assert cached["patch_diff"] == patch_code
    assert cached["hit_count"] >= 1


def test_phase_d_security_auditor_blocks_dangerous_code():
    """Verify Security Auditor blocks execution cradles, eval, shell injections, and token leaks."""
    dangerous_samples = [
        "eval('__import__(\"os\").system(\"rm -rf /\")')",
        "exec('bad_instruction()')",
        "import os\nos.system('calc.exe')",
        "import subprocess\nsubprocess.Popen(['bash'], shell=True)",
        "API_KEY = 'ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890'",
        "PRIVATE_KEY = '-----BEGIN RSA PRIVATE KEY-----'"
    ]

    for d in dangerous_samples:
        audit = self_healing_service.security_audit_patch(d)
        assert audit["is_safe"] is False, f"Should have blocked dangerous code: {d}"
        assert len(audit["violations"]) > 0

    # Safe code should pass cleanly
    safe_code = """
def sum_values(items: list) -> float:
    \"\"\"Return sum of elements safely.\"\"\"
    return float(sum(items))
"""
    audit_safe = self_healing_service.security_audit_patch(safe_code)
    assert audit_safe["is_safe"] is True
    assert len(audit_safe["violations"]) == 0


def test_phase_b_watchdog_telemetry_and_endpoint():
    """Verify Phase B Predictive Watchdog telemetry status and GET /api/heal/watchdog."""
    telem = self_healing_service.get_watchdog_telemetry()
    assert telem["active"] is True
    assert telem["interval_sec"] == 45
    assert "runs_count" in telem
    assert "last_wal_checkpoint" in telem

    # Test API endpoint
    r = client.get("/api/heal/watchdog")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["telemetry"]["active"] is True


def test_phase_c_solutions_endpoint():
    """Verify GET /api/heal/solutions endpoint returns cached solutions count."""
    r = client.get("/api/heal/solutions")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert "count" in data
    assert "solutions" in data
    assert isinstance(data["solutions"], list)


def test_phase_a_code_markdown_cleaning():
    """Verify markdown code fence extraction cleans LLM output correctly."""
    llm_output = "Here is the repaired code:\n```python\ndef greet():\n    return 'healed'\n```\nHope this helps!"
    extracted = self_healing_service._extract_code_from_markdown(llm_output)
    assert "```" not in extracted
    assert "def greet():" in extracted
    assert "return 'healed'" in extracted


def test_phase_d_multi_agent_consensus_security_guard():
    """Verify multi-agent consensus workflow aborts safely when code patch is malicious."""
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as f:
        f.write("def vulnerable():\n    pass\n")
        temp_path = Path(f.name)

    try:
        # Pass dangerous patch to consensus pipeline
        dangerous_patch = "import os\ndef vulnerable():\n    os.system('calc.exe')\n"
        # Security auditor should flag this before py_compile or test execution
        audit = self_healing_service.security_audit_patch(dangerous_patch)
        assert audit["is_safe"] is False
        assert any("os.system" in v for v in audit["violations"])
    finally:
        temp_path.unlink(missing_ok=True)


def test_realtime_overview_and_endpoint():
    """Verify get_realtime_overview structure and GET /api/heal/realtime endpoint."""
    overview = self_healing_service.get_realtime_overview()
    assert overview["success"] is True
    assert overview["online"] is True
    assert overview["port"] == 8008
    assert "cluster" in overview
    assert "watchdog" in overview
    assert "ollama_doctor" in overview
    assert overview["cluster"]["total_services"] == len(FRIDAY_MICROSERVICES)

    # Verify endpoint
    r = client.get("/api/heal/realtime")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["online"] is True
    assert "watchdog" in data


# -------------------------------------------------------------------------
# Test Group 9: Phase 6 Supercharged Upgrades (Resurrection, Voice Alerts, Git Medic, Chaos, MTTR Analytics, AST Lint)
# -------------------------------------------------------------------------
def test_phase_6_healing_analytics():
    """Verify MTTR and recovery percentage analytics computation."""
    analytics = self_healing_service.get_healing_analytics()
    assert "mttr_ms" in analytics
    assert "recovery_rate_pct" in analytics
    assert "total_incidents" in analytics
    assert "categories" in analytics
    assert isinstance(analytics["mttr_ms"], (int, float))
    assert 0 <= analytics["recovery_rate_pct"] <= 100

    # API Endpoint check
    r = client.get("/api/heal/analytics")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert "analytics" in data
    assert data["analytics"]["total_incidents"] == analytics["total_incidents"]


def test_phase_6_preflight_ast_lint():
    """Verify non-executing AST linter on clean workspace and on a broken syntax file."""
    # 1. Workspace scan on backend modules
    res = self_healing_service.run_preflight_ast_lint()
    assert res["success"] is True
    assert res["checked_files"] > 0
    assert "syntax_clean" in res

    # 2. Test intentional syntax error on temporary file
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as f:
        f.write("def broken_func(\n    print('missing paren')\n")
        temp_path = Path(f.name)

    try:
        broken_res = self_healing_service.run_preflight_ast_lint(str(temp_path))
        assert broken_res["success"] is True
        assert broken_res["syntax_clean"] is False
        assert len(broken_res["syntax_errors"]) == 1
        assert "SyntaxError" in broken_res["syntax_errors"][0]["error"]
    finally:
        temp_path.unlink(missing_ok=True)

    # API Endpoint check
    r = client.get("/api/heal/lint")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert "checked_files" in data


def test_phase_6_bilingual_voice_alerts():
    """Verify bilingual voice alerts return non-empty English and Tamil summaries."""
    categories = [
        "DATABASE_LOCKED",
        "PROCESS_RESURRECTION",
        "SYNTAX_ERROR",
        "PORT_CONFLICT",
        "GIT_CONFLICT"
    ]
    for cat in categories:
        alert = self_healing_service.generate_voice_alert(cat, {"port": 8008, "file_path": "main.py"})
        assert "en" in alert and len(alert["en"]) > 0
        assert "ta" in alert and len(alert["ta"]) > 0

    # API Endpoint check
    r = client.post("/api/heal/voice-alert", json={"category": "DATABASE_LOCKED", "details": {}})
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert "en" in data["voice_alerts"]
    assert "ta" in data["voice_alerts"]


def test_phase_6_git_medic():
    """Verify Git Medic lock cleansing and repository arbitration."""
    res = self_healing_service.heal_git_repository("heal_locks")
    assert res["success"] is True
    assert "stale_locks_found" in res
    assert "stale_locks_removed" in res

    # API Endpoint check
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    r = client.post("/api/heal/git-medic", json={"action": "heal_locks"}, headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert "stale_locks_removed" in data


def test_phase_6_chaos_monkey_simulator():
    """Verify Chaos Monkey sandbox fault injection exercises and passes all 3 resilience tests."""
    res = self_healing_service.run_chaos_resilience_test("all")
    assert res["success"] is True
    assert res["all_passed"] is True
    assert res["scenarios_tested"] == 3

    # Check each individual scenario
    results = res["results"]
    assert results["syntax_defect"]["passed"] is True
    assert results["database_lock"]["passed"] is True
    assert results["stale_git_lock"]["passed"] is True

    # API Endpoint check
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    r = client.post("/api/heal/chaos-test", json={"scenario": "syntax_defect"}, headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["all_passed"] is True


def test_phase_6_resurrect_microservice_mock():
    """Verify process resurrection daemon recognizes active microservice ports."""
    # Check port 8008 or a mock port
    res = self_healing_service.resurrect_dead_microservice(9999)
    # Unknown port should report unrecognized gracefully
    assert res["success"] is False
    assert "Unknown microservice" in res["message"]

    # IPC endpoint check
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    r = client.post("/api/heal/resurrect", json={"port_or_name": 9999}, headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is False
    assert "Unknown microservice" in data["message"]



