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


@patch("pyautogui.moveTo")
def test_move_cursor_explicit_and_smooth(mock_moveTo, input_service):
    """Verify cursor movement with explicit coordinates and smoothing."""
    res = input_service.move_cursor(x=450, y=320, smooth=True)
    assert res["success"] is True
    assert res["x"] == 450
    assert res["y"] == 320
    assert res["smooth"] is True
    mock_moveTo.assert_called_once_with(450, 320, duration=0.25)


@patch("pyautogui.moveTo")
def test_move_cursor_with_vision_grounding(mock_moveTo, input_service):
    """Verify cursor movement using Gemini Vision coordinate grounding."""
    with patch.object(input_service, "locate_target_via_vision", return_value=(800, 600)):
        res = input_service.move_cursor(target_description="search bar icon", smooth=False)
        assert res["success"] is True
        assert res["x"] == 800
        assert res["y"] == 600
        assert res["grounded_by_vision"] is True
        mock_moveTo.assert_called_once_with(800, 600, duration=0.0)


@patch("pyautogui.moveTo")
@patch("pyautogui.click")
@patch("pyautogui.doubleClick")
@patch("pyautogui.rightClick")
def test_click_target_variations(mock_right, mock_double, mock_click, mock_move, input_service):
    """Verify single, double, and right click executions."""
    # 1. Single click
    res1 = input_service.click_target(x=100, y=150, click_type="single")
    assert res1["success"] is True
    assert res1["click_type"] == "single"
    mock_click.assert_called_once_with(100, 150)

    # 2. Double click (in-depth folder navigation / open)
    res2 = input_service.click_target(x=200, y=250, click_type="double")
    assert res2["success"] is True
    assert res2["click_type"] == "double"
    mock_double.assert_called_once_with(200, 250)

    # 3. Right click (context menus)
    res3 = input_service.click_target(x=300, y=350, click_type="right")
    assert res3["success"] is True
    assert res3["click_type"] == "right"
    mock_right.assert_called_once_with(300, 350)


@patch("pyautogui.scroll")
@patch("pyautogui.moveTo")
@patch("pyautogui.press")
@patch("pyautogui.size", return_value=(1920, 1080))
def test_scroll_screen(mock_size, mock_press, mock_move, mock_scroll, input_service):
    """Verify screen scrolling up and down with coordinates, auto-centering, and wheel delta."""
    # Scroll down (no coordinates provided -> auto-centers to 960, 540)
    res_down = input_service.scroll_screen(direction="down", amount=5)
    assert res_down["success"] is True
    assert res_down["direction"] == "down"
    assert res_down["x"] == 960
    assert res_down["y"] == 540
    mock_move.assert_called_with(960, 540, duration=0.08)
    mock_scroll.assert_called_with(-1250)
    mock_press.assert_called_with("pagedown")

    # Scroll up with targeting
    res_up = input_service.scroll_screen(direction="up", amount=3, x=500, y=500)
    assert res_up["success"] is True
    assert res_up["direction"] == "up"
    assert res_up["x"] == 500
    assert res_up["y"] == 500
    mock_move.assert_called_with(500, 500, duration=0.08)
    mock_scroll.assert_called_with(750)


@patch("pyautogui.hotkey")
@patch("pyautogui.typewrite")
@patch("pyautogui.press")
def test_open_windows_search(mock_press, mock_type, mock_hotkey, input_service):
    """Verify triggering Windows Search (Win + S) and typing a query."""
    res = input_service.open_windows_search(query="Spotify", press_enter=True)
    assert res["success"] is True
    assert res["query"] == "Spotify"
    assert res["pressed_enter"] is True
    mock_hotkey.assert_called_once_with("win", "s")
    mock_type.assert_called_once_with("Spotify", interval=0.03)
    mock_press.assert_called_once_with("enter")


def test_open_or_focus_folder_local_and_vision(input_service):
    """Verify opening folders via path or vision grounding."""
    # 1. Existing local directory
    with patch("os.startfile") as mock_start:
        res = input_service.open_or_focus_folder("d:\\Voice Assisstant")
        assert res["success"] is True
        mock_start.assert_called_once()

    # 2. Vision fallback for on-screen folder icon
    with patch.object(input_service, "locate_target_via_vision", return_value=(400, 500)):
        with patch.object(input_service, "click_target", return_value={"success": True}):
            res2 = input_service.open_or_focus_folder("non_existent_folder_name_xyz")
            assert res2["success"] is True
            assert res2["method"] == "vision_double_click"
            assert res2["coordinates"] == (400, 500)


