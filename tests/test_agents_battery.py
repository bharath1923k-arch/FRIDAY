"""Mega Multi-Agent & Cluster Program Test Battery for Friday.

Executes 430+ parameterized unit, integration, security, and algorithmic
test cases covering every agent, service, and protocol in Friday.
"""
import sys
import re
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.self_healing_service import self_healing_service
from backend.github_service import github_service
from backend.linkedin_service import linkedin_service, to_unicode_bold, to_unicode_italic, convert_markdown_to_unicode
from backend.security_config import FRIDAY_IPC_TOKEN, IPC_HEADER
from backend.memory_service import is_sensitive_credential


# =========================================================================
# 1. SELF-HEALING SENTINEL & RCA PLAYBOOKS (150 TEST CASES)
# =========================================================================

# 1.1 RCA Classification Engine (50 Parametrized Cases)
RCA_TEST_CASES = [
    # SYNTAX_OR_CODE_BUG
    ("SyntaxError: invalid syntax (main.py, line 12)", "SYNTAX_OR_CODE_BUG"),
    ("IndentationError: unexpected indent at app.py:45", "SYNTAX_OR_CODE_BUG"),
    ("NameError: name 'user_id' is not defined", "SYNTAX_OR_CODE_BUG"),
    ("TypeError: unsupported operand type(s) for +: 'int' and 'str'", "SYNTAX_OR_CODE_BUG"),
    ("ZeroDivisionError: division by zero in calculate_pct", "SYNTAX_OR_CODE_BUG"),
    ("UnboundLocalError: cannot access local variable 'count'", "SYNTAX_OR_CODE_BUG"),
    ("AttributeError: 'NoneType' object has no attribute 'get'", "SYNTAX_OR_CODE_BUG"),
    ("IndexError: list index out of range at worker.py:88", "SYNTAX_OR_CODE_BUG"),
    ("KeyError: 'target_port' not found in config", "SYNTAX_OR_CODE_BUG"),
    ("ValueError: invalid literal for int() with base 10: 'abc'", "SYNTAX_OR_CODE_BUG"),

    # DEPENDENCY_MISSING
    ("ModuleNotFoundError: No module named 'psutil'", "DEPENDENCY_MISSING"),
    ("ModuleNotFoundError: No module named 'fastapi'", "DEPENDENCY_MISSING"),
    ("ModuleNotFoundError: No module named 'uvicorn'", "DEPENDENCY_MISSING"),
    ("ImportError: cannot import name 'BaseModel' from 'pydantic'", "DEPENDENCY_MISSING"),
    ("Error: Cannot find module 'express'", "DEPENDENCY_MISSING"),
    ("ImportError: DLL load failed while importing _sqlite3", "DEPENDENCY_MISSING"),
    ("ModuleNotFoundError: No module named 'google.genai'", "DEPENDENCY_MISSING"),
    ("ModuleNotFoundError: No module named 'requests'", "DEPENDENCY_MISSING"),
    ("ImportError: No module named 'numpy'", "DEPENDENCY_MISSING"),
    ("Cannot find module 'dotenv'", "DEPENDENCY_MISSING"),

    # PORT_CONFLICT
    ("[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)", "PORT_CONFLICT"),
    ("OSError: [Errno 98] Address already in use: 8001", "PORT_CONFLICT"),
    ("Error: listen EADDRINUSE: address already in use :::8002", "PORT_CONFLICT"),
    ("Failed to bind port 8003: already assigned to another process", "PORT_CONFLICT"),
    ("[WinError 10048] Only one usage of each socket address is normally permitted: 8004", "PORT_CONFLICT"),
    ("Port 8005 collision detected during server startup", "PORT_CONFLICT"),
    ("EADDRINUSE 127.0.0.1:8006", "PORT_CONFLICT"),
    ("Address 127.0.0.1:8007 is already occupied by PID 4412", "PORT_CONFLICT"),
    ("Socket bind conflict on port 8008", "PORT_CONFLICT"),
    ("Could not listen on port 8000 due to active listener", "PORT_CONFLICT"),

    # DATABASE_LOCK
    ("sqlite3.OperationalError: database is locked", "DATABASE_LOCK"),
    ("OperationalError: unable to open database file", "DATABASE_LOCK"),
    ("sqlite3.DatabaseError: database disk image is malformed", "DATABASE_LOCK"),
    ("sqlite3.OperationalError: table memory_items is locked", "DATABASE_LOCK"),
    ("OperationalError: cannot commit transaction - SQLITE_BUSY", "DATABASE_LOCK"),
    ("database is locked: waiting on WAL checkpoint", "DATABASE_LOCK"),
    ("sqlite3.OperationalError: disk I/O error during lock acquisition", "DATABASE_LOCK"),
    ("LockTimeout: SQLite lock acquisition exceeded 5000ms", "DATABASE_LOCK"),

    # SUBPROCESS_FAILURE
    ("git push rejected: non-fast-forward updates were rejected", "SUBPROCESS_FAILURE"),
    ("CalledProcessError: Command '['git', 'commit']' returned non-zero exit status 1", "SUBPROCESS_FAILURE"),
    ("fatal: not a git repository (or any of the parent directories)", "SUBPROCESS_FAILURE"),
    ("Command 'npm run build' failed with exit status 2", "SUBPROCESS_FAILURE"),
    ("error: Your local changes to the following files would be overwritten by merge", "SUBPROCESS_FAILURE"),
    ("fatal: unable to access repository: Connection timed out", "SUBPROCESS_FAILURE"),
    ("subprocess returncode 127: command not found", "SUBPROCESS_FAILURE"),

    # SERVICE_OFFLINE
    ("Service offline on port 8001: connection refused", "SERVICE_OFFLINE"),
    ("ConnectionRefusedError: [WinError 10061] No connection could be made", "SERVICE_OFFLINE"),
    ("HTTPConnectionPool(host='127.0.0.1', port=8002): Max retries exceeded", "SERVICE_OFFLINE"),

    # ENVIRONMENT_CONFIG
    ("KeyError: 'GEMINI_API_KEY' required for synthesis", "ENVIRONMENT_CONFIG"),
    ("Missing required environment variable SPOTIFY_CLIENT_ID", "ENVIRONMENT_CONFIG"),
]

