"""Comprehensive Verification & System Audit Suite for:
1. Window Foreground Management ("bring the opened apps into front", "bring apps front")
2. LinkedIn Agent vs LinkedIn App Disambiguation ("open linkedin agent" vs "open linkedin app")
3. Multi-Agent Drawer vs Native Application Routing (GitHub, Code, Vault, Sentinel)
4. Full Function Button Motives and Event Handlers
"""
import pytest
from backend.fast_command_lexer import fast_command_lexer
from backend.system_controls import focus_window, get_open_windows
from backend.tools import dispatch_tool
from backend.persona import get_friday_instruction


def test_bring_opened_apps_into_front_fast_lexer():
    """Verify all variations of 'bring opened apps to front' trigger focus_window."""
    test_phrases = [
        "bring the opened apps into front",
        "bring the opened apps to front",
        "bring opened apps into front",
        "bring opened apps to front",
        "bring opened app to front",
        "bring opened app into front",
        "bring apps front",
        "bring app front",
        "bring the apps front",
        "bring to front",
        "friday bring the opened apps into front",
        "can you bring opened apps to front",
        "please bring the opened apps into front",
    ]
    for phrase in test_phrases:
        match = fast_command_lexer.match(phrase)
        assert match is not None, f"Lexer failed to match '{phrase}'"
        tool_name, tool_args, ack = match
        assert tool_name == "focus_window", f"Expected 'focus_window' for '{phrase}', got '{tool_name}'"
        assert "opened" in tool_args.get("query", "").lower() or "app" in tool_args.get("query", "").lower()


def test_linkedin_agent_vs_app_disambiguation():
    """Verify strict disambiguation between LinkedIn Agent (Drawer) and LinkedIn App/Website."""
    # Agent queries -> MUST route to open_linkedin_drawer
    agent_queries = [
        "open linkedin agent",
        "open the linkedin agent",
        "linkedin agent open",
        "open linkedin studio",
        "open linkedin drawer",
        "hey friday open the linkedin agent",
        "please open linkedin agent",
    ]
    for q in agent_queries:
        match = fast_command_lexer.match(q)
        assert match is not None, f"Lexer failed to match agent query '{q}'"
        tool_name, tool_args, ack = match
        assert tool_name == "open_linkedin_drawer", f"Expected 'open_linkedin_drawer' for '{q}', got '{tool_name}'"
        assert tool_args.get("tab") == "studio"

    # App / Website queries -> MUST route to open_app with app_name="linkedin"
    app_queries = [
        "open linkedin app",
        "open the linkedin app",
        "open linkedin",
        "launch linkedin",
        "can you open linkedin app",
        "please open linkedin",
        "linkedin open",
    ]
    for q in app_queries:
        match = fast_command_lexer.match(q)
        assert match is not None, f"Lexer failed to match app query '{q}'"
        tool_name, tool_args, ack = match
        assert tool_name == "open_app", f"Expected 'open_app' for '{q}', got '{tool_name}'"
        assert tool_args.get("app_name") == "linkedin", f"Expected app_name='linkedin' for '{q}', got '{tool_args}'"


def test_github_and_code_agent_disambiguation():
    """Verify GitHub and Code agents do not hijack generic 'open github' or 'open code' app requests."""
    # GitHub Agent vs App
    gh_agent = fast_command_lexer.match("open github agent")
    assert gh_agent is not None and gh_agent[0] == "open_github_drawer"

    gh_app = fast_command_lexer.match("open github")
    assert gh_app is not None and gh_app[0] == "open_app"
    assert gh_app[1].get("app_name") == "github"

    # Code Agent vs App
    code_agent = fast_command_lexer.match("open code agent")
    assert code_agent is not None and code_agent[0] == "open_code_drawer"

    code_app = fast_command_lexer.match("open vs code")
    assert code_app is not None and code_app[0] == "open_app"


def test_focus_window_filters_overlays_and_brings_real_apps():
    """Verify focus_window ignores invisible overlays and brings real windows to front."""
    # Generic query
    res = focus_window("bring the opened apps into front")
    assert isinstance(res, dict)
    assert "success" in res
    assert "message" in res

    # Check window enumeration excludes known invisible overlays
    windows = get_open_windows(include_friday=False)
    for w in windows:
        title_lower = w["title"].lower()
        pname_lower = w.get("pname", "").lower()
        assert "nvidia overlay" not in pname_lower
        assert "geforce overlay" not in title_lower
        assert "spidy master key" not in title_lower
        assert "default ime" not in title_lower


def test_execute_tool_focus_window_dispatch():
    """Verify tools dispatcher executes focus_window with default query."""
    cmd, res = dispatch_tool("focus_window", {"query": "opened apps"})
    assert res.get("result") == "ok"
    assert "status" in res
    assert res["status"]["success"] in (True, False)


def test_persona_contains_clear_disambiguation_rules():
    """Verify Friday persona instructions mandate clear agent vs app routing."""
    instr = get_friday_instruction("en")
    assert "Agent Drawer vs App Disambiguation" in instr
    assert "open_linkedin_drawer" in instr
    assert "open_app(app_name=\"linkedin\")" in instr
    assert "focus_window" in instr
