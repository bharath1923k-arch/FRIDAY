"""Test suite for browser tab reuse, fast command lexer rules, language mirroring, and LinkedIn app access."""
import pytest
from backend.fast_command_lexer import fast_command_lexer
from backend.web_controller import open_youtube_search, navigate_active_tab
from backend.persona import get_language_directive, get_friday_instruction

def test_fast_lexer_linkedin_account_access():
    """Verify that asking to access LinkedIn accesses the web application rather than the agent drawer."""
    res1 = fast_command_lexer.match("Can you access my LinkedIn?")
    assert res1 is not None
    tool, args, ack = res1
    assert tool == "open_app"
    assert args.get("app_name") == "linkedin"
    assert "account" in ack.lower() or "linkedin" in ack.lower()

    res2 = fast_command_lexer.match("access my linkedin")
    assert res2 is not None
    tool, args, ack = res2
    assert tool == "open_app"
    assert args.get("app_name") == "linkedin"

def test_fast_lexer_youtube_active_tab_search():
    """Verify that searching YouTube reuses the active tab with new_tab=False."""
    res1 = fast_command_lexer.match("Can you search for the Butta Bomma song in YouTube?")
    assert res1 is not None
    tool, args, ack = res1
    assert tool == "open_youtube_search"
    assert "butta bomma" in args.get("query", "").lower()
    assert args.get("new_tab") is False

    res2 = fast_command_lexer.match("Remove that and search for the Kutty Story song.")
    assert res2 is not None
    tool, args, ack = res2
    assert tool == "open_youtube_search"
    assert "kutty story" in args.get("query", "").lower()
    assert args.get("new_tab") is False

def test_fast_lexer_same_tab_mandate():
    """Verify conversational complaint about separate browser routes to navigate_active_tab."""
    res = fast_command_lexer.match("Why are you opening the separate browser for those? Can you remove that and search it in the same? Don't create the new tab.")
    assert res is not None
    tool, args, ack = res
    assert tool == "navigate_active_tab"
    assert "existing tab" in ack or "active tab" in ack or "without opening new tabs" in ack

def test_language_mirroring_directive():
    """Verify auto-detect directive explicitly instructs English replies for English queries."""
    directive = get_language_directive("auto")
    assert "If the user speaks English" in directive
    assert "NEVER reply in Tamil to an English query" in directive
    assert "voice distortion" in directive

def test_fast_lexer_youtube_user_specific_variations():
    """Verify exact utterances reported by user trigger correct YouTube tool actions."""
    # 1. "Can I open the YouTube with the Puthiya Thalaimurai song?"
    res1 = fast_command_lexer.match("Can I open the YouTube with the Puthiya Thalaimurai song?")
    assert res1 is not None
    tool, args, ack = res1
    assert tool == "open_youtube_search"
    assert "puthiya thalaimurai" in args.get("query", "").lower()

    # 2. "Open the YouTube."
    res2 = fast_command_lexer.match("Open the YouTube.")
    assert res2 is not None
    tool, args, ack = res2
    assert tool == "open_youtube_search"
    assert args.get("new_tab") is False

    # 3. "Open the YouTube in the new tab."
    res3 = fast_command_lexer.match("Open the YouTube in the new tab.")
    assert res3 is not None
    tool, args, ack = res3
    assert tool == "open_youtube_search"
    assert args.get("new_tab") is True

    # 4. "Open YouTube in a new tab."
    res4 = fast_command_lexer.match("Open YouTube in a new tab.")
    assert res4 is not None
    tool, args, ack = res4
    assert tool == "open_youtube_search"
    assert args.get("new_tab") is True

def test_biometrics_guest_shield_non_sensitive_policy():
    """Verify that general tools (YouTube, web browsing) are NEVER blocked by voice lock."""
    from backend.biometrics_service import global_biometrics_service
    # When voice lock is disabled (default), all actions permitted
    assert global_biometrics_service.is_execution_permitted(is_master=False, action_type="open_youtube_search") is True
    assert global_biometrics_service.is_execution_permitted(is_master=False, action_type="shutdown_system") is True

    # When voice lock is explicitly activated (Guest Shield ON):
    global_biometrics_service.set_voice_lock(True)
    try:
        # General browsing & YouTube are still permitted
        assert global_biometrics_service.is_execution_permitted(is_master=False, action_type="open_youtube_search") is True
        assert global_biometrics_service.is_execution_permitted(is_master=False, action_type="open_website") is True
        # Sensitive operations strictly require Master clearance
        assert global_biometrics_service.is_execution_permitted(is_master=False, action_type="shutdown_system") is False
        assert global_biometrics_service.is_execution_permitted(is_master=True, action_type="shutdown_system") is True
    finally:
        global_biometrics_service.set_voice_lock(False)

def test_single_confirmation_mandate():
    """Verify single-confirmation mandate forbids preambles and double confirmations."""
    instr = get_friday_instruction("English", "master")
    assert "SINGLE-CONFIRMATION ACTION MANDATE" in instr
    assert "ZERO DOUBLE PREAMBLES" in instr or "NO REPETITIVE CONFIRMATIONS" in instr
    assert "ZERO MULTI-TAB CLUTTER" in instr
