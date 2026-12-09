import pytest
from unittest.mock import patch, MagicMock
from backend.fast_command_lexer import fast_command_lexer
from backend.persona import get_friday_instruction, FRIDAY_INSTRUCTION
from backend.system_input_service import system_input_service
from backend.web_controller import force_focus_browser_window, switch_tab


def test_scroll_screen_auto_centers_and_dispatches_keys():
    """Verify scroll_screen centers cursor in middle of screen and sends dual wheel+keys."""
    with patch("pyautogui.size", return_value=(1920, 1080)):
        with patch("pyautogui.moveTo") as mock_move:
            with patch("pyautogui.scroll") as mock_scroll:
                with patch("pyautogui.press") as mock_press:
                    res = system_input_service.scroll_screen(direction="down", amount=6)
                    assert res["success"] is True
                    assert res["x"] == 960
                    assert res["y"] == 540
                    mock_move.assert_called_with(960, 540, duration=0.08)
                    mock_scroll.assert_called_with(-1500)
                    mock_press.assert_called_with("pagedown")


def test_scroll_screen_up_dual_dispatch():
    """Verify scroll_screen up dispatches positive scroll units and pageup."""
    with patch("pyautogui.size", return_value=(1920, 1080)):
        with patch("pyautogui.moveTo"):
            with patch("pyautogui.scroll") as mock_scroll:
                with patch("pyautogui.press") as mock_press:
                    res = system_input_service.scroll_screen(direction="up", amount=5)
                    assert res["success"] is True
                    mock_scroll.assert_called_with(1250)
                    mock_press.assert_called_with("pageup")


def test_fast_lexer_scroll_down_variations():
    """Verify fast command lexer matches diverse scroll down natural phrasings."""
    phrases = [
        "can you sroll down little bit",
        "scroll down a little bit",
        "can you scroll down a little bit",
        "scroll down little bit",
        "scroll down please",
        "scroll down again",
        "just scroll down",
        "down",
        "page down",
        "scroll the screen down",
        "கீழே ஸ்க்ரோல் பண்ணு",
    ]
    for p in phrases:
        match = fast_command_lexer.match(p)
        assert match is not None, f"Failed to match scroll phrase: '{p}'"
        tool_name, args, _ = match
        assert tool_name == "scroll_screen"
        assert args.get("direction") == "down"


def test_fast_lexer_tab_switching_variations():
    """Verify fast command lexer matches diverse tab switching phrasings."""
    # Next tab variations
    next_phrases = [
        "Can you open the next tab in this screen?",
        "open the next tab in this screen",
        "open the next tab",
        "open next tab",
        "move to next",
        "Yeah. This is the first one. Move to next.",
        "tab",
        "next tab",
        "switch to next tab",
        "அடுத்த டேப்",
    ]
    for p in next_phrases:
        match = fast_command_lexer.match(p)
        assert match is not None, f"Failed to match next tab phrase: '{p}'"
        tool_name, args, _ = match
        assert tool_name == "switch_browser_tab"
        assert args.get("direction") == "next"

    # Numbered tab variations
    num_phrases = [
        ("Move to the second tab.", "second"),
        ("move to the second tab in this screen", "second"),
        ("switch to the third tab", "third"),
        ("open the first tab", "first"),
        ("go to the 2nd tab", "2"),
    ]
    for p, expected_dir in num_phrases:
        match = fast_command_lexer.match(p)
        assert match is not None, f"Failed to match numbered tab phrase: '{p}'"
        tool_name, args, _ = match
        assert tool_name == "switch_browser_tab"
        assert args.get("direction") == expected_dir

    # Another chrome variation
    match_other = fast_command_lexer.match("Can you open the another Chrome?")
    assert match_other is not None
    assert match_other[0] == "switch_browser_tab"
    assert match_other[1].get("browser") == "another chrome"


def test_persona_contains_antirepetition_and_multiprofile_directives():
    """Verify Persona directives 21, 22, 23 exist and enforce behavior."""
    prompt = get_friday_instruction()
    assert "ZERO DIALOGUE REPETITION & NO ECHO LOOPS" in prompt
    assert "MULTI-PROFILE BROWSER & TAB PRECISION" in prompt
    assert "bharathg1927" in prompt
    assert "NEVER CLAIM INABILITY TO SCROLL OR NAVIGATE" in prompt
    assert "I cannot perform the scroll action" in prompt


@patch("backend.web_controller.force_focus_browser_window", return_value=True)
def test_switch_tab_invokes_force_focus_with_friday_tab_allowed(mock_focus):
    """Verify switch_tab calls force_focus_browser_window with allow_friday_tab=True."""
    with patch("ctypes.windll.user32.keybd_event"):
        res = switch_tab(direction="second", browser=None)
        assert "Switched to tab 2" in res
        mock_focus.assert_called_once_with(browser=None, allow_friday_tab=True)