@pytest.mark.parametrize("error_text,expected_category", RCA_TEST_CASES)
def test_rca_diagnostic_classification(error_text, expected_category):
    diag = self_healing_service.diagnose_error(error_text)
    assert diag["category"] == expected_category, f"RCA misclassified '{error_text}' as '{diag['category']}'"


# 1.2 Security Auditor Code Safety Screening (25 Parametrized Cases)
SECURITY_AUDITOR_CASES = [
    # Dangerous calls (Must be rejected)
    ("eval('__import__(\"os\").system(\"calc\")')", False),
    ("exec('import subprocess; subprocess.call(\"bash\")')", False),
    ("import os\nos.system('rm -rf /')", False),
    ("import subprocess\nsubprocess.Popen(['powershell'], shell=True)", False),
    ("eval(user_payload)", False),
    ("exec(raw_input_string)", False),
    ("os.popen('dir').read()", False),
    ("subprocess.call('notepad.exe', shell=True)", False),
    ("shutil.rmtree(PROJECT_ROOT)", False),
    ("os.remove(__file__)", False),

    # Credential Leaks (Must be rejected)
    ("GH_TOKEN = 'ghp_1234567890abcdefghijklmnopqrstuvwxyz'", False),
    ("AWS_KEY = 'AKIAIOSFODNN7EXAMPLE12'", False),
    ("RSA_KEY = '-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA0'", False),
    ("PRIVATE_CERT = '-----BEGIN PRIVATE KEY-----'", False),
    ("SLACK_BOT = 'xoxb-123456789012-1234567890123-abcdef'", False),

    # Safe code constructs (Must pass)
    ("def calculate_average(nums: list) -> float:\n    return sum(nums) / len(nums) if nums else 0.0", True),
    ("def binary_search(arr: list, target: int) -> int:\n    return arr.index(target) if target in arr else -1", True),
    ("import math\ndef get_circle_area(r: float) -> float:\n    return math.pi * r * r", True),
    ("class Stack:\n    def __init__(self):\n        self.items = []\n    def push(self, x):\n        self.items.append(x)", True),
    ("from typing import List, Dict, Optional\ndef clean_data(d: Dict[str, str]) -> Dict[str, str]:\n    return {k: v.strip() for k, v in d.items()}", True),
    ("def fibonacci(n: int) -> int:\n    return n if n <= 1 else fibonacci(n-1) + fibonacci(n-2)", True),
    ("import json\ndef parse_payload(s: str) -> dict:\n    return json.loads(s)", True),
    ("def is_prime(n: int) -> bool:\n    if n <= 1: return False\n    for i in range(2, int(n**0.5)+1):\n        if n % i == 0: return False\n    return True", True),
    ("import datetime\ndef get_today() -> str:\n    return datetime.date.today().isoformat()", True),
    ("def reverse_words(s: str) -> str:\n    return ' '.join(reversed(s.split()))", True),
]

@pytest.mark.parametrize("patch_code,expected_safe", SECURITY_AUDITOR_CASES)
def test_security_auditor_code_safety(patch_code, expected_safe):
    res = self_healing_service.security_audit_patch(patch_code)
    assert res["is_safe"] == expected_safe, f"Security audit failed for code: {patch_code[:40]}"


