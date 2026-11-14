"""Unit & Integration Tests for SystemInputService & User Concern Gating."""
import time
import pytest
from unittest.mock import patch, MagicMock

from backend.system_input_service import SystemInputService
from backend.tools import dispatch_tool


@pytest.fixture
def input_service():
    """Create a fresh isolated SystemInputService instance for testing."""
    return SystemInputService(ttl_seconds=5.0)


def test_stage_typing_action_pending_confirmation(input_service):
    """Verify that staging a typing request mandates user confirmation and does not execute."""
    res = input_service.stage_typing_action(
        text="Hello world from Friday",
        target_app="Notepad",
        user_confirmed=False
    )
    assert res["success"] is True
    assert res["status"] == "PENDING_USER_CONFIRMATION"
    assert "action_id" in res
    assert res["action_id"].startswith("AUTH-TYPE-")
    assert res["requires_user_confirmation"] is True
    assert "Notepad" in res["target"]
    assert "Hello world" in res["text_preview"]

    # Verify action is in pending list
    pending = input_service.list_pending_actions()
    assert any(a["action_id"] == res["action_id"] for a in pending)


def test_dangerous_command_blocked(input_service):
    """Verify that destructive shell commands are blocked by security checks."""
    res = input_service.stage_typing_action(
        text="format C: /fs:NTFS",
        target_app="cmd.exe"
    )
    assert res["success"] is False
    assert res.get("blocked") is True
    assert "Security restriction" in res["error"]


def test_cancel_action(input_service):
    """Verify that an action can be safely cancelled by the user."""
    res = input_service.stage_typing_action(text="Test cancel text")
    action_id = res["action_id"]

    cancel_res = input_service.cancel_action(action_id)
    assert cancel_res["success"] is True
    assert cancel_res["status"] == "CANCELLED"
    assert cancel_res["action_id"] == action_id

    # Verify it is no longer pending
    pending = input_service.list_pending_actions()
    assert not any(a["action_id"] == action_id for a in pending)


@patch("backend.system_input_service.focus_window")
@patch("pyautogui.click")
@patch("pyautogui.typewrite")
@patch("pyautogui.press")
def test_confirm_and_execute_mocked(mock_press, mock_typewrite, mock_click, mock_focus, input_service):
    """Verify that explicit user confirmation triggers the execution pipeline."""
    mock_focus.return_value = {"success": True, "message": "Focused"}

    stage_res = input_service.stage_typing_action(
        text="print('Confirmed execution')",
        target_app="VS Code",
        x=500,
        y=400,
        press_key_after="enter",
        user_confirmed=False
    )
    action_id = stage_res["action_id"]

    # Execute with explicit user_confirmed=True
    exec_res = input_service.confirm_and_execute(action_id=action_id, user_confirmed=True)
    assert exec_res["success"] is True
    assert exec_res["status"] == "COMPLETED"
    assert exec_res["action_id"] == action_id
    assert exec_res["chars_typed"] == len("print('Confirmed execution')")

    mock_focus.assert_called_once_with("VS Code")
    mock_click.assert_called_once_with(500, 400)


def test_confirm_without_user_confirmation_fails(input_service):
    """Verify that attempting execution without user confirmation fails."""
    stage_res = input_service.stage_typing_action(text="Some text")
    action_id = stage_res["action_id"]

    exec_res = input_service.confirm_and_execute(action_id=action_id, user_confirmed=False)
    assert exec_res["success"] is False
    assert "User confirmation rejected" in exec_res["error"]


def test_expired_action_rejected():
    """Verify that actions past TTL are purged and cannot be executed."""
    fast_service = SystemInputService(ttl_seconds=0.1)
    stage_res = fast_service.stage_typing_action(text="Expire test")
    action_id = stage_res["action_id"]

    time.sleep(0.2)
    exec_res = fast_service.confirm_and_execute(action_id=action_id, user_confirmed=True)
    assert exec_res["success"] is False
    assert "expired" in exec_res["error"]


@patch("pyautogui.typewrite")
def test_tools_dispatch_integration(mock_typewrite):
    """Verify full end-to-end tool dispatching via backend/tools.py."""
    # 1. Stage via dispatch_tool
    _, stage_res = dispatch_tool("type_anywhere_with_confirmation", {
        "text": "Hello tool dispatch",
        "target_app": "Notepad"
    })
    assert stage_res["success"] is True
    assert stage_res["status"] == "PENDING_USER_CONFIRMATION"
    action_id = stage_res["action_id"]

    # 2. Confirm via dispatch_tool
    _, confirm_res = dispatch_tool("confirm_system_typing", {
        "action_id": action_id
    })
    assert confirm_res["success"] is True
    assert confirm_res["status"] == "COMPLETED"
    assert confirm_res["chars_typed"] == len("Hello tool dispatch")


def test_tools_dispatch_cancellation():
    """Verify cancellation tool dispatch."""
    _, stage_res = dispatch_tool("type_anywhere_with_confirmation", {
        "text": "Will cancel this"
    })
    action_id = stage_res["action_id"]

    _, cancel_res = dispatch_tool("cancel_system_typing", {
        "action_id": action_id
    })
    assert cancel_res["success"] is True
    assert cancel_res["status"] == "CANCELLED"


def test_rest_endpoints_pending_confirm_cancel():
    """Verify REST API endpoints for HUD 1-click authorization and cancellation."""
    from fastapi.testclient import TestClient
    from backend.raw_server import app
    from backend.system_input_service import system_input_service

    client = TestClient(app)

    # Authenticate session
    unlock_res = client.post("/api/auth/master-key-unlock")
    token = unlock_res.json().get("session_token", "")
    auth_headers = {"X-Spidy-Session": token} if token else {}

    # Stage an action directly in service
    stage_res = system_input_service.stage_typing_action(
        text="Testing REST endpoints",
        target_app="Notepad"
    )
    action_id = stage_res["action_id"]

    # 1. Test GET /api/automation/typing/pending
    get_res = client.get("/api/automation/typing/pending", headers=auth_headers)
    assert get_res.status_code == 200
    pending_list = get_res.json().get("pending_actions", [])
    assert any(a["action_id"] == action_id for a in pending_list)

    # 2. Test POST /api/automation/typing/cancel
    cancel_res = client.post("/api/automation/typing/cancel", json={"action_id": action_id}, headers=auth_headers)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["success"] is True
    assert cancel_res.json()["status"] == "CANCELLED"

    # 3. Test POST /api/automation/typing/confirm with new staged action
    stage2 = system_input_service.stage_typing_action(text="REST confirm test")
    action2_id = stage2["action_id"]

    with patch("pyautogui.typewrite"):
        confirm_res = client.post("/api/automation/typing/confirm", json={"action_id": action2_id}, headers=auth_headers)
        assert confirm_res.status_code == 200
        assert confirm_res.json()["success"] is True
        assert confirm_res.json()["status"] == "COMPLETED"


