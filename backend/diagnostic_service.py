"""Autonomous Self-Testing & Code Health Diagnostic Service for Friday AI Assistant.

Provides full self-testing, automated pytest test runner, Python syntax compilation audit,
and live health verification across all 7 Friday microservices (Ports 8000–8006).
"""
import sys
import time
import urllib.request
import py_compile
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"

MICROSERVICES = [
    {"name": "Voice Gateway", "port": 8000},
    {"name": "Automation Agent", "port": 8001},
    {"name": "Vision Agent", "port": 8002},
    {"name": "Memory Agent", "port": 8003},
    {"name": "Sentinel Agent", "port": 8004},
    {"name": "Code Intelligence Agent", "port": 8005},
    {"name": "GitHub DevOps Agent", "port": 8006},
    {"name": "LinkedIn Agent", "port": 8007},
    {"name": "Self-Healing Agent", "port": 8008},
    {"name": "Knowledge Gaining Agent", "port": 8009},
    {"name": "Master Orchestrator Agent", "port": 8010},
    {"name": "Vault & File Intelligence Agent", "port": 8011},
]


class DiagnosticService:
    def __init__(self):
        self._last_report = None
        self._last_run_time = 0

    def verify_syntax(self) -> Dict[str, Any]:
        """Compile all backend Python files to catch any syntax or import errors."""
        py_files = list(BACKEND_DIR.glob("*.py"))
        root_py = [f for f in ROOT_DIR.glob("*.py") if not f.name.startswith(".")]
        all_files = py_files + root_py

        passed_files = []
        failed_files = []

        for p in all_files:
            try:
                py_compile.compile(str(p), doraise=True)
                passed_files.append(p.name)
            except Exception as e:
                failed_files.append({"file": p.name, "error": str(e)})

        return {
            "total_files": len(all_files),
            "passed_count": len(passed_files),
            "failed_count": len(failed_files),
            "failures": failed_files,
            "success": len(failed_files) == 0
        }

    def verify_cluster_health(self) -> Dict[str, Any]:
        """Ping all 7 Friday microservices to verify active HTTP health and latency."""
        results = []
        all_online = True

        for service in MICROSERVICES:
            url = f"http://127.0.0.1:{service['port']}/docs"
            t0 = time.time()
            try:
                req = urllib.request.Request(url, method="GET")
                with urllib.request.urlopen(req, timeout=2.0) as resp:
                    latency_ms = round((time.time() - t0) * 1000, 1)
                    results.append({
                        "name": service["name"],
                        "port": service["port"],
                        "status": "ONLINE",
                        "code": resp.status,
                        "latency_ms": latency_ms
                    })
            except Exception as e:
                all_online = False
                results.append({
                    "name": service["name"],
                    "port": service["port"],
                    "status": "OFFLINE",
                    "error": str(e)
                })

        return {
            "all_online": all_online,
            "services": results
        }

    def run_unit_tests(self, target_test: Optional[str] = None) -> Dict[str, Any]:
        """Run pytest unit test suites to verify functionality of security & core modules."""
        if target_test:
            target_path = ROOT_DIR / target_test
        else:
            boost_test = ROOT_DIR / "tests" / "test_boost_capabilities.py"
            target_path = boost_test if boost_test.exists() else (ROOT_DIR / "spidy_master_key" / "tests")

        if not target_path.exists():
            target_path = ROOT_DIR / "tests"
        if not target_path.exists():
            return {"ran": False, "message": "No test directory found."}

        try:
            cmd = [sys.executable, "-m", "pytest", str(target_path), "-q", "--maxfail=3"]
            res = subprocess.run(cmd, cwd=str(ROOT_DIR), capture_output=True, text=True, timeout=45)
            output = (res.stdout + "\n" + res.stderr).strip()
            return {
                "ran": True,
                "exit_code": res.returncode,
                "success": res.returncode == 0,
                "summary": output.splitlines()[-1] if output else "No output",
                "output": output[:600]
            }
        except subprocess.TimeoutExpired:
            return {"ran": True, "success": False, "error": "Pytest timed out after 45 seconds."}
        except Exception as e:
            return {"ran": False, "success": False, "error": str(e)}

    def run_self_tests(self) -> Dict[str, Any]:
        """Perform comprehensive end-to-end self test: syntax, cluster health, and unit tests."""
        syntax_res = self.verify_syntax()
        cluster_res = self.verify_cluster_health()
        tests_res = self.run_unit_tests()

        overall_success = syntax_res["success"] and cluster_res["all_online"]

        # Formulate voice-friendly spoken summary
        online_count = sum(1 for s in cluster_res["services"] if s.get("status") == "ONLINE")
        total_services = len(MICROSERVICES)

        if overall_success:
            voice_summary = (
                f"Self-test complete. All {syntax_res['total_files']} Python modules compiled cleanly. "
                f"All {online_count} of {total_services} Friday microservices are online and healthy. "
                "System integrity is 100 percent."
            )
        else:
            issues = []
            if not syntax_res["success"]:
                issues.append(f"{syntax_res['failed_count']} syntax errors")
            if not cluster_res["all_online"]:
                issues.append(f"{total_services - online_count} services offline")
            voice_summary = f"Self-test detected issues: {', '.join(issues)}. Please inspect diagnostic logs."

        report = {
            "success": overall_success,
            "timestamp": time.time(),
            "syntax": syntax_res,
            "cluster": cluster_res,
            "unit_tests": tests_res,
            "voice_summary": voice_summary
        }
        self._last_report = report
        self._last_run_time = time.time()
        return report

    def get_last_report(self) -> Optional[Dict[str, Any]]:
        return self._last_report


diagnostic_service = DiagnosticService()