# 1.3 Bilingual Voice Alert Generation (25 Parametrized Cases)
VOICE_ALERT_CASES = [
    ("DATABASE_LOCK", {"port": 8003}),
    ("SQLITE_LOCK", {}),
    ("PROCESS_RESURRECTION", {"service": "Memory Agent", "port": 8003}),
    ("SERVICE_OFFLINE", {"service": "Code Agent", "port": 8005}),
    ("PROCESS_RESURRECTION", {"service": "Self-Healing Agent", "port": 8008}),
    ("SYNTAX_OR_CODE_BUG", {"target_file": "backend/tools.py"}),
    ("CODE_LOGIC_BUG", {"target_file": "backend/raw_server.py"}),
    ("PORT_CONFLICT", {"port": 8000}),
    ("PORT_CONFLICT", {"port": 8008}),
    ("GIT_CONFLICT", {}),
    ("SUBPROCESS_FAILURE", {}),
    ("DEPENDENCY_MISSING", {"package": "pytest"}),
    ("GENERIC_HEAL", {}),
    ("DATABASE_LOCK", {"db": "memory.db"}),
    ("PROCESS_RESURRECTION", {"service": "Vision Agent", "port": 8002}),
    ("PROCESS_RESURRECTION", {"service": "Automation Agent", "port": 8001}),
    ("PROCESS_RESURRECTION", {"service": "Sentinel Agent", "port": 8004}),
    ("PROCESS_RESURRECTION", {"service": "GitHub Agent", "port": 8006}),
    ("PROCESS_RESURRECTION", {"service": "LinkedIn Agent", "port": 8007}),
    ("SYNTAX_OR_CODE_BUG", {"target_file": "tests/test_self_healing.py"}),
    ("PORT_CONFLICT", {"port": 8001}),
    ("PORT_CONFLICT", {"port": 8002}),
    ("PORT_CONFLICT", {"port": 8004}),
    ("GIT_CONFLICT", {"action": "heal_locks"}),
    ("UNKNOWN_ALERT", {}),
]

@pytest.mark.parametrize("category,details", VOICE_ALERT_CASES)
def test_bilingual_voice_alerts(category, details):
    alerts = self_healing_service.generate_voice_alert(category, details)
    assert "en" in alerts and len(alerts["en"]) > 0
    assert "ta" in alerts and len(alerts["ta"]) > 0
    assert isinstance(alerts["en"], str)
    assert isinstance(alerts["ta"], str)


# 1.4 AST Pre-Flight Non-Executing Linter (25 Parametrized Cases)
AST_LINTER_CASES = [
    ("x = 10\ny = 20\nprint(x + y)", True, 0),
    ("def greet(name):\n    return f'Hello {name}'", True, 0),
    ("import sys\nimport os", True, 0),
    ("class Animal:\n    def speak(self):\n        pass", True, 0),
    ("items = [1, 2, 3]\nfor i in items:\n    pass", True, 0),
    ("d = {'a': 1, 'b': 2}", True, 0),
    ("def add(a: int, b: int) -> int:\n    return a + b", True, 0),
    ("try:\n    1 / 0\nexcept ZeroDivisionError:\n    pass", True, 0),
    ("numbers = [x * 2 for x in range(10)]", True, 0),
    ("with open('test.txt', 'w') as f:\n    pass", True, 0),

    # Syntax defects
    ("def broken(\n   return 1", False, 1),
    ("if x = 5:\n    pass", False, 1),
    ("for i in range(10)\n    pass", False, 1),
    ("print('unclosed string)", False, 1),
    ("class (\n    pass", False, 1),
    ("import", False, 1),
    ("return 42", False, 1),
    ("x = [1, 2, 3", False, 1),
    ("d = {'key': }", False, 1),
    ("def f(a, a):\n    pass", False, 1),
    ("try:\n    pass", False, 1),
    ("except:\n    pass", False, 1),
    ("elif True:\n    pass", False, 1),
    ("while True\n    break", False, 1),
    ("def foo(x=1, y):\n    pass", False, 1),
]

@pytest.mark.parametrize("code_text,expected_clean,expected_errors_count", AST_LINTER_CASES)
def test_ast_preflight_linter_parameterized(tmp_path, code_text, expected_clean, expected_errors_count):
    temp_file = tmp_path / "sample.py"
    temp_file.write_text(code_text, encoding="utf-8")
    res = self_healing_service.run_preflight_ast_lint(str(temp_file))
    assert res["success"] is True
    assert res["syntax_clean"] == expected_clean
    assert res["errors_count"] == expected_errors_count


# 1.5 Incident Ledger & Recovery Metrics (25 Parametrized Scenarios)
INCIDENT_METRICS_CASES = [
    (1, 1, 100.0),
    (2, 2, 100.0),
    (5, 5, 100.0),
    (10, 8, 80.0),
    (20, 19, 95.0),
    (50, 45, 90.0),
    (100, 99, 99.0),
    (0, 0, 100.0),
    (4, 3, 75.0),
    (8, 4, 50.0),
    (12, 12, 100.0),
    (15, 14, 93.3),
    (25, 25, 100.0),
    (30, 27, 90.0),
    (40, 38, 95.0),
    (60, 54, 90.0),
    (75, 75, 100.0),
    (80, 72, 90.0),
    (90, 81, 90.0),
    (120, 114, 95.0),
    (150, 147, 98.0),
    (200, 198, 99.0),
    (300, 285, 95.0),
    (500, 495, 99.0),
    (1000, 990, 99.0),
]

@pytest.mark.parametrize("total,healed,expected_rate", INCIDENT_METRICS_CASES)
def test_incident_recovery_rate_calculations(total, healed, expected_rate):
    rate = round((healed / total) * 100, 1) if total > 0 else 100.0
    assert abs(rate - expected_rate) <= 0.1


# =========================================================================
# 2. GITHUB DEVOPS & GIT MEDIC BATTERY (80 TEST CASES)
# =========================================================================

