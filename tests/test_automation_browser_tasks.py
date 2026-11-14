"""Automated Unit & Integration Test Suite for Friday Browser & System Automation Tasks."""
import pytest
from google.genai import types

from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.app_finder import launch_application, is_registered_uri_scheme, WEB_APPS
from backend.persona import get_friday_instruction
from backend.web_controller import open_new_tab, open_youtube_search, open_google_search


def test_tool_declarations_schema():
    """Verify all TOOL_DECLARATIONS conform to Google GenAI SDK FunctionDeclaration."""
    tool_map = {t["name"]: t for t in TOOL_DECLARATIONS}

    assert "open_new_tab" in tool_map, "open_new_tab must be present in TOOL_DECLARATIONS"
    assert "open_youtube_search" in tool_map, "open_youtube_search must be present in TOOL_DECLARATIONS"
    assert "open_website" in tool_map, "open_website must be present in TOOL_DECLARATIONS"
    assert "open_app" in tool_map, "open_app must be present in TOOL_DECLARATIONS"

    # Verify open_youtube_search query is OPTIONAL (not required)
    yt_decl = tool_map["open_youtube_search"]
    yt_params = yt_decl.get("parameters", {})
    assert "required" not in yt_params or not yt_params.get("required"), (
        "open_youtube_search must not require query parameter so user can just say 'open YouTube'"
    )

    # Verify open_new_tab url is OPTIONAL
    tab_decl = tool_map["open_new_tab"]
    tab_params = tab_decl.get("parameters", {})
    assert "required" not in tab_params or not tab_params.get("required"), (
        "open_new_tab must not require url parameter so user can just say 'new tab open'"
    )

    # Validate that Google GenAI SDK types.FunctionDeclaration compiles all tool declarations
    for t in TOOL_DECLARATIONS:
        f_decl = types.FunctionDeclaration(**t)
        assert f_decl.name == t["name"]


def test_dispatch_open_new_tab():
    """Verify dispatch_tool('open_new_tab') returns success and status."""
    cmd, res = dispatch_tool("open_new_tab", {})
    assert res["result"] == "ok"
    assert "status" in res
    assert "new tab" in res["status"].lower()

    cmd, res2 = dispatch_tool("open_new_tab", {"url": "https://github.com"})
    assert res2["result"] == "ok"
    assert "github.com" in res2["status"]


def test_dispatch_open_youtube_empty_and_query():
    """Verify open_youtube_search handles both empty query and search query."""
    cmd, res_empty = dispatch_tool("open_youtube_search", {})
    assert res_empty["result"] == "ok"
    assert "youtube" in res_empty["status"].lower()

    cmd, res_none = dispatch_tool("open_youtube_search", {"query": ""})
    assert res_none["result"] == "ok"
    assert "youtube" in res_none["status"].lower()

    cmd, res_q = dispatch_tool("open_youtube_search", {"query": "Miles Morales theme"})
    assert res_q["result"] == "ok"
    assert "miles morales theme" in res_q["status"].lower()


def test_dispatch_open_website():
    """Verify open_website handles URL formatting and browser focus."""
    cmd, res = dispatch_tool("open_website", {"url": "youtube.com"})
    assert res["result"] == "ok"
    assert "https://youtube.com" in res["status"] or "https://www.youtube.com" in res["status"]


def test_app_finder_web_apps():
    """Verify common web apps are recognized and launched without URI protocol crash."""
    for app in ["youtube", "yt", "gmail", "github", "chatgpt", "browser"]:
        assert app in WEB_APPS, f"{app} must be registered in WEB_APPS"
        success, msg = launch_application(app)
        assert success is True, f"launch_application('{app}') must succeed"
        assert any(k in msg.lower() for k in ("browser", "opened", "front", "chrome"))


def test_app_finder_non_existent_safety():
    """Verify non-existent apps do not trigger unregistered protocol or store popups."""
    assert is_registered_uri_scheme("nonexistentprotocol999") is False
    success, msg = launch_application("completely_fake_application_12345")
    assert success is False
    assert "could not find or launch" in msg.lower()


