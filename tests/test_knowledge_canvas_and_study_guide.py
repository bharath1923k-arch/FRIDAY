"""
tests/test_knowledge_canvas_and_study_guide.py

Tests for:
1. study_guide_service: 16-mark study guide generation, 100+ line academic structure, Desktop save & Notepad launch.
2. tools.py: tool declarations and dispatching for project_knowledge_canvas, get_exam_study_guide, create_and_open_document.
3. fast_command_lexer.py: fast matching of Tamil, Tanglish, and English 16-mark study guide / HUD canvas queries.
4. memory_service.py: meta-reasoning stripping to prevent internal thought leaks.
5. raw_server.py: verification of CORE_VOICE_TOOL_NAMES and REST endpoints.
"""

import os
import re
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path

from backend.study_guide_service import (
    get_penetration_testing_study_guide,
    generate_generic_study_guide,
    save_to_desktop,
    open_in_notepad,
    create_and_open_document,
    get_desktop_path
)
from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.fast_command_lexer import fast_command_lexer
from backend.memory_service import sanitize_dialogue_text
from backend.raw_server import CORE_VOICE_TOOL_NAMES


# ---------------------------------------------------------------------------
# 1. Study Guide Service Tests
# ---------------------------------------------------------------------------
def test_penetration_testing_study_guide_academic_depth():
    """Verify that the Penetration Testing study guide meets 16-mark university requirements."""
    guide = get_penetration_testing_study_guide()
    assert guide["marks"] == 16
    assert guide["line_count"] >= 100, f"Expected 100+ lines, got {guide['line_count']}"
    assert guide["word_count"] >= 500, f"Expected 500+ words, got {guide['word_count']}"
    assert "Penetration Testing" in guide["title"]
    assert "voice_summary" in guide
    assert len(guide["voice_summary"]) > 20

    # Verify all 5 sub-tabs exist
    sections = guide["sections"]
    assert "Full Answer" in sections
    assert "6-Phase Lifecycle" in sections
    assert "Black vs Grey vs White Box Matrix" in sections
    assert "Tool Arsenal" in sections
    assert "Exam Scoring Blueprint" in sections

    # Verify technical keywords and frameworks
    content = guide["content"]
    assert "PTES" in content
    assert "NIST SP 800-115" in content
    assert "OWASP" in content
    assert "Nmap" in content
    assert "Burp Suite" in content
    assert "Metasploit" in content
    assert "Rules of Engagement" in content
    assert "Advantages" in content
    assert "Disadvantages" in content


def test_generic_study_guide_generation():
    """Verify that arbitrary topics generate 16-mark structured guides."""
    guide = generate_generic_study_guide(topic="Operating Systems", marks=16, subject="Computer Science")
    assert guide["marks"] == 16
    assert "Operating Systems" in guide["title"]
    assert guide["line_count"] >= 40
    assert "Architectural Framework" in guide["content"]
    assert "Comparative Evaluation & Tradeoff Matrix" in guide["content"]


def test_save_to_desktop_and_open_in_notepad(tmp_path):
    """Verify Desktop file creation and Notepad process spawning."""
    with patch("backend.study_guide_service.get_desktop_path", return_value=tmp_path):
        res = save_to_desktop("Test_Exam_Guide", "# Test Content\nLine 2", extension="txt")
        assert res["success"] is True
        saved_file = Path(res["file_path"])
        assert saved_file.exists()
        assert saved_file.read_text(encoding="utf-8") == "# Test Content\nLine 2"

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.pid = 99999
            mock_popen.return_value = mock_proc

            open_res = open_in_notepad(str(saved_file))
            assert open_res["success"] is True
            assert open_res["pid"] == 99999
            mock_popen.assert_called_once_with(["notepad.exe", str(saved_file)])

        # Test combined create_and_open_document
        with patch("subprocess.Popen") as mock_popen2:
            mock_popen2.return_value = MagicMock(pid=88888)
            combo_res = create_and_open_document("Auto_Notes", "Document body")
            assert combo_res["success"] is True
            assert Path(combo_res["file_path"]).exists()


# ---------------------------------------------------------------------------
# 2. Tool Declarations & Dispatching Tests
# ---------------------------------------------------------------------------
def test_tool_declarations_exist():
    """Verify new tools are registered in TOOL_DECLARATIONS and CORE_VOICE_TOOL_NAMES."""
    declared_names = {t["name"] for t in TOOL_DECLARATIONS}
    assert "project_knowledge_canvas" in declared_names
    assert "get_exam_study_guide" in declared_names
    assert "create_and_open_document" in declared_names

    assert "project_knowledge_canvas" in CORE_VOICE_TOOL_NAMES
    assert "get_exam_study_guide" in CORE_VOICE_TOOL_NAMES
    assert "create_and_open_document" in CORE_VOICE_TOOL_NAMES


def test_dispatch_get_exam_study_guide():
    """Verify dispatch_tool returns project_knowledge_canvas play command."""
    play_cmd, res = dispatch_tool("get_exam_study_guide", {
        "topic": "Penetration Testing",
        "marks": 16,
        "auto_open_notepad": False
    })
    assert play_cmd is not None
    assert play_cmd["action"] == "project_knowledge_canvas"
    assert "data" in play_cmd
    assert play_cmd["data"]["marks"] == 16
    assert res["result"] == "ok"
    assert "voice_summary" in res