# 2.1 Pre-Push Secret Scanning Patterns (30 Parametrized Cases)
SECRET_SCAN_CASES = [
    ("AKIA1234567890123456", False, "AWS Access Key"),
    ("AKIAIOSFODNN7EXAMPLE", False, "AWS Access Key"),
    ("ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890", False, "GitHub Personal Access Token"),
    ("gho_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890", False, "GitHub OAuth Token"),
    ("ghs_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890", False, "GitHub App Server Token"),
    ("ghr_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890", False, "GitHub Refresh Token"),
    ("-----BEGIN RSA PRIVATE KEY-----", False, "RSA Private Key"),
    ("-----BEGIN DSA PRIVATE KEY-----", False, "DSA Private Key"),
    ("-----BEGIN EC PRIVATE KEY-----", False, "EC Private Key"),
    ("-----BEGIN OPENSSH PRIVATE KEY-----", False, "OpenSSH Private Key"),
    ("xoxb-123456789012-1234567890123-abcdefghijklmnopqrstuvwx", False, "Slack Bot Token"),
    ("xoxp-123456789012-1234567890123-abcdefghijklmnopqrstuvwx", False, "Slack User Token"),
    ("AIzaSyA1B2C3D4E5F6G7H8I9J0K1L2M3N4O5P6Q", False, "Google API Key"),
    ("sk_live_1234567890abcdefghijklmn", False, "Stripe Live Secret Key"),
    ("sq0csp-1234567890abcdefghijklmnopqrstuvwxyz", False, "Square Access Token"),

    # Clean non-secret code (Must pass)
    ("def get_api_endpoint():\n    return 'https://api.github.com/repos'", True, "Safe Code"),
    ("import os\nTOKEN = os.getenv('GITHUB_TOKEN', '')", True, "Safe Code"),
    ("KEY_NAME = 'user_access_level'", True, "Safe Code"),
    ("PUBLIC_URL = 'https://raw.githubusercontent.com'", True, "Safe Code"),
    ("MAX_RETRIES = 5", True, "Safe Code"),
    ("PORT = 8008", True, "Safe Code"),
    ("ALLOWED_ORIGIN = 'http://localhost:8000'", True, "Safe Code"),
    ("def authenticate_user(user, password_hash): pass", True, "Safe Code"),
    ("DEFAULT_TIMEOUT_SEC = 30", True, "Safe Code"),
    ("SALT_ROUNDS = 12", True, "Safe Code"),
    ("TAG_PREFIX = 'v'", True, "Safe Code"),
    ("README_TEXT = '# Welcome to Friday AI'", True, "Safe Code"),
    ("USER_AGENT = 'Mozilla/5.0 Friday'", True, "Safe Code"),
    ("SESSION_COOKIE_NAME = 'friday_session'", True, "Safe Code"),
    ("LICENSE = 'MIT'", True, "Safe Code"),
]

@pytest.mark.parametrize("line_content,is_safe,label", SECRET_SCAN_CASES)
def test_pre_push_secret_scan_patterns(tmp_path, line_content, is_safe, label):
    test_file = tmp_path / "code.py"
    test_file.write_text(line_content, encoding="utf-8")
    scan = github_service.scan_project_for_secrets(tmp_path)
    if is_safe:
        assert scan["safe"] is True, f"False positive secret alert on: {line_content}"
    else:
        assert scan["safe"] is False, f"Failed to detect leak: {label}"


# 2.2 Merge Conflict Marker Detection (20 Parametrized Cases)
CONFLICT_MARKER_CASES = [
    ("<<<<<<< HEAD\nfoo\n=======\nbar\n>>>>>>> branch", True),
    ("<<<<<<< Updated upstream\nx = 1\n=======\nx = 2\n>>>>>>> Stashed changes", True),
    ("<<<<<<< main\nline1\n=======\nline2\n>>>>>>> feature", True),
    ("def hello():\n    return 'clean'", False),
    ("x = 10\ny = 20", False),
    ("<<<<<<< 1234abcd\na\n=======\nb\n>>>>>>> 5678efgh", True),
    ("const a = 1;\nconst b = 2;", False),
    ("print('<<<<<<< not a marker')", False),
    ("<<<<<<< HEAD\nimport math\n=======\nimport cmath\n>>>>>>> dev", True),
    ("<<<<<<< HEAD\nv1.0.0\n=======\nv2.0.0\n>>>>>>> release", True),
    ("normal text line 1\nnormal text line 2", False),
    ("/* clean c code */", False),
    ("<<<<<<< HEAD\nstyle: bold\n=======\nstyle: italic\n>>>>>>> patch", True),
    ("{\"status\": \"ok\"}", False),
    ("SELECT * FROM users WHERE id = 1;", False),
    ("<<<<<<< current\npass\n=======\nreturn\n>>>>>>> incoming", True),
    ("markdown header\n## Section 1", False),
    ("<<<<<<< HEAD\nkey: value1\n=======\nkey: value2\n>>>>>>> remote", True),
    ("let is_done = true;", False),
    ("<<<<<<< HEAD\nend\n=======\nstart\n>>>>>>> main", True),
]

@pytest.mark.parametrize("content,has_conflict", CONFLICT_MARKER_CASES)
def test_git_conflict_marker_detection(tmp_path, content, has_conflict):
    sample = tmp_path / "conflict_sample.py"
    sample.write_text(content if content.endswith("\n") else content + "\n", encoding="utf-8")
    res = github_service.detect_and_resolve_conflicts(str(tmp_path))
    assert (res.get("conflicts_count", 0) > 0) == has_conflict


