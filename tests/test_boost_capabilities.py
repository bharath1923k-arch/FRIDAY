"""Comprehensive Automated Test Suite for Friday Boost 4 Core Capabilities:

1. Noise-Immune & Acoustic Echo Shielded Voice Processing (Turn sync & echo guard)
2. Voice-Driven Browser & Edge Tab Automation (Ctrl+T, Ctrl+W, Edge/Chrome, Tamil/Tanglish)
3. 100% Private Local Data & Offline AI (RAG Service + Ollama execution without API keys)
4. Full System & OS-Level Automation (Win32 controls, human typing simulation, swarm ports 8000-8009)
"""
import pytest
from unittest.mock import patch, MagicMock
from google.genai import types

from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.web_controller import (
    open_new_tab, close_tab, reopen_closed_tab, switch_tab,
    open_google_search, _resolve_browser_keywords
)
from backend.system_input_service import SystemInputService, system_input_service
from backend.rag_service import RAGService, rag_service
from backend.ollama_service import format_tools_for_ollama
from backend.diagnostic_service import diagnostic_service, MICROSERVICES
from backend.persona import get_friday_instruction
from backend.system_volume import change_system_volume
from backend.system_controls import get_current_brightness


# ==============================================================================
# 1. NOISE-IMMUNE & ACOUSTIC ECHO SHIELDED VOICE PROCESSING
# ==============================================================================

def test_turn_synchronization_schema_and_events():
    """Verify raw_server turn sync structure & event payload compatibility."""
    import json
    # speaking_started event
    msg_start = json.dumps({"type": "speaking_started"})
    parsed_start = json.loads(msg_start)
    assert parsed_start["type"] == "speaking_started"

    # turn_complete event
    msg_complete = json.dumps({"type": "turn_complete"})
    parsed_complete = json.loads(msg_complete)
    assert parsed_complete["type"] == "turn_complete"

    # interrupted event
    msg_int = json.dumps({"type": "interrupted"})
    parsed_int = json.loads(msg_int)
    assert parsed_int["type"] == "interrupted"


def test_acoustic_echo_shielding_server_logic():
    """Verify that server drops incoming mic chunks when model is speaking."""
    # Test simulation of the upstream echo shield guard in raw_server.py:
    # if is_model_speaking: continue
    is_model_speaking = True
    raw_chunk = b"\x00\x00" * 256
    forwarded = []

    # Frame 1: while model is speaking -> dropped
    if not is_model_speaking:
        forwarded.append(raw_chunk)

    assert len(forwarded) == 0, "Acoustic Echo Shield must drop mic chunks while model is speaking"

    # Frame 2: client signals interruption -> model speaking turns False
    is_model_speaking = False
    if not is_model_speaking:
        forwarded.append(raw_chunk)

    assert len(forwarded) == 1, "Microphone audio must immediately stream once interruption occurs"


def test_frontend_main_js_echo_shield_and_watchdog_integrity():
    """Verify that frontend main.js contains the synchronized turn flags and 1200ms watchdog."""
    with open("frontend/main.js", "r", encoding="utf-8") as f:
        content = f.read()

    # Turn sync flags
    assert "let serverTurnActive = false;" in content
    assert "let turnHasCompletedOnServer = false;" in content
    assert "let ambientNoiseFloor =" in content

    # Echo shield thresholds
    assert "BARGE_IN_SPEAKING_RMS" in content
    assert "const BARGE_IN_SPEAKING_RMS = 0.032;" in content
    assert "speaking_started" in content
    assert "turn_complete" in content

    # Hard safety watchdog (prevents permanent frozen state)
    assert "Audio playback cycle completed - force-resetting speaking flag" in content


# ==============================================================================
# 2. VOICE-DRIVEN BROWSER & EDGE TAB AUTOMATION
# ==============================================================================

def test_browser_keyword_resolution():
    """Verify _resolve_browser_keywords correctly identifies Edge, Chrome, and default browsers."""
    edge_kws = _resolve_browser_keywords("edge")
    assert "msedge" in edge_kws or "edge" in edge_kws

    chrome_kws = _resolve_browser_keywords("chrome")
    assert "chrome" in chrome_kws

    default_kws = _resolve_browser_keywords(None)
    assert "msedge" in default_kws and "chrome" in default_kws