def test_persona_anti_hallucination_and_screen_grounding():
    """Verify system instruction contains strict anti-hallucination and vision-grounding rules."""
    instruction = get_friday_instruction("Auto-Detect")

    # Anti-hallucination mandate
    assert "STRICT ANTI-HALLUCINATION & ACTION-FIRST EXECUTION MANDATE" in instruction
    assert "NEVER, UNDER ANY CIRCUMSTANCES, CLAIM OR PRETEND THAT AN ACTION IS DONE" in instruction
    assert "TWO-STAGE COMMANDS" in instruction

    # Tool triggers
    assert "open_new_tab" in instruction
    assert "open_youtube_search" in instruction

    # Live Screen Vision Grounding
    assert "LIVE SCREEN VISION GROUNDING" in instruction
    assert "Screen badhathaan irukku" in instruction


def test_persona_practice_monitoring_and_linkedin_concern_gate():
    """Verify system instruction contains Practice Monitoring & LinkedIn User Concern Gate."""
    instruction = get_friday_instruction("Auto-Detect")

    # Practice Monitoring Mandate
    assert "PRACTICE MONITORING & LINKEDIN POSTING (MANDATORY USER CONCERN & CONSENT GATE)" in instruction
    assert "capture_learning_screenshot_post" in instruction

    # Strict prohibition on auto-posting without explicit user confirmation
    assert "STRICT PROHIBITION: You must NEVER automatically publish or post to LinkedIn without Bharath's explicit confirmation and consent" in instruction
    assert "EXPLICITLY ASK BHARATH FOR HIS CONCERN / PERMISSION" in instruction

    # English & Tamil triggers
    assert "I am practising" in instruction or "I am practicing" in instruction
    assert "நான் பிராக்டிஸ் பண்றேன்" in instruction

    # Instant Screenshot Anywhere Mandate
    assert "INSTANT SCREENSHOT CAPTURE ANYWHERE" in instruction
    assert "take_screenshot" in instruction
    assert "take a screenshot" in instruction
    assert "ஸ்கிரீன்ஷாட் எடு" in instruction


def test_take_screenshot_silent_execution(monkeypatch):
    """Verify take_screenshot captures screen silently without calling os.startfile."""
    import os
    from backend.system_service import take_screenshot

    startfile_called = []
    monkeypatch.setattr(os, "startfile", lambda p: startfile_called.append(p))

    res = take_screenshot()
    # os.startfile must NOT be called (prevents photo viewer popup interrupting user)
    assert len(startfile_called) == 0, "take_screenshot must not call os.startfile"
    assert "screenshot captured successfully" in res.lower()
    assert ".png" in res.lower()


def test_tool_declarations_screenshot_and_practice_triggers():
    """Verify TOOL_DECLARATIONS include rich triggers for screenshots and practice monitor."""
    tool_map = {t["name"]: t for t in TOOL_DECLARATIONS}

    assert "take_screenshot" in tool_map
    sc_desc = tool_map["take_screenshot"]["description"]
    assert "anywhere" in sc_desc.lower()
    assert "take a screenshot" in sc_desc.lower()
    assert "ஸ்கிரீன்ஷாட் எடு" in sc_desc

    assert "capture_learning_screenshot_post" in tool_map
    prac_desc = tool_map["capture_learning_screenshot_post"]["description"]
    assert "practicing" in prac_desc.lower() or "practising" in prac_desc.lower()
    assert "நான் பிராக்டிஸ் பண்றேன்" in prac_desc
    assert "permission" in prac_desc.lower() or "concern" in prac_desc.lower()


def test_dispatch_capture_learning_screenshot_post():
    """Verify dispatch_tool('capture_learning_screenshot_post') executes and prepares draft."""
    cmd, res = dispatch_tool("capture_learning_screenshot_post", {"user_notes": "Unit testing Friday automation"})
    assert res["result"] == "ok"
    assert res.get("success") is True
    assert "post_content" in res or "content" in res
    assert "media_url" in res
    assert cmd.get("action") == "open_linkedin_drawer"
    assert cmd.get("tab") == "composer"


def test_linkedin_consent_gate_publication():
    """Verify LinkedIn post can be published when user confirms, generating share URL or API publish."""
    test_content = "🚀 Testing LinkedIn User Concern Gate with Friday Voice Assistant"
    cmd, res = dispatch_tool("publish_linkedin_post", {"content": test_content})
    assert res["result"] == "ok"
    assert res.get("success") is True
    assert "share_url" in res or "post_id" in res

