import pytest
import asyncio
import time
from unittest.mock import patch, MagicMock
from backend.app_finder import (
    is_friday_interface_window,
    restore_and_focus_window,
    focus_window_by_keywords_on_default,
    _automate_file_explorer,
    _automate_discord,
    DEDICATED_APP_AUTOMATORS,
    launch_application
)
from backend.raw_server import dispatch_tool_via_agent_cluster

def test_friday_interface_window_is_shielded():
    """Verify that Friday UI windows are strictly identified as shielded."""
    friday_win1 = {"hwnd": 12345, "title": "Spider-Suit OS · Friday AI Voice Assistant - Google Chrome", "class": "Chrome_WidgetWin_1"}
    friday_win2 = {"hwnd": 12346, "title": "Spider-Suit OS v3.0", "class": "Chrome_WidgetWin_1"}
    friday_win3 = {"hwnd": 12347, "title": "http://127.0.0.1:8000 - Friday", "class": "Chrome_WidgetWin_1"}
    non_friday_win = {"hwnd": 99999, "title": "Friends - Discord", "class": "Chrome_WidgetWin_1"}

    assert is_friday_interface_window(friday_win1) is True
    assert is_friday_interface_window(friday_win2) is True
    assert is_friday_interface_window(friday_win3) is True
    assert is_friday_interface_window(non_friday_win) is False

def test_focus_by_keywords_never_matches_friday_ui_for_discord():
    """Verify that looking for Discord with class Chrome_WidgetWin_1 never grabs Google Chrome."""
    mock_windows = [
        {"hwnd": 1001, "pid": 500, "title": "Spider-Suit OS · Friday AI Voice Assistant - Google Chrome", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "chrome.exe"},
        {"hwnd": 1002, "pid": 501, "title": "Google - Google Chrome", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "chrome.exe"},
        {"hwnd": 1003, "pid": 502, "title": "Visual Studio Code", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "code.exe"},
    ]
    with patch("backend.app_finder.get_windows_on_default_desktop", return_value=mock_windows):
        # Searching for Discord should return False, NOT match Chrome
        found = focus_window_by_keywords_on_default(
            keywords=["Discord", "Friends - Discord"],
            window_classes=["Chrome_WidgetWin_1"],
            expected_process_names=["discord.exe"]
        )
        assert found is False

def test_focus_by_keywords_matches_discord_when_process_is_discord():
    """Verify that Discord window with Chrome_WidgetWin_1 is matched when process is discord.exe."""
    mock_windows = [
        {"hwnd": 1001, "pid": 500, "title": "Spider-Suit OS · Friday AI Voice Assistant - Google Chrome", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "chrome.exe"},
        {"hwnd": 2001, "pid": 900, "title": "#general | Server - Discord", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "discord.exe"},
    ]
    with patch("backend.app_finder.get_windows_on_default_desktop", return_value=mock_windows):
        with patch("backend.app_finder.restore_and_focus_window", return_value=True) as mock_focus:
            found = focus_window_by_keywords_on_default(
                keywords=["Discord"],
                window_classes=["Chrome_WidgetWin_1"],
                expected_process_names=["discord.exe"]
            )
            assert found is True
            mock_focus.assert_called_once_with(2001)

def test_file_explorer_single_instance_elevates_existing_window():
    """Verify that File Explorer does NOT launch a new instance when one is already open."""
    mock_windows = [
        {"hwnd": 3001, "pid": 13956, "title": "Documents - File Explorer", "class": "CabinetWClass", "visible": True, "pname": "explorer.exe"},
    ]
    with patch("backend.app_finder.get_windows_on_default_desktop", return_value=mock_windows):
        with patch("backend.app_finder.launch_win32_process_on_interactive_desktop") as mock_launch:
            with patch("backend.app_finder.restore_and_focus_window", return_value=True) as mock_focus:
                ok, msg = _automate_file_explorer()
                assert ok is True
                assert "brought File Explorer to the front" in msg
                mock_focus.assert_called_once_with(3001)
                mock_launch.assert_not_called()

def test_file_explorer_spawns_once_when_none_open():
    """Verify that File Explorer launches once if no window is currently open."""
    # First call: no windows. Second call (polling): window appears
    wins_empty = []
    wins_opened = [
        {"hwnd": 3002, "pid": 13956, "title": "Home - File Explorer", "class": "CabinetWClass", "visible": True, "pname": "explorer.exe"}
    ]
    call_count = 0
    def mock_get_windows():
        nonlocal call_count
        call_count += 1
        return wins_empty if call_count == 1 else wins_opened

    with patch("backend.app_finder.get_windows_on_default_desktop", side_effect=mock_get_windows):
        with patch("backend.app_finder.launch_win32_process_on_interactive_desktop", return_value=(True, 1234)) as mock_launch:
            with patch("backend.app_finder.restore_and_focus_window", return_value=True) as mock_focus:
                ok, msg = _automate_file_explorer()
                assert ok is True
                mock_launch.assert_called_once_with("explorer.exe")
                mock_focus.assert_called_with(3002)

