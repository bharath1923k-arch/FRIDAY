import pytest
import re
from pathlib import Path
from backend.raw_server import LANGUAGE_MAP
from backend.persona import get_friday_instruction, get_language_directive
from backend.fast_command_lexer import fast_command_lexer

def test_language_map_resolves_all_dialects():
    test_cases = [
        ("ta-IN", "Tamil"),
        ("ta", "Tamil"),
        ("tamil", "Tamil"),
        ("TAMIL", "Tamil"),
        ("te-IN", "Telugu"),
        ("te", "Telugu"),
        ("telugu", "Telugu"),
        ("hi-IN", "Hindi"),
        ("hi", "Hindi"),
        ("en-US", "English"),
        ("en-IN", "English (India)"),
        ("auto", "Auto-Detect"),
    ]
    for code, expected in test_cases:
        res = LANGUAGE_MAP.get(code) or LANGUAGE_MAP.get(code.lower())
        if not res:
            for k, v in LANGUAGE_MAP.items():
                if k.lower() == code.lower():
                    res = v
                    break
        assert res == expected, f"Failed for {code}: expected {expected}, got {res}"

def test_tamil_mandate_enforces_zero_english_monologues():
    directive = get_language_directive("Tamil")
    assert "CRITICAL LANGUAGE MANDATE: TAMIL" in directive
    assert "STRICT ZERO-ENGLISH-MONOLOGUE RULE" in directive
    assert "NEVER switch to an English paragraph!" in directive
    assert "You MUST ALWAYS respond in natural, authentic conversational Tamil or Tanglish." in directive

def test_persona_mandates_single_confirmation_and_zero_apology_loop():
    instr = get_friday_instruction("Tamil", "master")
    assert "ZERO-PREAMBLE & SINGLE CONFIRMATION MANDATE" in instr
    assert "NEVER emit two duplicate confirmations for the same document!" in instr
    assert "INTERRUPTION & RESUMPTION INTEGRITY (ZERO AMNESIA & ZERO APOLOGY LOOPS)" in instr
    assert "NEVER get stuck in repetitive apologies" in instr

def test_frontend_jitter_buffer_and_barge_in_parameters():
    js_content = Path("frontend/main.js").read_text(encoding="utf-8")

    # Jitter buffer cushion must be 50ms to prevent stutter
    assert "startTime = now + 0.050;" in js_content, "Jitter buffer onset must be 50ms (0.050)"
    assert "startTime = now + 0.035;" in js_content, "Jitter buffer catchup must be 35ms (0.035)"

    # Barge-In interruption immunity parameters
    assert "turnElapsed < 450" in js_content, "Barge-in grace period must be >= 450ms to absorb speaker onset"
    assert "Math.max(0.18, ambientNoiseFloor * 4.8)" in js_content, "Barge-in threshold must be 0.18 to reject speaker bleed"
    assert "consecutiveBargeFrames >= 6" in js_content, "Barge-in must require 6 consecutive frames (~192ms)"

    # Wake recognizer Tamil mapping
    assert 'wakeRecognizer.lang = "ta-IN";' in js_content, "Wake recognizer must support ta-IN"

    # Card deduplication
    assert 'existingCard.dataset.title === title' in js_content, "Knowledge canvas card must have deduplication"

def test_all_career_inquiry_variations_match():
    queries = [
        "What is my goal?",
        "What is my career goal?",
        "What I'm asking, what you're replying? I asked about my career. What is my career goal?",
        "you don't know about my career",
        "tell me about my career",
        "what do you know about my career",
        "என்னோட career பத்தி அவங்களுக்கு என்ன தெரியும்",
        "என்னோட career பத்தி உனக்கு என்ன தெரியும்",
        "career பத்தி உனக்கு என்ன தெரியும்",
        "என்னோட career goal என்ன",
        "என்னோட லட்சியம் என்ன",
    ]
    for q in queries:
        m = fast_command_lexer.match(q)
        assert m is not None, f"Query failed to match fast lexer: {q}"
        assert m[0] == "open_career_drawer"
        assert "Offensive Security & VAPT" in m[2]
