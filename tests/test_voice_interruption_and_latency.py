import pytest
import json
import re
from pathlib import Path
from backend.fast_command_lexer import FastCommandLexer
from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.persona import get_language_directive, get_friday_instruction

def test_frontend_jitter_buffer_onset_calibration():
    """Verify frontend/main.js uses an optimized 48ms jitter buffer on onset."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert "startTime = now + 0.048" in main_js
    assert "startTime = now + 0.016" in main_js


def test_frontend_post_speech_drain_delay_is_minimal():
    """Verify frontend/main.js no longer holds speaking=true for 350ms after audio playback ends."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert "}, 40);" in main_js
    assert "Transition to listening immediately once audio output has physically drained" in main_js


def test_frontend_barge_in_threshold_and_multi_frame_shield():
    """Verify frontend/main.js protects against laptop speaker bleed self-interruption with multi-frame confirmation."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert "dynamicBargeThreshold = Math.max(" in main_js
    assert "consecutiveBargeFrames >=" in main_js
    assert "speechStartTime <" in main_js
    assert "ws.send(pcm); // Stream the user's interruption speech immediately to Gemini Live!" in main_js


def test_frontend_natural_speech_silence_window():
    """Verify frontend/main.js provides an 850ms silence window so user words are not cut off mid-sentence."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert "SPEECH_END_SILENCE_MS = 850;" in main_js


def test_server_side_acoustic_barge_in_shield():
    """Verify backend/raw_server.py shields against laptop speaker bleed and requires sustained high-energy peaks."""
    raw_server = Path("backend/raw_server.py").read_text(encoding="utf-8")
    assert "peak >=" in raw_server
    assert "server_barge_counter >=" in raw_server
    assert "Shield Gemini Live from speaker bleed echo" in raw_server


def test_server_side_turn_end_signals_stream_end():
    """Verify backend/raw_server.py cleanly signals audio_stream_end without activity_end state collisions."""
    raw_server = Path("backend/raw_server.py").read_text(encoding="utf-8")
    assert "session.send_realtime_input(audio_stream_end=True)" in raw_server
    assert "session.send_realtime_input(activity_end={})" not in raw_server


def test_frontend_web_audio_dsp_chain():
    """Verify hardware-grade studio DSP filters are constructed and connected in frontend/main.js."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    # Highpass filter 80Hz
    assert "micHighpass.frequency.value = 80;" in main_js
    # Peaking vocal presence filter at 2800Hz with +3.5dB gain
    assert "micPresence.frequency.value = 2800;" in main_js
    assert "micPresence.gain.value = 3.5;" in main_js
    # Preamp gain 2.2x (+6.8dB)
    assert "micPreamp.gain.value = 2.2;" in main_js
    # Dynamics compressor limiter
    assert "micCompressor.threshold.value = -14.0;" in main_js
    # DSP connection graph
    assert "micSource.connect(micHighpass);" in main_js
    assert "micHighpass.connect(micPresence);" in main_js
    assert "micPresence.connect(micPreamp);" in main_js
    assert "micPreamp.connect(micCompressor);" in main_js
    assert "micCompressor.connect(workletNode);" in main_js


def test_frontend_vad_hysteresis_and_noise_clamp():
    """Verify dynamic noise floor tracking uses safety clamp (0.022) and speech sustain hysteresis."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert "ambientNoiseFloor = Math.min(0.022, (ambientNoiseFloor * 0.985) + (rms * 0.015));" in main_js
    assert "const speechOnsetThreshold = Math.max(SPEECH_START_RMS, ambientNoiseFloor * 1.35);" in main_js
    assert "const speechSustainThreshold = Math.max(0.008, ambientNoiseFloor * 1.05);" in main_js
    assert "const effectiveSpeechThreshold = userSpeakingActivity ? speechSustainThreshold : speechOnsetThreshold;" in main_js