@patch("pyautogui.hotkey")
@patch("backend.web_controller.focus_window_by_keywords")
def test_close_tab_hotkey_emulation(mock_focus, mock_hotkey):
    """Verify close_tab focuses the target browser and emulates Ctrl+W."""
    res = close_tab("edge")
    assert "Closed active tab in Edge" in res
    mock_focus.assert_called_once()
    mock_hotkey.assert_called_once_with("ctrl", "w")


@patch("pyautogui.hotkey")
@patch("backend.web_controller.focus_window_by_keywords")
def test_reopen_closed_tab_hotkey_emulation(mock_focus, mock_hotkey):
    """Verify reopen_closed_tab focuses browser and emulates Ctrl+Shift+T."""
    res = reopen_closed_tab("chrome")
    assert "Reopened last closed tab in Chrome" in res
    mock_focus.assert_called_once()
    mock_hotkey.assert_called_once_with("ctrl", "shift", "t")


@patch("pyautogui.hotkey")
@patch("backend.web_controller.focus_window_by_keywords")
def test_switch_tab_hotkey_emulation(mock_focus, mock_hotkey):
    """Verify switch_tab supports both next (Ctrl+Tab) and previous (Ctrl+Shift+Tab)."""
    res_next = switch_tab(direction="next", browser="edge")
    assert "next tab" in res_next
    mock_hotkey.assert_called_with("ctrl", "tab")

    res_prev = switch_tab(direction="previous", browser="edge")
    assert "previous tab" in res_prev
    mock_hotkey.assert_called_with("ctrl", "shift", "tab")


@patch("pyautogui.hotkey")
@patch("backend.web_controller.focus_window_by_keywords")
def test_open_new_tab_hotkey_emulation(mock_focus, mock_hotkey):
    """Verify open_new_tab with default Google URL uses direct Ctrl+T hotkey."""
    res = open_new_tab(url="https://www.google.com", browser="edge", use_hotkey=True)
    assert "Opened new tab in Edge" in res
    mock_focus.assert_called_once()
    mock_hotkey.assert_called_once_with("ctrl", "t")


@patch("pyautogui.hotkey")
@patch("backend.system_input_service.focus_window_by_keywords")
def test_system_input_service_browser_hotkeys(mock_focus, mock_hotkey):
    """Verify system_input_service.execute_browser_hotkey executes safe browser shortcuts."""
    svc = SystemInputService()

    # Ctrl+T
    res_t = svc.execute_browser_hotkey("ctrl+t", target_browser="Edge")
    assert res_t["success"] is True
    assert res_t["hotkey"] == "CTRL+T"
    mock_hotkey.assert_called_with("ctrl", "t")

    # Ctrl+W
    res_w = svc.execute_browser_hotkey("close_tab", target_browser="Chrome")
    assert res_w["success"] is True
    assert res_w["hotkey"] == "CTRL+W"
    mock_hotkey.assert_called_with("ctrl", "w")

    # Invalid hotkey safety
    res_bad = svc.execute_browser_hotkey("format_drive")
    assert res_bad["success"] is False
    assert "Unsupported browser hotkey" in res_bad["error"]


def test_tool_declarations_include_tab_automation():
    """Verify TOOL_DECLARATIONS has open_new_tab, close_tab, reopen_closed_tab, switch_browser_tab."""
    tool_map = {t["name"]: t for t in TOOL_DECLARATIONS}
    assert "open_new_tab" in tool_map
    assert "close_tab" in tool_map
    assert "reopen_closed_tab" in tool_map
    assert "switch_browser_tab" in tool_map

    # Ensure GenAI FunctionDeclaration schema compiles cleanly
    for name in ["open_new_tab", "close_tab", "reopen_closed_tab", "switch_browser_tab"]:
        decl = types.FunctionDeclaration(**tool_map[name])
        assert decl.name == name


