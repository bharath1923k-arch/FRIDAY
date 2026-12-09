"""Test suite for System Telemetry, High CPU Mitigation, Alert Suppression, and Voice Responsiveness.
"""
import pytest
from backend.hardware_service import get_realtime_system_metrics
from backend.spider_sense import get_spider_sense_status
from run_friday import is_port_in_use


def test_realtime_system_metrics_structure_and_bounds():
    """Verify realtime metrics return cpu, ram, disk, and gpu within valid percentage bounds."""
    metrics = get_realtime_system_metrics()
    assert metrics["success"] is True
    assert "cpu" in metrics and 0.0 <= metrics["cpu"] <= 100.0
    assert "ram" in metrics and 0.0 <= metrics["ram"] <= 100.0
    assert "disk" in metrics and 0.0 <= metrics["disk"] <= 100.0
    assert "gpu" in metrics and 0.0 <= metrics["gpu"] <= 100.0


def test_spider_sense_does_not_alert_for_cpu():
    """Verify that CRITICAL_CPU alerts are removed to eliminate repetitive warning popups/chimes."""
    status = get_spider_sense_status()
    assert status["success"] is True
    alerts = status.get("alerts", [])
    cpu_alerts = [a for a in alerts if a.get("type") == "CRITICAL_CPU"]
    assert len(cpu_alerts) == 0, "CRITICAL_CPU alert must not be generated per user directive"


def test_is_port_in_use_detection():
    """Verify port detection correctly identifies active cluster ports."""
    # Port 8000 (Voice Gateway) is active
    assert is_port_in_use(8000) is True
    # An arbitrary high port should be inactive
    assert is_port_in_use(59999) is False


def test_frontend_vad_and_barge_thresholds():
    """Verify frontend main.js has crisp VAD timing (< 500ms) and low-latency thresholds."""
    with open("frontend/main.js", "r", encoding="utf-8") as f:
        content = f.read()
    assert "SPEECH_END_SILENCE_MS = 300;" in content or "SPEECH_END_SILENCE_MS = 450;" in content
    assert "updateRealtimeSystemTelemetry" in content
    assert "telemetry_metrics" in content
    assert "CRITICAL_CPU" in content


def test_telemetry_hud_placement_in_index_html():
    """Verify that telemetry HUD is located below the top bar in the top-left corner."""
    with open("frontend/index.html", "r", encoding="utf-8") as f:
        html = f.read()

    header_end = html.find("</header>")
    telemetry_pos = html.find('id="realtime-sys-telemetry"')

    assert header_end != -1, "Header element must exist"
    assert telemetry_pos != -1, "realtime-sys-telemetry must exist in DOM"
    assert telemetry_pos > header_end, "realtime-sys-telemetry must be positioned below the top bar (after </header>)"

    assert "realtime-sys-telemetry-corner" in html
    assert "sys-metric-stack" in html
    assert "flex-direction: column" in html
    assert 'id="metric-cpu-val"' in html
    assert 'id="metric-ram-val"' in html
    assert 'id="metric-disk-val"' in html
    assert 'id="metric-gpu-val"' in html