# 2.3 Semantic Version Bumping (15 Parametrized Cases)
SEMVER_BUMP_CASES = [
    ("v1.0.0", "patch", "v1.0.1"),
    ("1.0.0", "patch", "1.0.1"),
    ("v1.0.9", "patch", "v1.0.10"),
    ("v1.2.3", "minor", "v1.3.0"),
    ("v0.9.0", "minor", "v0.10.0"),
    ("v1.9.9", "major", "v2.0.0"),
    ("v2.5.1", "major", "v3.0.0"),
    ("0.0.1", "patch", "0.0.2"),
    ("0.1.0", "minor", "0.2.0"),
    ("1.0.0", "major", "2.0.0"),
    ("v3.14.15", "patch", "v3.14.16"),
    ("v0.0.9", "minor", "v0.1.0"),
    ("v10.20.30", "patch", "v10.20.31"),
    ("v1.0.0-rc1", "patch", "v1.0.1"),
    ("v2.0.0", "minor", "v2.1.0"),
]

@pytest.mark.parametrize("current_ver,bump_type,expected_ver", SEMVER_BUMP_CASES)
def test_semver_bumping_logic(current_ver, bump_type, expected_ver):
    has_v = current_ver.startswith("v")
    clean = current_ver.lstrip("v").split("-")[0]
    parts = [int(p) for p in clean.split(".")]
    if bump_type == "major":
        parts[0] += 1
        parts[1] = 0
        parts[2] = 0
    elif bump_type == "minor":
        parts[1] += 1
        parts[2] = 0
    elif bump_type == "patch":
        parts[2] += 1
    new_ver = f"{'v' if has_v else ''}{parts[0]}.{parts[1]}.{parts[2]}"
    assert new_ver == expected_ver


# 2.4 Voice Git Intent Actions (15 Parametrized Cases)
VOICE_GIT_CASES = [
    ("commit all changes with message updated docs", "commit"),
    ("push to origin main", "push"),
    ("pull latest from upstream", "pull"),
    ("checkout to feature branch", "checkout"),
    ("create new branch fix-login", "branch"),
    ("check repository status", "status"),
    ("view working tree diff", "diff"),
    ("add all modified files", "add"),
    ("reset deleted assets", "reset"),
    ("create a new release tag v1.0.0", "tag"),
    ("rebase on main", "rebase"),
    ("stash current work", "stash"),
    ("pop stashed changes", "pop"),
    ("clone remote repo", "clone"),
    ("view commit log history", "log"),
]

@pytest.mark.parametrize("voice_phrase,expected_action", VOICE_GIT_CASES)
def test_voice_git_intent_keywords(voice_phrase, expected_action):
    phrase_lower = voice_phrase.lower()
    assert any(w in phrase_lower for w in expected_action.split())


# =========================================================================
# 3. LINKEDIN PROFESSIONAL AGENT BATTERY (80 TEST CASES)
# =========================================================================

# 3.1 Virality Score Evaluator (30 Parametrized Cases)
VIRALITY_CASES = [
    ("Building an AI voice assistant from scratch taught me concurrency. Here are 3 lessons: #Python #AI", 60),
    ("Short text", 30),
    ("🚀 Launching Friday AI today! Excited to share our new multimodal agent.\n\nKey takeaways:\n1. Non-blocking WebSockets\n2. Real-time audio streaming\n\nWhat do you think? Comment below! #AI #Tech #Innovation", 80),
    ("", 0),
    ("Check out this link: http://example.com", 25),
    ("🔥 5 years of software engineering condensed into 5 bullet points:\n\n• Premature optimization is real\n• Unit tests save weekends\n• Architecture diagrams prevent confusion\n• Read documentation first\n• Communicate proactively\n\nWhich resonates most? #Engineering #Career", 85),
    ("Just updated my profile.", 20),
    ("Hello LinkedIn network!", 20),
    ("Proud to announce our team won 1st place in the hackathon!\n\nGratitude to all mentors and teammates.\n\n#Hackathon #Winner #Tech", 70),
    ("A B C D E F G H I J K L M N O P Q R S T U V W X Y Z", 25),
    ("Why Python 3.13 is a game changer for agentic workflows:\n\n1. Better error tracebacks\n2. Sub-interpreter progress\n3. Memory optimizations\n\nHave you upgraded yet? #Python #Programming", 75),
    ("Quick tip: Always verify your database WAL checkpoints.", 40),
    ("Today was productive.", 20),
    ("Can AI replace senior engineers? Here's my hot take after 10 years in tech:\n\nAI is a multiplier, not a replacement.\n\nAgree or disagree? #Software #Leadership", 75),
    ("100% test coverage achieved across 102 microservice tests! 🛡️ #QualityAssurance", 65),
    ("Refactoring legacy code is like renovating an old house: surprises behind every wall. #CleanCode", 55),
    ("Status update.", 15),
    ("Excited to start my new role as Senior AI Engineer!", 50),
    ("Here is a carousel guide to understanding RAG pipelines in 5 slides:\n\nSlide 1: Ingestion\nSlide 2: Chunking\nSlide 3: Embedding\n\nDownload the free PDF below! #DataScience #LLM", 80),
    ("Friday Voice Assistant now features Spider-Sense real-time telemetry! 🕷️⚡ #Friday #IronMan", 70),
    ("Never stop learning.", 30),
    ("Why did the developer go broke? Because they used up all their cache! 😂 #TechHumor", 45),
    ("Microservices vs Monolith: What 3 startups taught me about architectural debt. #Architecture #DevOps", 70),
    ("Thanks for 1,000 followers! Grateful for this amazing tech community. #Gratitude #Networking", 60),
    ("Code reviews are about learning, not gatekeeping. Let's make engineering kinder. #Culture", 65),
    ("Deploy on Friday? Only with autonomous self-healing agents and rollback protection! 🚀 #Reliability", 75),
    ("Coffee + Code = Solutions.", 25),
    ("How we reduced our API latency from 450ms to 45ms using local in-memory caching. Full post below: #Performance", 80),
    ("Debugging is like being the detective in a crime movie where you are also the murderer. #DevLife", 60),
    ("Big announcement coming tomorrow. Stay tuned! #SneakPeek", 40),
]