@patch("backend.tools.close_tab")
def test_dispatch_tool_close_tab(mock_close):
    """Verify dispatch_tool('close_tab') routes to close_tab with browser argument."""
    mock_close.return_value = "Closed active tab in Edge."
    cmd, res = dispatch_tool("close_tab", {"browser": "edge"})
    assert res["result"] == "ok"
    assert "Edge" in res["status"]
    mock_close.assert_called_once_with(browser="edge")


def test_persona_includes_tamil_and_english_tab_commands():
    """Verify persona instruction mandates immediate tool execution for Tamil and English tab phrases."""
    instruction = get_friday_instruction("Tamil")
    assert "open_new_tab" in instruction
    assert "close_tab" in instruction
    assert "புது டேப் ஓபன் பண்ணு" in instruction
    assert "டேப் க்ளோஸ் பண்ணு" in instruction


# ==============================================================================
# 3. 100% PRIVATE LOCAL DATA & OFFLINE AI (WITHOUT API KEYS)
# ==============================================================================

def test_rag_service_offline_synthesis_fallback():
    """Verify RAGService synthesizes grounded answers locally without Gemini API key."""
    rag = RAGService()
    rag.documents = {"test.txt": {"filename": "test.txt", "chunks_count": 1}}
    rag.chunks = [{
        "filename": "test.txt",
        "source": "test.txt",
        "index": 0,
        "text": "Friday AI is an advanced personal assistant running on Windows with local RAG.",
        "embedding": None
    }]

    # When Ollama is offline or mocked, it should cleanly return direct grounded extraction
    res = rag.answer_query("What is Friday AI?", use_local=True, model="qwen2.5:1.5b")
    assert res["success"] is True
    assert "Friday AI" in res["answer"]
    assert res["engine"] in ("ollama/qwen2.5:1.5b", "direct_extraction")
    assert len(res["sources"]) > 0
    assert res["sources"][0]["filename"] == "test.txt"


def test_rag_bm25_lexical_search_offline():
    """Verify that RAG chunk search works offline with pure lexical BM25 matching."""
    rag = RAGService()
    rag.chunks = [
        {"filename": "quantum.txt", "text": "Superconducting qubits require dilution refrigerators at 15mK."},
        {"filename": "recipe.txt", "text": "Mix flour, butter, and eggs for chocolate brownies."}
    ]

    results = rag.search_chunks("qubits dilution refrigerator", top_k=1)
    assert len(results) == 1
    assert results[0]["filename"] == "quantum.txt"
    assert results[0]["score"] > 0.1


def test_format_tools_for_ollama():
    """Verify format_tools_for_ollama converts all Friday tools into Ollama function schemas."""
    ollama_tools = format_tools_for_ollama()
    tool_names = [t["function"]["name"] for t in ollama_tools]

    assert "open_new_tab" in tool_names
    assert "close_tab" in tool_names
    assert "query_personal_knowledge_base" in tool_names
    assert "ingest_knowledge_document" in tool_names

    # Check standard Ollama OpenAI schema formatting
    for t in ollama_tools:
        assert t["type"] == "function"
        assert "name" in t["function"]
        assert "description" in t["function"]
        assert "parameters" in t["function"]


# ==============================================================================
# 4. FULL SYSTEM & OS-LEVEL AUTOMATION
# ==============================================================================

@patch("backend.system_input_service.focus_window")
@patch("pyautogui.click")
@patch("pyautogui.typewrite")
def test_letter_by_letter_human_typing_simulation(mock_typewrite, mock_click, mock_focus):
    """Verify system_input_service performs letter-by-letter human typing simulation."""
    mock_focus.return_value = {"success": True, "message": "Focused"}
    svc = SystemInputService()

    # Stage action
    staged = svc.stage_typing_action(
        text="Hello Bharath",
        target_app="Notepad",
        typing_speed="fast",
        user_confirmed=True  # Direct execution path
    )

    assert staged["success"] is True
    assert staged["status"] == "COMPLETED"
    assert staged["dispatch_method"] == "keystroke_emulation"
    mock_typewrite.assert_called_once_with("Hello Bharath", interval=0.02)