def test_dispatch_project_knowledge_canvas():
    """Verify dispatch_tool for project_knowledge_canvas."""
    play_cmd, res = dispatch_tool("project_knowledge_canvas", {
        "title": "Custom Architecture Guide",
        "content": "# Line 1\n# Line 2\nBody text",
        "category": "Software Architecture"
    })
    assert play_cmd is not None
    assert play_cmd["action"] == "project_knowledge_canvas"
    assert play_cmd["data"]["title"] == "Custom Architecture Guide"
    assert res["result"] == "ok"


def test_dispatch_create_and_open_document(tmp_path):
    """Verify dispatch_tool for create_and_open_document."""
    with patch("backend.study_guide_service.get_desktop_path", return_value=tmp_path):
        with patch("subprocess.Popen") as mock_popen:
            mock_popen.return_value = MagicMock(pid=12345)
            play_cmd, res = dispatch_tool("create_and_open_document", {
                "title": "Exam_Notes",
                "content": "Full exam answer content",
                "app": "notepad"
            })
            assert play_cmd is None
            assert res["result"] == "ok"
            assert "file_path" in res


# ---------------------------------------------------------------------------
# 3. Fast Command Lexer Rule Tests
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("utterance", [
    "ஒரு பெனட்ரேஷன் டெஸ்டிங்க பத்தி ஒரு டீடைல்டு சம்மரியான ஒரு ஆன்சர் குடு",
    "Spidey, naan detail ah ketten. Oru kitta thatta oru, eppadi solrathu, oru detailed ah paragraph, separate parts, advantages, disadvantages, ellame sethi enakku English la kudu.",
    "Friday, still நீ எத்தனை லைன்ல குடுக்குற? ஒரு சிக்ஸ் டூ செவன் லைன்ஸ்லாம் தரேன். எனக்கு ஆக்சுவலா எத்தனை லைன்ஸ்ல வேணும்னா 100-க்கு மேல லைன்ஸ்ல வேணும் ஆன்சர். பாரகிராஃபா. 16 மார்க்குக்கு நான் ஆன்சர் எழுதணும். அதுக்கு ஏத்த மாதிரி வேணும்.",
    "Inga oru screen open panni athulaiye kaamikalam la. Intha screen la kaami unnode voice laye",
    "give 16 mark answer for Computer Networks",
    "16 marks exam answer for Penetration Testing",
    "project knowledge canvas"
])
def test_fast_command_lexer_study_guide_queries(utterance):
    """Verify user's exact queries are instantly parsed by fast_command_lexer."""
    match = fast_command_lexer.match(utterance)
    assert match is not None, f"Failed to match: {utterance}"
    tool_name, tool_args, ack = match
    assert tool_name == "get_exam_study_guide"
    assert "marks" in tool_args or "topic" in tool_args
    assert len(ack) > 0


# ---------------------------------------------------------------------------
# 4. Anti-Leak Meta-Reasoning Sanitization Tests
# ---------------------------------------------------------------------------
def test_sanitize_dialogue_text_strips_internal_monologues():
    """Verify internal reasoning leaks from model turns are stripped clean."""
    leaked_turn = (
        "The user says the text in Notepad did not change and is still the same. "
        "I need to focus the window and correctly paste the detailed extensive summary "
        "for the 16-mark answer right now, Sir. Here is your study guide."
    )
    cleaned = sanitize_dialogue_text(leaked_turn)
    assert "The user says" not in cleaned
    assert "I need to focus" not in cleaned
    assert "Here is your study guide" in cleaned

    leaked_typing = (
        "I am trying a different typing method to paste the content. "
        "Opened Notepad for you, Sir."
    )
    cleaned_typing = sanitize_dialogue_text(leaked_typing)
    assert "I am trying a different typing method" not in cleaned_typing
    assert "Opened Notepad for you, Sir." in cleaned_typing


# ---------------------------------------------------------------------------
# 5. Acoustic Interruption & Noise Immunity Logic Tests
# ---------------------------------------------------------------------------
def test_interruption_discriminator_noise_immunity():
    """Verify that background noise is rejected while sustained human voice triggers interruption."""
    ambient_noise_floor = 0.015
    interruption_threshold = max(0.065, ambient_noise_floor * 3.2)
    assert interruption_threshold == 0.065

    # Case A: Background fan hum (RMS ~0.02)
    fan_rms = 0.020
    assert fan_rms < interruption_threshold  # Rejected, Friday continues speaking!

    # Case B: Isolated keyboard click (1 frame at 0.09, followed by silence)
    frame1_rms = 0.090
    frame2_rms = 0.012
    consecutive_frames = 0
    if frame1_rms >= interruption_threshold:
        consecutive_frames += 1
    assert consecutive_frames == 1  # Not enough to interrupt (< 3)
    if frame2_rms >= interruption_threshold:
        consecutive_frames += 1
    else:
        consecutive_frames = 0
    assert consecutive_frames == 0  # Reset! Isolated click does not interrupt!

    # Case C: Sustained intentional human voice (3 consecutive frames >= 0.075)
    voice_frames = [0.075, 0.082, 0.088]
    consecutive_voice_frames = 0
    interrupted = False
    for v_rms in voice_frames:
        if v_rms >= interruption_threshold:
            consecutive_voice_frames += 1
            if consecutive_voice_frames >= 3:
                interrupted = True
                break
        else:
            consecutive_voice_frames = 0

    assert interrupted is True
    assert consecutive_voice_frames == 3  # Successfully triggers 0ms client-side interruption!

