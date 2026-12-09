"""Integration tests verifying full 16-agent suite wiring across Frontend, Backend, Tools, and Fast Lexer."""
import pytest
from pathlib import Path
from backend.subagent_router import subagent_router, SUBAGENT_DIRECTORY
from backend.fast_command_lexer import fast_command_lexer
from backend.tools import dispatch_tool

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def test_subagent_router_contains_all_16_agents():
    dir_info = subagent_router.get_all_agents_directory()
    agents = dir_info.get("agents", [])
    agent_keys = {a["key"] for a in agents}

    expected_keys = {
        "trading", "automation", "vision", "memory", "sentinel",
        "code", "github", "linkedin", "healing", "knowledge",
        "orchestrator", "vault", "mail", "career", "vapt", "sentry", "study_guide"
    }
    for k in expected_keys:
        assert k in agent_keys, f"Expected agent '{k}' missing from subagent_router directory!"

    assert dir_info["total_agents"] >= 16

def test_fast_command_lexer_agent_drawer_matching():
    test_cases = [
        ("open career drawer", "open_career_drawer"),
        ("career agent open pannu", "open_career_drawer"),
        ("கரியர் ஏஜென்ட்", "open_career_drawer"),
        ("open vapt drawer", "open_vapt_drawer"),
        ("vapt agent", "open_vapt_drawer"),
        ("பென்டெஸ்ட் ஏஜென்ட்", "open_vapt_drawer"),
        ("open sentry drawer", "open_sentry_drawer"),
        ("edith agent", "open_sentry_drawer"),
        ("சென்ட்ரி ஏஜென்ட்", "open_sentry_drawer"),
        ("open mail drawer", "open_mail_drawer"),
        ("மெயில் ஏஜென்ட்", "open_mail_drawer"),
        ("agents hub", "open_agents_hub"),
        ("எல்லா ஏஜென்ட்", "open_agents_hub"),
    ]
    for phrase, expected_action in test_cases:
        res = fast_command_lexer.match(phrase)
        assert res is not None, f"Failed to match phrase: '{phrase}'"
        assert res[0] == expected_action, f"Phrase '{phrase}' expected action '{expected_action}', got '{res[0]}'"

def test_execute_tool_drawer_actions():
    ui_cmd, res = dispatch_tool("open_career_drawer", {"tab": "pipeline"})
    assert ui_cmd == {"action": "open_career_drawer", "tab": "pipeline"}
    assert res["agent"] == "career"

    ui_cmd, res = dispatch_tool("open_vapt_drawer", {"tab": "recon", "target": "127.0.0.1"})
    assert ui_cmd == {"action": "open_vapt_drawer", "tab": "recon", "target": "127.0.0.1"}
    assert res["agent"] == "vapt"

    ui_cmd, res = dispatch_tool("open_sentry_drawer", {"tab": "status"})
    assert ui_cmd == {"action": "open_sentry_drawer", "tab": "status"}
    assert res["agent"] == "sentry"

    ui_cmd, res = dispatch_tool("open_agent_drawer", {"agent": "vapt"})
    assert ui_cmd["action"] == "open_vapt_drawer"

    ui_cmd, res = dispatch_tool("open_agent_drawer", {"agent": "career"})
    assert ui_cmd["action"] == "open_career_drawer"

def test_frontend_index_html_has_all_drawers_and_nav_pills():
    html_content = (PROJECT_ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

    assert 'id="mail-drawer"' in html_content
    assert 'id="career-drawer"' in html_content
    assert 'id="vapt-drawer"' in html_content
    assert 'id="sentry-drawer"' in html_content
    assert 'id="agents-hub-drawer"' in html_content
    assert 'id="knowledge-canvas-modal"' in html_content

    # Quick launch pills
    assert 'id="quick-btn-vapt"' in html_content
    assert 'id="quick-btn-career"' in html_content
    assert 'id="quick-btn-mail"' in html_content
    assert 'id="quick-btn-sentry"' in html_content
    assert 'id="quick-btn-canvas"' in html_content

    # 16 agents badge in menu
    assert '16 AGENTS' in html_content

def test_frontend_main_js_wires_all_controllers():
    js_content = (PROJECT_ROOT / "frontend" / "main.js").read_text(encoding="utf-8")

    assert "openCareerDrawer" in js_content
    assert "closeCareerDrawer" in js_content
    assert "openVaptDrawer" in js_content
    assert "closeVaptDrawer" in js_content
    assert "openSentryDrawer" in js_content
    assert "closeSentryDrawer" in js_content
    assert "initAgentQuickNav" in js_content
    assert "executeGeneratePitch" in js_content
    assert "refreshVaptRecon" in js_content
    assert "handleArmSentryToggle" in js_content