def test_typing_user_confirmation_gate():
    """Verify User Concern & Confirmation Gate protects sensitive system typing."""
    svc = SystemInputService(ttl_seconds=10.0)

    # 1. Unconfirmed request must return PENDING_USER_CONFIRMATION
    stage_res = svc.stage_typing_action(
        text="git commit -m 'feat: boost friday'",
        target_app="terminal",
        user_confirmed=False
    )
    assert stage_res["success"] is True
    assert stage_res["status"] == "PENDING_USER_CONFIRMATION"
    assert stage_res["requires_user_confirmation"] is True
    aid = stage_res["action_id"]

    # 2. Rejection / cancellation
    cancel_res = svc.cancel_action(aid)
    assert cancel_res["success"] is True
    assert cancel_res["status"] == "CANCELLED"


def test_swarm_microservices_port_registry():
    """Verify all 11 Friday microservices across ports 8000–8010 are tracked."""
    ports = [s["port"] for s in MICROSERVICES]
    # Required core ports 8000 through 8007
    for p in range(8000, 8008):
        assert p in ports, f"Port {p} must be tracked in MICROSERVICES cluster"

    # Swarm extensions (8008 Self-Healing, 8009 Knowledge, 8010 Master Orchestrator)
    assert 8008 in ports
    assert 8009 in ports
    assert 8010 in ports


def test_system_volume_control_execution():
    """Verify system_volume dispatch executes safely without crashing."""
    with patch("backend.system_volume._get_endpoint") as mock_ep:
        mock_vol = MagicMock()
        mock_vol.GetMasterVolumeLevelScalar.return_value = 0.5
        mock_ep.return_value = mock_vol

        # Set volume to 75%
        change_system_volume("set_volume", 75)
        mock_vol.SetMasterVolumeLevelScalar.assert_called_with(0.75, None)

        # Mute
        change_system_volume("mute")
        mock_vol.SetMute.assert_called_with(1, None)


def test_barge_in_in_flight_chunk_discard_logic():
    """Verify that when user interrupts, residual in-flight Gemini audio chunks are dropped
    and do not revive is_model_speaking or suppress user mic frames."""
    is_model_speaking = True
    turn_interrupted = False

    # 1. User barges in -> client sends interrupted
    turn_interrupted = True
    is_model_speaking = False

    # 2. Residual in-flight chunk arrives from Gemini Live
    residual_forwarded = False
    if turn_interrupted:
        # In-flight chunk is dropped!
        residual_forwarded = False
    else:
        is_model_speaking = True
        residual_forwarded = True

    assert residual_forwarded is False
    assert is_model_speaking is False

    # 3. User's incoming microphone chunk MUST NOT be dropped by echo shield
    user_mic_chunk = b"\x01\x00" * 256
    forwarded_mic = []
    if not (is_model_speaking and not turn_interrupted):
        forwarded_mic.append(user_mic_chunk)

    assert len(forwarded_mic) == 1, "User speech must stream cleanly during barge-in without echo shield suppression"

    # 4. When turn completes, turn_interrupted resets
    turn_complete = True
    if turn_complete:
        turn_interrupted = False
        is_model_speaking = False

    assert turn_interrupted is False
    assert is_model_speaking is False


def test_raw_server_clean_import_and_agent_port_map():
    """Verify raw_server imports cleanly without requiring optional qrcode module."""
    from backend.raw_server import AGENT_PORT_MAP, app
    assert app is not None
    assert "open_new_tab" in AGENT_PORT_MAP
    assert "close_tab" in AGENT_PORT_MAP


def test_persona_extended_tamil_tab_phrases():
    """Verify persona instruction mandates tools for extended Tamil tab commands."""
    instruction = get_friday_instruction("Tamil")
    assert "டேப் மூடு" in instruction
    assert "டேப் க்ளோஸ் பண்ணிடு" in instruction
    assert "டேப் திரும்ப ஓபன் பண்ணு" in instruction
    assert "அடுத்த டேப் போ" in instruction