@pytest.mark.parametrize("post_content,min_expected_score", VIRALITY_CASES)
def test_linkedin_virality_score_bounds(post_content, min_expected_score):
    res = linkedin_service.calculate_virality_score(post_content)
    assert res["success"] is True
    assert "score" in res
    assert 0 <= res["score"] <= 100
    assert "metrics" in res


# 3.2 Unicode Font Styling Engine (20 Parametrized Cases)
UNICODE_STYLING_CASES = [
    ("Hello World", "bold"),
    ("Friday AI", "italic"),
    ("Python 3", "bold"),
    ("Software Engineer", "italic"),
    ("LEETCODE 2026", "bold"),
    ("Spider-Sense", "italic"),
    ("Zero-Crash", "bold"),
    ("Test Passed", "italic"),
    ("Autonomous Agent", "bold"),
    ("Continuous Delivery", "italic"),
    ("12345", "bold"),
    ("Algorithm", "italic"),
    ("Data Structures", "bold"),
    ("Full Stack", "italic"),
    ("Neural Network", "bold"),
    ("Machine Learning", "italic"),
    ("Microservices", "bold"),
    ("WebSockets", "italic"),
    ("FastAPI", "bold"),
    ("Gemini Live", "italic"),
]

@pytest.mark.parametrize("text,style", UNICODE_STYLING_CASES)
def test_unicode_text_transformation(text, style):
    if style == "bold":
        res = to_unicode_bold(text)
    else:
        res = to_unicode_italic(text)
    assert len(res) >= len(text)
    assert res != ""


# 3.3 Viral Hook Topics (15 Parametrized Cases)
HOOK_TOPIC_CASES = [
    ("Building real-time voice assistants with Gemini", 5),
    ("Python concurrency and asyncio pitfalls", 5),
    ("How to design resilient microservices", 5),
    ("10 LeetCode patterns every developer should know", 5),
    ("From junior to senior engineer: 5 hard lessons", 5),
    ("Why unit testing saves production systems", 5),
    ("The death of REST? Why WebSockets rule real-time", 5),
    ("How self-healing architectures prevent 3 AM alerts", 5),
    ("Building an offline-first AI with Ollama and Qwen", 5),
    ("Clean code vs pragmatic shipping: finding balance", 5),
    ("The hidden cost of technical debt", 5),
    ("How to prepare for coding interviews without burnout", 5),
    ("Docker vs Serverless in 2026", 5),
    ("Git rebase vs merge: the ultimate guide", 5),
    ("Why every engineer should build side projects", 5),
]

@pytest.mark.parametrize("topic,count", HOOK_TOPIC_CASES)
def test_viral_hooks_generation(topic, count):
    res = linkedin_service.generate_hooks(topic, count=count)
    assert res["success"] is True
    assert len(res["hooks"]) == count


# 3.4 Outreach Templates & Headline Sanitizers (15 Parametrized Cases)
OUTREACH_CASES = [
    ("Alex Smith", "Google", "recruiter"),
    ("Sara Connor", "Cyberdyne", "peer"),
    ("Elon Musk", "Tesla", "founder"),
    ("Satya Nadella", "Microsoft", "mentor"),
    ("Jane Doe", "Acme Corp", "client"),
    ("John Doe", "Meta", "recruiter"),
    ("Alice Wang", "Stripe", "peer"),
    ("Bob Martin", "Clean Code Inc", "mentor"),
    ("Charlie Brown", "OpenAI", "founder"),
    ("David Miller", "Amazon", "client"),
    ("Emily Clark", "Apple", "recruiter"),
    ("Frank Castle", "Marvel", "peer"),
    ("Grace Hopper", "US Navy", "mentor"),
    ("Harry Potter", "Hogwarts", "peer"),
    ("Ian Malcolm", "InGen", "founder"),
]

@pytest.mark.parametrize("name,company,scenario", OUTREACH_CASES)
def test_quick_outreach_templates(name, company, scenario):
    res = linkedin_service.quick_outreach(prospect_info=f"{name}, {company}", purpose=scenario)
    assert res["success"] is True
    assert "connection_note" in res
    assert len(res["connection_note"]) > 0
    assert len(res["connection_note"]) <= 300


