"""End-to-End Test Suite for GitHub & Strategic Career Upgrades.

Verifies:
1. Tool Declarations and Dispatchers for:
   - run_bounty_scope_recon
   - generate_lab_writeup
   - scan_repo_secrets
   - get_tata_sprint_status
2. High-speed FastCommandLexer DFA triggers in English, Tamil, and Tanglish.
3. Bug Bounty Scope Recon Service & Subdomain Discovery.
4. PTES / 16-Mark Lab Scribe Walkthrough Generator.
5. Zero-Trust Git Secret Shield & Shannon Entropy Scanner.
6. Winter Arc TATA Cyber Simulation Sentinel & Dark-Glass SVG Streak Badge.
7. Frontend drawer and tab DOM integrity across index.html.
"""
import pytest
from pathlib import Path
from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.fast_command_lexer import fast_command_lexer
from backend.vapt_service import vapt_service
from backend.pentest_scribe_service import pentest_scribe_service
from backend.security.secret_shield import secret_shield_scanner, shannon_entropy
from backend.career_service import career_service


def test_tool_declarations_present():
    names = {t["name"] for t in TOOL_DECLARATIONS}
    assert "run_bounty_scope_recon" in names
    assert "generate_lab_writeup" in names
    assert "scan_repo_secrets" in names
    assert "get_tata_sprint_status" in names


def test_dispatch_run_bounty_scope_recon():
    play_cmd, result = dispatch_tool("run_bounty_scope_recon", {"scope": "localhost", "wordlist_size": "fast"})
    assert play_cmd is not None
    assert play_cmd["action"] == "open_vapt_drawer"
    assert play_cmd["tab"] == "bounty"
    assert result["result"] == "ok"
    assert "bounty_recon" in result
    recon = result["bounty_recon"]
    assert "scope_target" in recon
    assert "assets" in recon
    assert "report_markdown" in recon


def test_dispatch_generate_lab_writeup():
    play_cmd, result = dispatch_tool(
        "generate_lab_writeup",
        {
            "lab_name": "PortSwigger SQLi Lab",
            "platform": "PortSwigger",
            "target_ip": "10.10.14.5",
            "difficulty": "Medium",
            "auto_open_notepad": False
        }
    )
    assert play_cmd is not None
    assert play_cmd["action"] == "open_vapt_drawer"
    assert play_cmd["tab"] == "writeup"
    assert result["result"] == "ok"
    assert "writeup" in result
    writeup = result["writeup"]
    assert writeup["lab_name"] == "PortSwigger SQLi Lab"
    assert writeup["lines_count"] >= 50
    assert writeup["word_count"] >= 300
    assert "markdown_content" in writeup


def test_dispatch_scan_repo_secrets():
    play_cmd, result = dispatch_tool("scan_repo_secrets", {})
    assert play_cmd is not None
    assert play_cmd["action"] == "open_vapt_drawer"
    assert play_cmd["tab"] == "secrets"
    assert result["result"] == "ok"
    assert "secret_shield" in result
    shield = result["secret_shield"]
    assert "is_clean" in shield
    assert "entropy_threshold" in shield
    assert shield["entropy_threshold"] == 4.75


def test_dispatch_get_tata_sprint_status():
    play_cmd, result = dispatch_tool("get_tata_sprint_status", {})
    assert play_cmd is not None
    assert play_cmd["action"] == "open_career_drawer"
    assert play_cmd["tab"] == "winterarc"
    assert result["result"] == "ok"
    assert "tata_sprint" in result
    sprint = result["tata_sprint"]
    assert sprint["sprint_name"] == "TATA Virtual Cyber Security Internship Simulation"
    assert sprint["overall_completion_pct"] >= 60
    assert len(sprint["tasks"]) >= 3


def test_fast_lexer_bounty_recon():
    cmd1, args1, _ = fast_command_lexer.match("run bounty recon")
    assert cmd1 == "open_vapt_drawer"
    assert args1.get("tab") == "bounty"

    cmd2, args2, _ = fast_command_lexer.match("பவுண்டி ரீகான்")
    assert cmd2 == "open_vapt_drawer"
    assert args2.get("tab") == "bounty"


def test_fast_lexer_lab_scribe():
    cmd1, args1, _ = fast_command_lexer.match("generate lab writeup")
    assert cmd1 == "open_vapt_drawer"
    assert args1.get("tab") == "writeup"

    cmd2, args2, _ = fast_command_lexer.match("லேப் ரைட் அப்")
    assert cmd2 == "open_vapt_drawer"
    assert args2.get("tab") == "writeup"


def test_fast_lexer_secret_shield():
    cmd1, args1, _ = fast_command_lexer.match("scan secrets")
    assert cmd1 == "open_vapt_drawer"
    assert args1.get("tab") == "secrets"

    cmd2, args2, _ = fast_command_lexer.match("சீக்ரெட் ஷீல்ட்")
    assert cmd2 == "open_vapt_drawer"
    assert args2.get("tab") == "secrets"


def test_fast_lexer_tata_sprint():
    cmd1, args1, _ = fast_command_lexer.match("check tata sprint")
    assert cmd1 == "open_career_drawer"
    assert args1.get("tab") == "winterarc"

    cmd2, args2, _ = fast_command_lexer.match("டாடா இன்டர்ன்ஷிப்")
    assert cmd2 == "open_career_drawer"
    assert args2.get("tab") == "winterarc"


def test_secret_shield_entropy_and_detection():
    # Low entropy plain string
    low_ent = shannon_entropy("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
    assert low_ent < 1.0

    # High entropy cryptographic key
    high_ent = shannon_entropy("s7F#9kL!2pQz8vB$1mXw4eRt6yUo0iPa")
    assert high_ent > 4.5

    # Test leak detection on synthetic content (valid 41-char Gemini key)
    leaks = secret_shield_scanner.scan_content(
        content='GEMINI_API_KEY = "AIzaSy' + ('B' * 35) + '"',
        filename="test_config.py"
    )
    assert len(leaks) >= 1
    assert any("Gemini" in l["rule"] for l in leaks)


def test_winter_arc_svg_badge_generation():
    svg_text = career_service.generate_winter_arc_badge_svg()
    badge_path = Path("backend/data/winter_arc_streak.svg")
    assert badge_path.exists()
    assert "<svg" in svg_text
    assert "WINTER ARC" in svg_text


def test_frontend_index_dom_elements():
    index_path = Path("frontend/index.html")
    assert index_path.exists()
    content = index_path.read_text(encoding="utf-8")

    # Verify all 16 microservice drawer and menu tags
    assert 'id="career-drawer"' in content
    assert 'id="vapt-drawer"' in content
    assert 'id="sentry-drawer"' in content
    assert 'id="mail-drawer"' in content

    # Verify new tabs inside vapt-drawer
    assert 'id="tab-btn-vapt-bounty"' in content
    assert 'id="tab-btn-vapt-writeup"' in content
    assert 'id="tab-btn-vapt-secrets"' in content

    # Verify 16 agents indicator
    assert '16 AGENTS' in content
    assert '16 / 16' in content