def test_tools_dispatch_input_automations():
    """Verify dispatch_tool routing for move_cursor, click_target, scroll_screen, open_windows_search."""
    with patch("pyautogui.moveTo"), patch("pyautogui.click"), patch("pyautogui.scroll"), patch("pyautogui.hotkey"):
        # move_cursor
        _, mv_res = dispatch_tool("move_cursor", {"x": 100, "y": 200})
        assert mv_res["success"] is True
        assert mv_res["x"] == 100

        # click_target
        _, clk_res = dispatch_tool("click_target", {"x": 150, "y": 250, "click_type": "double"})
        assert clk_res["success"] is True
        assert clk_res["click_type"] == "double"

        # scroll_screen
        _, sc_res = dispatch_tool("scroll_screen", {"direction": "down", "amount": 4})
        assert sc_res["success"] is True

        # open_windows_search
        _, ws_res = dispatch_tool("open_windows_search", {"query": "Notepad"})
        assert ws_res["success"] is True

        # open_or_focus_folder
        with patch("os.startfile"):
            _, f_res = dispatch_tool("open_or_focus_folder", {"folder_name_or_path": "d:\\Voice Assisstant"})
            assert f_res["success"] is True


def test_fast_lexer_scroll_search_folder():
    """Verify DFA lexical matching for 0ms voice command execution."""
    from backend.fast_command_lexer import FastCommandLexer
    lexer = FastCommandLexer()

    # Scroll down
    t1, a1, _ = lexer.match("scroll down")
    assert t1 == "scroll_screen"
    assert a1["direction"] == "down"

    # Scroll up with prefix
    t2, a2, _ = lexer.match("Friday, scroll up please")
    assert t2 == "scroll_screen"
    assert a2["direction"] == "up"

    # Open windows search
    t3, a3, _ = lexer.match("open search in windows")
    assert t3 == "open_windows_search"

    # Open windows search with query
    t4, a4, _ = lexer.match("search in windows for calculator")
    assert t4 == "open_windows_search"
    assert a4.get("query") == "calculator"
    assert a4.get("press_enter") is True

    # Move to specific movie folder
    t5, a5, _ = lexer.match("move to the specific movie folder")
    assert t5 == "open_or_focus_folder"
    assert a5.get("folder_name_or_path") == "movie"

    # User's exact live utterances
    t6, a6, _ = lexer.match("Perfect. Can you scroll down?")
    assert t6 == "scroll_screen"
    assert a6["direction"] == "down"

    t7, a7, _ = lexer.match("Then scroll down.")
    assert t7 == "scroll_screen"
    assert a7["direction"] == "down"

    t8, a8, _ = lexer.match("down")
    assert t8 == "scroll_screen"
    assert a8["direction"] == "down"

    t9, a9, _ = lexer.match("Yeah. Move to the second tab.")
    assert t9 == "switch_browser_tab"
    assert a9.get("direction") == "second"

    t10, a10, _ = lexer.match("Move to next")
    assert t10 == "switch_browser_tab"
    assert a10.get("direction") == "next"

    # Phonetic STT typo resilience
    t11, a11, _ = lexer.match("can you sroll down little bit")
    assert t11 == "scroll_screen"
    assert a11["direction"] == "down"


def test_core_voice_tools_include_deep_input_automations():
    """Verify that Gemini Live core voice tools declare deep input automation tools."""
    from backend.raw_server import CORE_VOICE_TOOL_NAMES, build_live_config
    required_tools = {
        "scroll_screen", "move_cursor", "click_target",
        "open_windows_search", "open_or_focus_folder",
        "type_anywhere_with_confirmation", "confirm_system_typing", "cancel_system_typing"
    }
    for tool_name in required_tools:
        assert tool_name in CORE_VOICE_TOOL_NAMES, f"Tool '{tool_name}' must be declared in CORE_VOICE_TOOL_NAMES"

    config = build_live_config()
    live_func_names = {f.name for f in config.tools[0].function_declarations}
    for tool_name in required_tools:
        assert tool_name in live_func_names, f"Tool '{tool_name}' must be passed to Gemini Live function declarations"


