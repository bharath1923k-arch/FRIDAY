"""Comprehensive Verification Suite for:
1. Spidy / Friday Voice Consistency & Vocal Identity Lock
2. Universal Windows Application Discovery & Launch Automation
3. Speech-to-Text Phonetic Disambiguation ('Stream' -> 'Steam')
4. Zero-Latency FastCommandLexer DFA Match for App Commands
"""
import pytest
from backend.app_finder import clean_app_query, APP_ALIASES, KNOWN_APPS, WEB_APPS
from backend.fast_command_lexer import fast_command_lexer
from backend.persona import get_friday_instruction


def test_clean_app_query_normalizes_conversational_phrasing():
    """Verify clean_app_query extracts pure application name from natural speech."""
    test_cases = [
        ("Can you open the Stream app?", "stream"),
        ("Could you please open calculator?", "calculator"),
        ("open the calculator app", "calculator"),
        ("please launch discord", "discord"),
        ("open notepad app", "notepad"),
        ("can you launch steam for me?", "steam"),
        ("open spotify", "spotify"),
        ("open youtube", "youtube"),
        ("open netflix", "netflix"),
        ("launch visual studio code", "visual studio code"),
        ("open the discord application", "discord"),
        ("hey friday open capcut", "capcut"),
        ("spidy open audacity please", "audacity"),
    ]
    for raw, expected in test_cases:
        cleaned = clean_app_query(raw)
        assert cleaned == expected, f"Failed for '{raw}': got '{cleaned}', expected '{expected}'"


def test_phonetic_stream_disambiguation_to_steam():
    """Verify speech-to-text 'Stream' is canonicalized to Steam."""
    assert APP_ALIASES["stream"] == "steam"
    assert APP_ALIASES["the stream app"] == "steam"
    assert "steam" in KNOWN_APPS


def test_fast_command_lexer_dfa_matches_app_commands_in_zero_latency():
    """Verify FastCommandLexer compiler DFA matches app launch commands immediately."""
    app_queries = [
        ("Can you open the Stream app?", "Steam"),
        ("Open the calculator app", "calculator"),
        ("Launch discord", "discord"),
        ("open notepad", "notepad"),
        ("Open Netflix", "Netflix"),
        ("Open Spotify", "spotify"),
        ("please open chrome", "chrome"),
    ]
    for query, expected_app in app_queries:
        match = fast_command_lexer.match(query)
        assert match is not None, f"Lexer failed to match '{query}'"
        tool_name, tool_args, ack = match
        assert tool_name == "open_app", f"Expected 'open_app', got '{tool_name}' for '{query}'"
        assert expected_app.lower() in tool_args.get("app_name", "").lower(), f"Expected app '{expected_app}' in args: {tool_args}"


def test_persona_mandates_strict_vocal_identity_lock():
    """Verify persona instruction mandates immutable voice identity and zero pitch shifting."""
    instruction = get_friday_instruction("en")
    assert "STRICT VOCAL IDENTITY LOCK" in instruction or "STRICT VOCAL CONSISTENCY" in instruction
    assert "100% IMMUTABLE" in instruction or "STRICTLY FIXED" in instruction
    assert "Aoede" in instruction
    assert "never alter, shift, or randomly modulate your voice pitch" in instruction.lower()


def test_persona_mandates_immediate_app_launch_tool_call():
    """Verify persona strictly forbids hallucinating that an app is open without calling open_app."""
    instruction = get_friday_instruction("en")
    assert "open_app" in instruction
    assert "EXPLICIT APPLICATION LAUNCHING" in instruction
    assert "Stream" in instruction or "Steam" in instruction


def test_analyze_all_installed_apps_categorizes_applications():
    """Verify analyze_all_installed_apps indexes all system apps across distinct categories."""
    from backend.app_finder import analyze_all_installed_apps
    result = analyze_all_installed_apps()
    assert result["total_analyzed"] > 0
    categories = result["categories"]
    assert "gaming" in categories
    assert "media_entertainment" in categories
    assert "developer_engineering" in categories
    assert "communication_social" in categories
    assert "productivity_office" in categories


def test_dedicated_app_automators_registered_and_executable():
    """Verify dedicated separate automators exist for key Windows desktop applications."""
    from backend.app_finder import DEDICATED_APP_AUTOMATORS, launch_application
    expected_keys = ["steam", "discord", "whatsapp", "spotify", "code", "capcut", "vlc", "calculator", "claude"]
    for key in expected_keys:
        assert key in DEDICATED_APP_AUTOMATORS, f"Missing dedicated automator for {key}"

    # Verify dedicated Steam launcher returns success
    success, msg = launch_application("Stream")
    assert success is True
    assert "Steam" in msg


def test_thought_filtering_in_dialogue_sanitizer():
    """Verify sanitize_dialogue_text strips meta reasoning, thought traces, and indistinct monologues."""
    from backend.memory_service import sanitize_dialogue_text
    raw_thought = "indistinct, I should provide a quick status check. Let me provide the direct answer based on the context. Your system health is excellent, Sir."
    clean = sanitize_dialogue_text(raw_thought)
    assert "indistinct" not in clean
    assert "quick status check" not in clean
    assert "direct answer based on the context" not in clean
    assert clean == "Your system health is excellent, Sir."


def test_interactive_desktop_window_enumeration():
    """Verify get_windows_on_default_desktop enumerates windows situated on WinSta0\\Default."""
    from backend.app_finder import get_windows_on_default_desktop
    windows = get_windows_on_default_desktop()
    assert isinstance(windows, list)
    assert len(windows) > 0
    # Every window record should have hwnd, pid, title, class, visible
    first = windows[0]
    assert "hwnd" in first
    assert "pid" in first
    assert "title" in first
    assert "class" in first
    assert "visible" in first


def test_launch_win32_process_on_interactive_desktop():
    """Verify launch_win32_process_on_interactive_desktop creates processes on WinSta0\\Default."""
    from backend.app_finder import launch_win32_process_on_interactive_desktop, get_windows_on_default_desktop
    import time
    ok, pid = launch_win32_process_on_interactive_desktop(r"C:\Windows\notepad.exe")
    assert ok is True
    assert pid > 0
    time.sleep(1.0)
    windows = get_windows_on_default_desktop()
    matching = [w for w in windows if "notepad" in w["title"].lower() or "notepad" in w["class"].lower()]
    assert len(matching) > 0, "Expected Notepad window to appear on WinSta0\\Default"


def test_fast_command_lexer_canonicalizes_stream_to_steam():
    """Verify FastCommandLexer maps phonetic 'Stream' directly to canonical 'Steam'."""
    match = fast_command_lexer.match("Can you open the Stream app?")
    assert match is not None
    tool, args, ack = match
    assert tool == "open_app"
    assert args["app_name"].lower() == "steam"
    assert "Steam" in ack

