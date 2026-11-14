"""Unit tests for Friday Self-Diagnostics and Core Services."""
import pytest
from backend.diagnostic_service import diagnostic_service

def test_syntax_verification():
    """Verify that all Python files in backend and root compile cleanly without syntax errors."""
    res = diagnostic_service.verify_syntax()
    assert res["success"] is True, f"Syntax errors found: {res['failures']}"
    assert res["passed_count"] > 20

def test_cluster_health_structure():
    """Verify that cluster health scanner tracks all Friday microservices (ports 8000-8007)."""
    res = diagnostic_service.verify_cluster_health()
    assert res is not None
    assert "services" in res
    assert len(res["services"]) >= 8
    ports = [s["port"] for s in res["services"]]
    assert 8000 in ports
    assert 8007 in ports

def test_self_diagnostics_report():
    """Verify that self test suite executes and generates report."""
    report = diagnostic_service.run_self_tests()
    assert report is not None
    assert "syntax" in report
    assert "cluster" in report
    assert "voice_summary" in report
    assert isinstance(report["success"], bool)
