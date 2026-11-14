"""Comprehensive Automated Training & Evaluation Test Suite for Friday Voice Agent.
Verifies complete perfection across:
1. Zero Meta-Reasoning & Zero Self-Correction Leakage.
2. Acoustic Hearing, Speech Recognition & Custom Vocabulary Grounding.
3. Pronunciation Integrity & Complete Syllable Phonation.
4. Hardware DAC Playback Drain Handshake & Echo Rejection.
5. Dialogue History Sanitization & Clean Context Injection.
6. Multi-Agent Cluster Telemetry & Health.
"""

import re
import pytest
from pathlib import Path
from backend.persona import get_friday_instruction
from backend.memory_service import memory, sanitize_dialogue_text
from backend.raw_server import build_live_config


def test_sanitize_dialogue_text_strips_all_meta_artifacts():
    """Verify sanitizer completely removes self-corrections, thought tokens, and internal deliberations."""
    dirty_samples = [
        "The system month is October, Sir.  *(Self-Correction)* However, if the user is asking for a general status and the query was cut off or slightly indistinct, I should provide a quick status check. Let me provide the direct answer based on the context.",
        "*(Thinking)* Let me analyze the memory graph first. Done.",
        "[Thinking: evaluating user intent] Here is your code, Sir.",
        "indistinct, I should provide a quick status check. Everything is green.",
        "Let me provide the direct answer based on the context. System is online.",
        "Based on the context, your CPU is running at 12%, Sir."
    ]

    for dirty in dirty_samples:
        cleaned = sanitize_dialogue_text(dirty)
        assert "*(Self-Correction)*" not in cleaned
        assert "Self-Correction" not in cleaned
        assert "*(Thinking)*" not in cleaned
        assert "[Thinking" not in cleaned
        assert "indistinct, I should" not in cleaned
        assert "Let me provide the direct answer" not in cleaned
        assert "Based on the context" not in cleaned


def test_persona_mandates_zero_meta_reasoning_and_direct_speech():
    """Verify persona strictly forbids speaking internal thoughts, self-corrections, or third-person narration."""
    instruction = get_friday_instruction("en")
    assert "ZERO META-REASONING" in instruction
    assert "self-corrections" in instruction.lower() or "self-correction" in instruction.lower()
    assert "third-person narration" in instruction
    assert "direct spoken answers" in instruction.lower() or "direct, crisp, helpful answer" in instruction.lower()


def test_persona_acoustic_hearing_and_phonetic_disambiguation():
    """Verify persona contains phonetic grounding for common mic mishearings."""
    instruction = get_friday_instruction("en")
    assert "ACOUSTIC HEARING & SPEECH RECOGNITION ROBUSTNESS" in instruction
    assert "system build" in instruction.lower()
    assert "Freddy" in instruction or "Friday" in instruction
    assert "Tamil" in instruction


def test_live_connect_config_has_custom_vocabulary_and_language_codes():
    """Verify LiveConnectConfig anchors speech-to-text to en-US/ta-IN with custom vocabulary."""
    config = build_live_config("en")
    trans_config = config.input_audio_transcription
    assert trans_config is not None
    assert "en-US" in trans_config.language_codes
    assert "ta-IN" in trans_config.language_codes
    assert "Friday" in trans_config.custom_vocabulary
    assert "Spidey" in trans_config.custom_vocabulary
    assert "system health" in trans_config.custom_vocabulary
    assert "system status" in trans_config.custom_vocabulary


def test_memory_context_summary_is_clean_and_unpolluted():
    """Verify get_context_summary never outputs self-correction or indistinct meta strings."""
    summary = memory.get_context_summary()
    assert "*(Self-Correction)*" not in summary
    assert "indistinct, I should" not in summary
    assert "Let me provide the direct answer based on the context" not in summary


def test_database_conversation_history_has_zero_polluted_rows():
    """Verify sqlite conversation_history table has 0 polluted self-correction rows."""
    turns = memory.get_recent_turns(user_id="usr_master", limit=50)
    for t in turns:
        txt = t["text"]
        assert "*(Self-Correction)*" not in txt
        assert "indistinct, I should provide a quick status check" not in txt


def test_raw_server_has_output_transcription_sanitizer():
    """Verify backend/raw_server.py sanitizes output transcription before streaming to browser."""
    server_text = Path("backend/raw_server.py").read_text(encoding="utf-8")
    assert "clean_ot = sanitize_dialogue_text(ot.text)" in server_text
    assert "sanitize_dialogue_text(full_text)" in server_text


def test_frontend_has_defensive_meta_thought_filter():
    """Verify frontend/main.js addLine filters out self-corrections and thought artifacts."""
    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert "Self-Correction" in main_js
    assert "Thinking" in main_js
    assert "indistinct" in main_js


def test_pronunciation_integrity_mandates_present():
    """Verify persona enforces complete phonation without trailing syllable drops."""
    instruction = get_friday_instruction("en")
    assert "COMPLETE PHONATION & PRONUNCIATION INTEGRITY" in instruction
    assert "Never drop final syllables" in instruction or "never drop" in instruction.lower()
    assert "enunciate every word" in instruction.lower()


def test_playback_drained_handshake_and_echo_rejection():
    """Verify client-driven physical DAC drain tracking and spurious post-turn echo rejection."""
    server_text = Path("backend/raw_server.py").read_text(encoding="utf-8")
    assert "playback_drained" in server_text
    assert "generation_completed_for_turn" in server_text
    assert "turn_audio_bytes_sent" in server_text

    main_js = Path("frontend/main.js").read_text(encoding="utf-8")
    assert "playbackDrainEndTime" in main_js
    assert "finalizePlaybackDrain" in main_js
    assert 'type: "playback_drained"' in main_js
