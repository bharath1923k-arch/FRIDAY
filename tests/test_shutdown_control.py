import pytest
import datetime
import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.system_service import (
    get_system_time,
    get_system_shutdown_status,
    schedule_system_shutdown,
    cancel_system_shutdown
)

def test_get_system_time():
    res = get_system_time()
    assert res["success"] is True
    assert "time" in res
    assert "date" in res
    assert "timestamp" in res
    assert isinstance(res["hour"], int)
    assert isinstance(res["minute"], int)

def test_shutdown_cycle_and_abort(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from backend import system_service

    monkeypatch.setattr(system_service, "SHUTDOWN_STATE_FILE", tmp_path / "shutdown.json")
    monkeypatch.setattr(
        system_service.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="", stderr=""),
    )
    # 1. Cancel any active shutdown first
    cancel_res = cancel_system_shutdown()
    assert cancel_res["success"] is True
    assert cancel_res["active"] is False

    # 2. Check status is inactive
    status = get_system_shutdown_status()
    assert status["success"] is True
    assert status["active"] is False

    # 3. Schedule a test shutdown for 3600 seconds
    sched_res = schedule_system_shutdown(seconds=3600, reason="Test Shutdown Verification")
    assert sched_res["success"] is True
    assert sched_res["active"] is True
    assert sched_res["remaining_seconds"] == 3600

    # 4. Check status reports active
    status_active = get_system_shutdown_status()
    assert status_active["success"] is True
    assert status_active["active"] is True
    assert status_active["remaining_seconds"] > 3500

    # 5. Immediately abort the test shutdown
    abort_res = cancel_system_shutdown()
    assert abort_res["success"] is True
    assert abort_res["active"] is False

    # 6. Verify status is inactive again
    status_after = get_system_shutdown_status()
    assert status_after["active"] is False