def test_dedicated_app_automators_contains_file_explorer_and_edge():
    """Verify File Explorer and Microsoft Edge aliases are registered in DEDICATED_APP_AUTOMATORS."""
    from backend.app_finder import _automate_edge
    assert "file explorer" in DEDICATED_APP_AUTOMATORS
    assert "explorer" in DEDICATED_APP_AUTOMATORS
    assert "files" in DEDICATED_APP_AUTOMATORS
    assert "edge" in DEDICATED_APP_AUTOMATORS
    assert "microsoft edge" in DEDICATED_APP_AUTOMATORS
    assert "msedge" in DEDICATED_APP_AUTOMATORS
    assert DEDICATED_APP_AUTOMATORS["microsoft edge"] == _automate_edge

def test_edge_single_instance_elevates_existing_window():
    """Verify that Microsoft Edge does NOT launch a new instance when one is already open."""
    from backend.app_finder import _automate_edge
    mock_windows = [
        {"hwnd": 4001, "pid": 30716, "title": "New tab - Personal - Microsoft Edge", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "msedge.exe"},
    ]
    with patch("backend.app_finder.get_windows_on_default_desktop", return_value=mock_windows):
        with patch("backend.app_finder.launch_win32_process_on_interactive_desktop") as mock_launch:
            with patch("backend.app_finder.restore_and_focus_window", return_value=True) as mock_focus:
                ok, msg = _automate_edge()
                assert ok is True
                assert "brought Microsoft Edge to the front" in msg
                mock_focus.assert_called_once_with(4001)
                mock_launch.assert_not_called()

def test_edge_spawns_once_when_none_open():
    """Verify that Microsoft Edge launches once if no window is currently open."""
    from backend.app_finder import _automate_edge
    wins_empty = []
    wins_opened = [
        {"hwnd": 4002, "pid": 30716, "title": "New tab - Personal - Microsoft Edge", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "msedge.exe"}
    ]
    call_count = 0
    def mock_get_windows():
        nonlocal call_count
        call_count += 1
        return wins_empty if call_count == 1 else wins_opened

    with patch("backend.app_finder.get_windows_on_default_desktop", side_effect=mock_get_windows):
        with patch("backend.app_finder.launch_win32_process_on_interactive_desktop", return_value=(True, 9999)) as mock_launch:
            with patch("backend.app_finder.restore_and_focus_window", return_value=True) as mock_focus:
                ok, msg = _automate_edge()
                assert ok is True
                assert mock_launch.call_count == 1
                mock_focus.assert_called_with(4002)

@pytest.mark.anyio
async def test_tool_dispatch_single_flight_coalesces_concurrent_calls():
    """Verify that concurrent calls for 'Microsoft Edge' and 'edge' coalesce to a SINGLE IPC execution."""
    import json
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps({"play_command": None, "execution_result": "Edge opened"}).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        # Launch two concurrent calls with variant casing/synonyms: "Microsoft Edge" and "edge"
        task1 = asyncio.create_task(dispatch_tool_via_agent_cluster("open_app", {"app_name": "Microsoft Edge"}))
        task2 = asyncio.create_task(dispatch_tool_via_agent_cluster("open_app", {"app_name": "edge"}))

        res1, res2 = await asyncio.gather(task1, task2)

        # Both callers get the result, but exactly ONE network call happened
        assert mock_urlopen.call_count == 1
        assert res1[1] == "Edge opened"
        assert res2[1] == "Edge opened"

@pytest.mark.anyio
async def test_tool_dispatch_debounces_dual_invocations():
    """Verify dispatch_tool_via_agent_cluster suppresses duplicate executions within 3.0s window."""
    import json
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps({"play_command": None, "execution_result": "File Explorer opened"}).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp
    
    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        # Unique timestamped arg to avoid any stale cache
        unique_arg = f"TestApp_{time.time()}"
        # First call
        cmd1, res1 = await dispatch_tool_via_agent_cluster("open_app", {"app_name": unique_arg})
        # Second immediate call within 200ms
        cmd2, res2 = await dispatch_tool_via_agent_cluster("open_app", {"app_name": unique_arg})

        # The underlying network call should have been executed only ONCE!
        assert mock_urlopen.call_count == 1
        assert res1 == "File Explorer opened"