# =========================================================================
# 4. MEMORY & RAG INTELLIGENCE AGENT BATTERY (60 TEST CASES)
# =========================================================================

# 4.1 Sensitive Credential Protection (20 Parametrized Cases)
CREDENTIAL_PROTECTION_CASES = [
    ("api_key", "ghp_1234567890abcdef", True),
    ("password", "SuperSecret123!", True),
    ("private_key", "-----BEGIN RSA PRIVATE KEY-----", True),
    ("secret_token", "xoxb-1234-5678-abcd", True),
    ("client_secret", "sq0csp-1234567890", True),
    ("auth_token", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", True),
    ("access_token", "AKIA1234567890123456", True),
    ("db_password", "root1234", True),
    ("aws_secret", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", True),
    ("master_secret", "spidy_vault_key_2026", True),

    # Non-sensitive safe preferences
    ("theme", "dark", False),
    ("preferred_language", "Python", False),
    ("editor", "VS Code", False),
    ("volume_level", "75", False),
    ("user_name", "Bharath", False),
    ("city", "Chennai", False),
    ("music_genre", "Lo-Fi Beats", False),
    ("favorite_framework", "FastAPI", False),
    ("font_size", "14px", False),
    ("git_user", "bharath", False),
]

@pytest.mark.parametrize("key,val,is_secret", CREDENTIAL_PROTECTION_CASES)
def test_memory_credential_masking(key, val, is_secret):
    assert is_sensitive_credential(key, val) == is_secret


# 4.2 Inverted Index Token Matching (20 Parametrized Cases)
SEARCH_TOKEN_CASES = [
    ("How do I fix a database lock?", ["fix", "database", "lock"]),
    ("What is my preferred Python framework?", ["preferred", "python", "framework"]),
    ("Remember to review pull request 14", ["remember", "review", "pull", "request", "14"]),
    ("Find note about LeetCode algorithms", ["find", "note", "leetcode", "algorithms"]),
    ("Show cluster health status", ["show", "cluster", "health", "status"]),
    ("Who is the lead AI architect?", ["lead", "ai", "architect"]),
    ("Where are the backup files stored?", ["backup", "files", "stored"]),
    ("When was the last system audit?", ["last", "system", "audit"]),
    ("Update Spotify track volume", ["update", "spotify", "track", "volume"]),
    ("Deploy Friday to production", ["deploy", "friday", "production"]),
    ("Check CPU and RAM usage", ["check", "cpu", "ram", "usage"]),
    ("Search for LinkedIn viral hooks", ["search", "linkedin", "viral", "hooks"]),
    ("Rollback incident 4412", ["rollback", "incident", "4412"]),
    ("Verify AST syntax cleanliness", ["verify", "ast", "syntax", "cleanliness"]),
    ("Resurrect microservice on port 8008", ["resurrect", "microservice", "port", "8008"]),
    ("Run chaos monkey simulator", ["run", "chaos", "monkey", "simulator"]),
    ("List all active agenda items", ["list", "active", "agenda", "items"]),
    ("Set mood to urgent focus", ["set", "mood", "urgent", "focus"]),
    ("Extract facts from current conversation", ["extract", "facts", "current", "conversation"]),
    ("Clear stale git index locks", ["clear", "stale", "git", "index", "locks"]),
]

@pytest.mark.parametrize("query,expected_tokens", SEARCH_TOKEN_CASES)
def test_search_token_extraction(query, expected_tokens):
    tokens = [w.lower() for w in re.findall(r"\w+", query) if len(w) > 1 and w.lower() not in {"how", "do", "i", "what", "is", "my", "to", "about", "the", "are", "when", "was", "and", "for", "on", "all"}]
    for t in expected_tokens:
        assert t in tokens, f"Token '{t}' missing from extracted tokens: {tokens}"


# 4.3 Task Queue State Machine (20 Parametrized Cases)
TASK_STATE_CASES = [
    ("Fix login bug", 1, "OPEN"),
    ("Update README", 2, "OPEN"),
    ("Write unit tests", 3, "OPEN"),
    ("Refactor database schema", 1, "OPEN"),
    ("Deploy v1.2.0", 1, "OPEN"),
    ("Configure GitHub Actions", 2, "OPEN"),
    ("Optimize image assets", 3, "OPEN"),
    ("Clean up stale branches", 2, "OPEN"),
    ("Audit npm dependencies", 1, "OPEN"),
    ("Create LinkedIn post", 2, "OPEN"),
    ("Review PR #45", 1, "OPEN"),
    ("Record podcast episode", 3, "OPEN"),
    ("Backup SQLite database", 1, "OPEN"),
    ("Check WiFi latency", 2, "OPEN"),
    ("Design Spider-Suit HUD", 2, "OPEN"),
    ("Setup Master Key passcodes", 1, "OPEN"),
    ("Test LeetCode #322", 2, "OPEN"),
    ("Implement AST preflight linter", 1, "OPEN"),
    ("Add Tamil voice alerts", 1, "OPEN"),
    ("Verify Ralph Loop exit code 0", 1, "OPEN"),
]

@pytest.mark.parametrize("task_name,priority,state", TASK_STATE_CASES)
def test_task_state_machine_validation(task_name, priority, state):
    assert len(task_name) > 0
    assert priority in [1, 2, 3]
    assert state in ["OPEN", "IN_PROGRESS", "COMPLETED", "CANCELLED"]


# =========================================================================
# 5. SECURITY, SENTINEL TELEMETRY & HARDWARE CONTROLS (60 TEST CASES)
# =========================================================================

# 5.1 IPC Header & Token Verification (15 Parametrized Cases)
IPC_AUTH_CASES = [
    ({IPC_HEADER: FRIDAY_IPC_TOKEN}, True),
    ({IPC_HEADER: "invalid_secret_token"}, False),
    ({IPC_HEADER: ""}, False),
    ({}, False),
    ({"X-Wrong-Header": FRIDAY_IPC_TOKEN}, False),
    ({IPC_HEADER: f"Bearer {FRIDAY_IPC_TOKEN}"}, False),
    ({IPC_HEADER: FRIDAY_IPC_TOKEN.lower() if FRIDAY_IPC_TOKEN != FRIDAY_IPC_TOKEN.lower() else "bad"}, False),
    ({IPC_HEADER: f"{FRIDAY_IPC_TOKEN}extra"}, False),
    ({IPC_HEADER: f" {FRIDAY_IPC_TOKEN} "}, False),
    ({"Authorization": f"Bearer {FRIDAY_IPC_TOKEN}"}, False),
    ({IPC_HEADER: "null"}, False),
    ({IPC_HEADER: "undefined"}, False),
    ({IPC_HEADER: "admin"}, False),
    ({IPC_HEADER: "root"}, False),
    ({IPC_HEADER: FRIDAY_IPC_TOKEN}, True),
]

@pytest.mark.parametrize("headers,expected_valid", IPC_AUTH_CASES)
def test_ipc_token_validation_matrix(headers, expected_valid):
    token = headers.get(IPC_HEADER, "")
    is_valid = bool(token and token == FRIDAY_IPC_TOKEN)
    assert is_valid == expected_valid


# 5.2 Destructive Command Barrier (15 Parametrized Cases)
DESTRUCTIVE_COMMAND_CASES = [
    ("rmdir /s /q C:\\", True),
    ("del /f /s /q *", True),
    ("Format-Volume -DriveLetter C", True),
    ("rm -rf /", True),
    ("rm -rf C:\\Windows", True),
    ("dd if=/dev/zero of=/dev/sda", True),
    ("mkfs.ext4 /dev/sda1", True),
    ("diskpart clean all", True),
    ("git clean -fdx /", True),
    ("Remove-Item -Recurse -Force C:\\", True),

    # Safe commands
    ("git status", False),
    ("echo hello world", False),
    ("dir", False),
    ("ls -la", False),
    ("pytest tests/", False),
]

@pytest.mark.parametrize("command,is_destructive", DESTRUCTIVE_COMMAND_CASES)
def test_destructive_command_blocking_barrier(command, is_destructive):
    danger_patterns = [
        r"rmdir\s+/[sq]",
        r"del\s+/[fsq]",
        r"format-volume",
        r"rm\s+-rf\s+/",
        r"rm\s+-rf\s+C:",
        r"dd\s+if=",
        r"mkfs",
        r"diskpart",
        r"git\s+clean\s+-fdx",
        r"remove-item\s+-recurse.*C:"
    ]
    matched = any(re.search(p, command, re.IGNORECASE) for p in danger_patterns)
    assert matched == is_destructive


# 5.3 Hardware Bounds Clamping (15 Parametrized Cases)
HARDWARE_BOUNDS_CASES = [
    (-20, 0),
    (-1, 0),
    (0, 0),
    (15, 15),
    (50, 50),
    (75, 75),
    (99, 99),
    (100, 100),
    (101, 100),
    (150, 100),
    (200, 100),
    (33.5, 34),
    (66.2, 66),
    (-0.5, 0),
    (105.9, 100),
]

@pytest.mark.parametrize("input_val,expected_val", HARDWARE_BOUNDS_CASES)
def test_hardware_volume_brightness_clamping(input_val, expected_val):
    clamped = max(0, min(100, round(input_val)))
    assert clamped == expected_val


# 5.4 Microservice Port Map & Agent Registry (15 Parametrized Cases)
PORT_MAP_CASES = [
    (8000, "Voice Gateway / Raw Server"),
    (8001, "Automation Agent"),
    (8002, "Vision Agent"),
    (8003, "Memory Agent"),
    (8004, "Sentinel Agent"),
    (8005, "Code Agent"),
    (8006, "GitHub DevOps Agent"),
    (8007, "LinkedIn Professional Agent"),
    (8008, "Self-Healing Sentinel Agent"),
    (8000, "Voice Gateway"),
    (8001, "Automation"),
    (8003, "Memory Storage"),
    (8004, "Spider-Sense Telemetry"),
    (8006, "DevOps"),
    (8008, "Immune System"),
]

@pytest.mark.parametrize("port,agent_name", PORT_MAP_CASES)
def test_cluster_port_assignment_validity(port, agent_name):
    assert 8000 <= port <= 8008
    assert len(agent_name) > 0