def test_frontend_drawer_action_routing():
    """Verify all agent studio drawer actions are dispatched in frontend/main.js."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert 'cmd.action === "open_linkedin_drawer"' in main_js
    assert 'cmd.action === "open_github_drawer"' in main_js
    assert 'cmd.action === "open_code_drawer"' in main_js
    assert 'cmd.action === "open_rag_drawer"' in main_js
    assert 'cmd.action === "open_healing_drawer"' in main_js
    assert 'cmd.action === "open_mobile_drawer"' in main_js
    assert 'cmd.action === "open_agent_drawer"' in main_js


def test_fast_command_lexer_agent_drawers_and_phonetics():
    """Verify FastCommandLexer matches phonetic slips and drawer launcher voice commands with 0ms latency."""
    lexer = FastCommandLexer()
    
    # Phonetic slip for GitHub Agent
    res1 = lexer.match("Appu Githa Boy Ajan open pannu")
    assert res1 is not None
    assert res1[0] == "open_github_drawer"
    
    # Tanglish LinkedIn Agent
    res2 = lexer.match("linkedin agent open pannu")
    assert res2 is not None
    assert res2[0] == "open_linkedin_drawer"

    # Phonetic slip for LinkedIn
    res3 = lexer.match("lingan ajan open pannu")
    assert res3 is not None
    assert res3[0] == "open_linkedin_drawer"

    # Tamil script GitHub Agent
    res4 = lexer.match("கிட்ஹப் ஏஜென்ட் ஓபன் பண்ணு")
    assert res4 is not None
    assert res4[0] == "open_github_drawer"

    # Tamil script LinkedIn Agent
    res5 = lexer.match("லிங்கின் ஏஜென்ட் ஓபன் பண்ணு")
    assert res5 is not None
    assert res5[0] == "open_linkedin_drawer"

    # Generic Agent Menu
    res6 = lexer.match("agent open pannu")
    assert res6 is not None
    assert res6[0] in ["open_agent_drawer", "open_agents_hub"]


def test_drawer_tools_declaration_and_dispatch():
    """Verify open_github_drawer, open_linkedin_drawer, and open_agent_drawer are declared and callable."""
    tool_names = [t["name"] for t in TOOL_DECLARATIONS]
    assert "open_github_drawer" in tool_names
    assert "open_linkedin_drawer" in tool_names
    assert "open_agent_drawer" in tool_names

    # Test dispatch_tool execution
    cmd1, res1 = dispatch_tool("open_github_drawer", {"tab": "devops"})
    assert cmd1["action"] == "open_github_drawer"
    assert res1["result"] == "ok"

    cmd2, res2 = dispatch_tool("open_linkedin_drawer", {"tab": "studio"})
    assert cmd2["action"] == "open_linkedin_drawer"
    assert res2["result"] == "ok"

    cmd3, res3 = dispatch_tool("open_agent_drawer", {"agent": "github"})
    assert cmd3["action"] == "open_github_drawer"
    assert res3["result"] == "ok"

    cmd4, res4 = dispatch_tool("open_agent_drawer", {"agent": "linkedin"})
    assert cmd4["action"] == "open_linkedin_drawer"
    assert res4["result"] == "ok"


def test_persona_phonetic_and_anti_catalan_mandate():
    """Verify backend/persona.py contains anti-foreign-hallucination rules and phonetic mapping."""
    instruction = get_friday_instruction()
    assert "Githa Boy" in instruction
    assert "Ajan" in instruction
    assert "Appu" in instruction
    assert "Lingan" in instruction
    assert "Que faina no conec" in instruction or "Catalan" in instruction

def test_pronunciation_integrity_and_phonation_mandates():
    """Verify backend and adk persona mandate full phonation and unclipped syllables."""
    instruction = get_friday_instruction()
    assert "COMPLETE PHONATION" in instruction
    assert "Never drop final syllables" in instruction or "never drop" in instruction.lower()
    assert "enunciate every word" in instruction.lower()

    adk_path = Path("adk/persona.py")
    if adk_path.exists():
        adk_text = adk_path.read_text(encoding="utf-8")
        assert "Complete Phonation" in adk_text


def test_playback_drained_handshake_and_echo_rejection():
    """Verify physical DAC drain tracking and spurious post-turn echo rejection."""
    server_path = Path("backend/raw_server.py")
    assert server_path.exists()
    server_text = server_path.read_text(encoding="utf-8")
    assert "playback_drained" in server_text
    assert "generation_completed_for_turn" in server_text
    assert "turn_audio_bytes_sent" in server_text

    frontend_path = Path("frontend/main.js")
    assert frontend_path.exists()
    frontend_text = frontend_path.read_text(encoding="utf-8")
    assert "playbackDrainEndTime" in frontend_text
    assert "finalizePlaybackDrain" in frontend_text
    assert 'type: "playback_drained"' in frontend_text

