"""Unit and integration tests for Autonomous VAPT Reconnaissance Engine and Cyber HUD."""
import pytest
import asyncio
from pathlib import Path
from fastapi.testclient import TestClient
from backend.vapt_service import VAPTService
from backend.career_agent import app as career_app
from backend.raw_server import app as gateway_app
from backend.tools import dispatch_tool


@pytest.fixture
def vapt_test_instance(tmp_path):
    reports_dir = tmp_path / "vapt_reports"
    return VAPTService(reports_dir=reports_dir)


def test_vapt_port_scanner(vapt_test_instance):
    """Verify asynchronous TCP port scanning against localhost."""
    # Scan a small set of ports on localhost
    ports = asyncio.run(vapt_test_instance.scan_open_ports("127.0.0.1", ports=[80, 443, 8000, 8080], timeout=0.2))
    assert isinstance(ports, list)
    for p in ports:
        assert "port" in p
        assert "service" in p
        assert p["state"] == "OPEN"


def test_vapt_security_headers_audit(vapt_test_instance, monkeypatch):
    """Verify detection of missing OWASP security headers and CORS wildcard."""
    # Mock urllib.request.urlopen to return mock headers
    class MockResponse:
        def __init__(self):
            self.headers = {
                "server": "Apache/2.4.41 (Ubuntu)",
                "access-control-allow-origin": "*"
            }
            self.status = 200
        def __enter__(self):
            return self
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass

    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=None, context=None: MockResponse())

    res = vapt_test_instance.audit_security_headers("https://vulnerable-test.com")
    assert res["success"] is True
    assert "Strict-Transport-Security" in res["missing_headers"]
    assert "Content-Security-Policy" in res["missing_headers"]
    
    # Check findings
    findings = [f["vulnerability"] for f in res["findings"]]
    assert any("Permissive Wildcard Access-Control-Allow-Origin" in f for f in findings)
    assert any("Server Banner Information Leakage" in f for f in findings)


def test_vapt_execute_recon_and_report_generation(vapt_test_instance, monkeypatch):
    """Verify full end-to-end VAPT audit deliverable generation and CVSS scoring."""
    # Mock network calls
    async def mock_ports(host, ports=None, timeout=0.6):
        return [
            {"port": 443, "service": "HTTPS", "state": "OPEN", "risk": "INFO"},
            {"port": 445, "service": "SMB", "state": "OPEN", "risk": "HIGH"}
        ]
    monkeypatch.setattr(vapt_test_instance, "scan_open_ports", mock_ports)

    def mock_audit(url):
        return {
            "success": True,
            "target_url": url,
            "findings": [
                {"vulnerability": "Missing Content-Security-Policy", "severity": "HIGH", "description": "XSS risk", "remediation": "Add CSP"}
            ]
        }
    monkeypatch.setattr(vapt_test_instance, "audit_security_headers", mock_audit)

    recon = asyncio.run(vapt_test_instance.execute_vapt_recon("test-target.org"))
    assert recon["success"] is True
    assert recon["target"] == "test-target.org"
    assert recon["overall_risk"] in ["HIGH", "CRITICAL"]
    assert Path(recon["report_path"]).exists()
    assert "Vulnerability Assessment & Penetration Testing (VAPT) Report" in recon["report_markdown"]


def test_vapt_fastapi_rest_endpoint(monkeypatch):
    """Verify Career Agent REST endpoint POST /api/career/vapt/scan."""
    from backend import vapt_service as v_mod
    
    async def mock_execute(target_host):
        return {
            "success": True,
            "scan_id": "vapt_mock_123",
            "target": target_host,
            "overall_risk": "MEDIUM",
            "findings_count": 2
        }
    monkeypatch.setattr(v_mod.vapt_service, "execute_vapt_recon", mock_execute)

    client = TestClient(career_app)
    res = client.post("/api/career/vapt/scan", json={"target_host": "sec-target.local"})
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert res.json()["target"] == "sec-target.local"


def test_vapt_voice_tool_dispatch(monkeypatch):
    """Verify Gemini Live voice tool dispatch for run_vapt_recon_scan."""
    from backend import vapt_service as v_mod
    
    async def mock_execute(target_host):
        return {
            "success": True,
            "scan_id": "vapt_voice_test",
            "target": target_host,
            "overall_risk": "LOW"
        }
    monkeypatch.setattr(v_mod.vapt_service, "execute_vapt_recon", mock_execute)

    _, res = dispatch_tool("run_vapt_recon_scan", {"target_host": "example.com"})
    assert res["result"] == "ok"
    assert res["vapt_audit"]["success"] is True


def test_cyber_hud_served_by_gateway():
    """Verify /hud and /cyber_hud routes return 200 OK with HTML content."""
    client = TestClient(gateway_app)
    res = client.get("/hud")
    assert res.status_code == 200
    assert "FRIDAY // CYBER HUD" in res.text
    assert "canvas3d" in res.text

    res2 = client.get("/cyber_hud")
    assert res2.status_code == 200
    assert "FRIDAY // CYBER HUD" in res2.text