def test_edge_background_helper_windows_are_ignored_and_app_is_launched():
    """Verify that Edge's invisible helper windows (Base_PowerMessageWindow, Chrome_WidgetWin_0) do not falsely count as open Edge."""
    from backend.app_finder import _automate_edge
    wins_helpers_only = [
        {"hwnd": 724568, "pid": 30716, "title": "", "class": "Base_PowerMessageWindow", "visible": True, "pname": "msedge.exe"},
        {"hwnd": 984754, "pid": 30716, "title": "", "class": "Chrome_WidgetWin_0", "visible": False, "pname": "msedge.exe"},
    ]
    wins_real_edge = [
        {"hwnd": 724568, "pid": 30716, "title": "", "class": "Base_PowerMessageWindow", "visible": True, "pname": "msedge.exe"},
        {"hwnd": 984754, "pid": 30716, "title": "", "class": "Chrome_WidgetWin_0", "visible": False, "pname": "msedge.exe"},
        {"hwnd": 5555, "pid": 30716, "title": "New tab - Microsoft Edge", "class": "Chrome_WidgetWin_1", "visible": True, "pname": "msedge.exe"}
    ]
    call_count = 0
    def mock_get_windows():
        nonlocal call_count
        call_count += 1
        return wins_helpers_only if call_count == 1 else wins_real_edge

    with patch("backend.app_finder.get_windows_on_default_desktop", side_effect=mock_get_windows):
        with patch("backend.app_finder.launch_win32_process_on_interactive_desktop", return_value=(True, 9999)) as mock_launch:
            with patch("backend.app_finder.restore_and_focus_window", return_value=True) as mock_focus:
                ok, msg = _automate_edge()
                assert ok is True
                # Crucial check: msedge.exe MUST be launched because helpers don't count as an interactive window!
                assert mock_launch.call_count == 1
                mock_focus.assert_called_with(5555)

def test_system_service_open_app_does_not_focus_chrome():
    """Verify backend.system_service.open_app directly returns launch_application result without refocusing Chrome."""
    from backend.system_service import open_app
    with patch("backend.system_service.launch_application", return_value=(True, "Launched successfully.")) as mock_launch:
        with patch("backend.system_service.focus_window_by_keywords") as mock_focus_kw:
            res = open_app("Microsoft Edge")
            assert res == "Launched successfully."
            mock_launch.assert_called_once_with("microsoft edge")
            # Verify focus_window_by_keywords was NEVER called (stopping Chrome refocus hijacking)
            mock_focus_kw.assert_not_called()

def test_fast_command_lexer_app_phrases():
    """Verify FastCommandLexer matches voice commands for Edge, Steam (Stream), and Discord with high precision."""
    from backend.fast_command_lexer import fast_command_lexer
    assert fast_command_lexer.match("Friday, open the Microsoft Edge.") == ("open_app", {"app_name": "Microsoft Edge"}, "Opening Microsoft Edge, Sir.")
    assert fast_command_lexer.match("Can you open the Microsoft Edge?") == ("open_app", {"app_name": "Microsoft Edge"}, "Opening Microsoft Edge, Sir.")
    assert fast_command_lexer.match("Can you open the Stream app?") == ("open_app", {"app_name": "Steam"}, "Opening Steam, Sir.")
    assert fast_command_lexer.match("Open Stream.") == ("open_app", {"app_name": "Steam"}, "Opening Steam, Sir.")
    assert fast_command_lexer.match("Open Discord.") == ("open_app", {"app_name": "Discord"}, "Opening Discord, Sir.")
    assert fast_command_lexer.match("Discord is not opened. Open, please.") == ("open_app", {"app_name": "discord"}, "Opening Discord right now, Sir.")
    assert fast_command_lexer.match("Edge is not open, open it") == ("open_app", {"app_name": "microsoft edge"}, "Opening Microsoft Edge right now, Sir.")
    assert fast_command_lexer.match("Open File Explorer.") == ("open_app", {"app_name": "File Explorer"}, "Opening File Explorer, Sir.")

def test_cross_process_shared_cooldown():
    """Verify shared cross-process cooldown suppresses duplicate launch invocations within cooldown window."""
    from backend.app_finder import _check_shared_cooldown, _write_shared_cooldown
    test_target = f"test_cooldown_app_{time.time()}"
    assert _check_shared_cooldown(test_target) is None
    _write_shared_cooldown(test_target, True, "Opened successfully.")
    cached = _check_shared_cooldown(test_target, cooldown_sec=3.0)
    assert cached is not None
    assert cached[0] is True
    assert cached[1] == "Opened successfully."