def test_switch_tab_numeric_tab_indexing():
    """Verify switch_tab supports numeric tab indexing (e.g. 'second' -> tab 2)."""
    from backend.web_controller import switch_tab
    with patch("backend.web_controller.focus_window_by_keywords"), patch("ctypes.windll.user32.keybd_event"):
        res = switch_tab("second")
        assert "tab 2" in res

        res_next = switch_tab("next")
        assert "next tab" in res_next


def test_fast_lexer_typing_commands():
    """Verify DFA lexical matching for instantaneous voice typing commands."""
    from backend.fast_command_lexer import FastCommandLexer
    lexer = FastCommandLexer()

    # 1. Just type with STT internal punctuation
    t1, a1, ack1 = lexer.match("Can you type? YouTube. Don't enter, just type.")
    assert t1 == "type_anywhere_with_confirmation"
    assert a1["text"] == "YouTube"
    assert a1["user_confirmed"] is True
    assert a1["clear_first"] is False

    t2, a2, _ = lexer.match("Can you type YouTube?")
    assert t2 == "type_anywhere_with_confirmation"
    assert a2["text"] == "YouTube"
    assert a2["user_confirmed"] is True

    t3, a3, _ = lexer.match("type YouTube")
    assert t3 == "type_anywhere_with_confirmation"
    assert a3["text"] == "YouTube"

    # 2. Clear and type
    t4, a4, _ = lexer.match("Yeah. Can you clear that and type? Instagram.")
    assert t4 == "type_anywhere_with_confirmation"
    assert a4["text"] == "Instagram"
    assert a4["clear_first"] is True
    assert a4["user_confirmed"] is True

    t5, a5, _ = lexer.match("Can you clear that and type Instagram")
    assert t5 == "type_anywhere_with_confirmation"
    assert a5["text"] == "Instagram"
    assert a5["clear_first"] is True

    # 3. Clear only
    t6, a6, _ = lexer.match("Can you clear the already typed message and type freshly?")
    assert t6 == "type_anywhere_with_confirmation"
    assert a6.get("text") == ""
    assert a6["clear_first"] is True

    t7, a7, _ = lexer.match("Can you clear that and type freshly?")
    assert t7 == "type_anywhere_with_confirmation"
    assert a7.get("text") == ""
    assert a7["clear_first"] is True

    t8, a8, _ = lexer.match("Clear that")
    assert t8 == "type_anywhere_with_confirmation"
    assert a8.get("text") == ""
    assert a8["clear_first"] is True

    # 4. Tamil typing commands
    t9, a9, _ = lexer.match("இதை கிளியர் பண்ணிட்டு Instagram டைப் பண்ணு")
    assert t9 == "type_anywhere_with_confirmation"
    assert a9["text"] == "Instagram"
    assert a9["clear_first"] is True

    t10, a10, _ = lexer.match("இதை கிளியர் பண்ணு")
    assert t10 == "type_anywhere_with_confirmation"
    assert a10.get("text") == ""
    assert a10["clear_first"] is True

    t11, a11, _ = lexer.match("YouTube டைப் பண்ணு")
    assert t11 == "type_anywhere_with_confirmation"
    assert a11["text"] == "YouTube"
    assert a11["clear_first"] is False


def test_system_input_service_clear_first_execution():
    """Verify system_input_service executes clear_first hotkey sequences."""
    input_service = SystemInputService()

    with patch("pyautogui.hotkey") as mock_hotkey, \
         patch("pyautogui.press") as mock_press, \
         patch("pyautogui.typewrite") as mock_typewrite, \
         patch("backend.web_controller.is_active_window_friday_ui", return_value=False):

        # Clear only
        res_clear = input_service.stage_typing_action(
            text="",
            user_confirmed=True,
            clear_first=True
        )
        assert res_clear["success"] is True
        assert res_clear["dispatch_method"] == "cleared_only"
        mock_hotkey.assert_any_call("ctrl", "a")
        mock_press.assert_any_call("backspace")

        # Clear and type
        res_type = input_service.stage_typing_action(
            text="Instagram",
            user_confirmed=True,
            clear_first=True
        )
        assert res_type["success"] is True
        mock_typewrite.assert_called_with("Instagram", interval=0.05)





