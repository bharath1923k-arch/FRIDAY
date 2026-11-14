"""Unit & Integration Tests for Windows Display Brightness Engine, Endpoints & Tools."""
import pytest
from fastapi.testclient import TestClient

from backend.system_controls import get_current_brightness, set_brightness, _apply_gamma_brightness
from backend.raw_server import app as backend_app
from genai_sdk.raw_server import app as genai_app
from backend.sentinel_agent import app as sentinel_app
from backend.tools import dispatch_tool, TOOL_DECLARATIONS


def test_gamma_ramp_application():
    """Verify Win32 GDI Gamma Ramp applies safely without exceptions."""
    for lvl in [0, 20, 50, 75, 100]:
        ok = _apply_gamma_brightness(lvl)
        assert ok is True, f"Failed applying gamma ramp for level {lvl}"


def test_system_controls_clamping_and_actions():
    """Verify set_brightness handles absolute levels, relative down/up, and clamping."""
    # Set to baseline 50
    res = set_brightness(level=50)
    assert res["success"] is True
    assert res["brightness"] == 50
    assert get_current_brightness()["brightness"] == 50

    # Down 20
    res_down = set_brightness(action="down", delta=20)
    assert res_down["success"] is True
    assert res_down["brightness"] == 30
    assert get_current_brightness()["brightness"] == 30

    # Down excessive (clamps to 0)
    res_zero = set_brightness(action="down", delta=50)
    assert res_zero["brightness"] == 0
    assert get_current_brightness()["brightness"] == 0

    # Up 40
    res_up = set_brightness(action="up", delta=40)
    assert res_up["brightness"] == 40
    assert get_current_brightness()["brightness"] == 40

    # Up excessive (clamps to 100)
    res_hundred = set_brightness(action="up", delta=80)
    assert res_hundred["brightness"] == 100
    assert get_current_brightness()["brightness"] == 100

    # Reset to comfortable 60
    set_brightness(level=60)


def test_backend_raw_server_brightness_api():
    """Verify backend raw_server GET and POST /api/system-brightness endpoints."""
    client = TestClient(backend_app)

    r_get = client.get("/api/system-brightness")
    assert r_get.status_code == 200
    assert "brightness" in r_get.json()

    # POST set level
    r_post = client.post("/api/system-brightness", json={"level": 40})
    assert r_post.status_code == 200
    assert r_post.json()["brightness"] == 40

    # POST relative down
    r_down = client.post("/api/system-brightness", json={"action": "down", "delta": 15})
    assert r_down.status_code == 200
    assert r_down.json()["brightness"] == 25


def test_sentinel_agent_brightness_execution():
    """Verify Sentinel Agent microservice handles brightness commands."""
    client = TestClient(sentinel_app)

    # brightness_down
    res_down = client.post("/api/sentinel/execute", json={"name": "brightness_down", "args": {"delta": 10}})
    assert res_down.status_code == 200
    data = res_down.json()
    assert data["success"] is True
    assert data["execution_result"]["action"] == "down"

    # brightness_up
    res_up = client.post("/api/sentinel/execute", json={"name": "brightness_up", "args": {"delta": 25}})
    assert res_up.status_code == 200
    assert res_up.json()["success"] is True

    # set_brightness
    res_set = client.post("/api/sentinel/execute", json={"name": "set_brightness", "args": {"level": 55}})
    assert res_set.status_code == 200
    assert res_set.json()["execution_result"]["brightness"] == 55


def test_voice_tool_declarations_and_dispatch():
    """Verify Friday voice tool definitions and dispatcher for brightness."""
    declared = {t["name"] for t in TOOL_DECLARATIONS}
    assert "brightness_down" in declared
    assert "brightness_up" in declared
    assert "set_brightness" in declared

    # Test dispatch_tool
    act_down, res_down = dispatch_tool("brightness_down", {"delta": 10})
    assert act_down["action"] == "brightness_down"
    assert res_down["result"] == "ok"

    act_up, res_up = dispatch_tool("brightness_up", {"delta": 20})
    assert act_up["action"] == "brightness_up"
    assert res_up["result"] == "ok"

    act_set, res_set = dispatch_tool("set_brightness", {"level": 60})
    assert act_set["action"] == "set_brightness"
    assert act_set["value"] == 60
    assert res_set["result"] == "ok"
