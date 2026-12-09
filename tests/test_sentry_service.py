"""Unit and integration tests for E.D.I.T.H. Vision Sentry & Intruder Defense."""
import time
import pytest
from fastapi.testclient import TestClient
from backend.sentry_service import SentryService
from backend.vision_agent import app as vision_app
from backend.tools import dispatch_tool


@pytest.fixture
def sentry_test_instance(tmp_path):
    db_file = tmp_path / "test_sentry.db"
    return SentryService(db_path=db_file)


def test_sentry_arm_disarm_and_status(sentry_test_instance):
    """Verify state transitions between DISARMED and ARMED."""
    assert sentry_test_instance.state == "DISARMED"
    
    # Arm
    res_arm = sentry_test_instance.arm()
    assert res_arm["success"] is True
    assert res_arm["status"] == "ARMED"
    assert sentry_test_instance.get_status()["is_armed"] is True

    # Disarm
    res_disarm = sentry_test_instance.disarm()
    assert res_disarm["success"] is True
    assert res_disarm["status"] == "DISARMED"
    assert sentry_test_instance.get_status()["is_armed"] is False


def test_sentry_event_logging(sentry_test_instance):
    """Verify persisting sentry audit detections into SQLite."""
    sentry_test_instance.log_event(
        event_type="UNAUTHORIZED_TEST_PRESENCE",
        confidence=0.88,
        snapshot_path="/test/path/alert.jpg",
        details="Unauthorized intruder simulation.",
        locked=True
    )

    events = sentry_test_instance.get_recent_events(limit=5)
    assert len(events) == 1
    assert events[0]["event_type"] == "UNAUTHORIZED_TEST_PRESENCE"
    assert events[0]["confidence"] == 0.88
    assert events[0]["locked_system"] == 1


def test_sentry_trigger_intruder_lockout(sentry_test_instance, monkeypatch):
    """Verify intruder detection triggers audit event and lock sequence."""
    # Mock ctypes lock to avoid locking testing host screen during automated test
    mock_locked = []
    if hasattr(sentry_test_instance, "trigger_intruder_lockout"):
        import ctypes
        monkeypatch.setattr(ctypes.windll.user32, "LockWorkStation", lambda: mock_locked.append(True) or 1)

    fake_face = {"confidence": 0.92, "face_detected": True, "is_master": False, "identity": "Unknown"}
    res = sentry_test_instance.trigger_intruder_lockout(fake_face)
    assert res["intruder_alert"] is True
    assert res["locked"] is True
    assert len(mock_locked) == 1
    assert sentry_test_instance.state == "INTRUDER_LOCKOUT"


def test_sentry_fastapi_endpoints():
    """Verify Vision Agent REST endpoints on Port 8002."""
    client = TestClient(vision_app)
    
    # Arm
    arm_res = client.post("/api/vision/sentry/arm")
    assert arm_res.status_code == 200
    assert arm_res.json()["status"] == "ARMED"

    # Status
    status_res = client.get("/api/vision/sentry/status")
    assert status_res.status_code == 200
    assert status_res.json()["sentry"]["is_armed"] is True

    # Disarm
    disarm_res = client.post("/api/vision/sentry/disarm")
    assert disarm_res.status_code == 200
    assert disarm_res.json()["status"] == "DISARMED"


def test_sentry_voice_tool_dispatch():
    """Verify Gemini Live voice tools dispatch sentry commands."""
    # Arm
    _, r_arm = dispatch_tool("arm_sentry_mode", {})
    assert r_arm["result"] == "ok"
    assert r_arm["sentry"]["status"] == "ARMED"

    # Status
    _, r_status = dispatch_tool("get_sentry_status", {})
    assert r_status["result"] == "ok"
    assert r_status["sentry_status"]["is_armed"] is True

    # Disarm
    _, r_disarm = dispatch_tool("disarm_sentry_mode", {})
    assert r_disarm["result"] == "ok"
    assert r_disarm["sentry"]["status"] == "DISARMED"
