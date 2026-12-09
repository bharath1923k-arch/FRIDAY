"""Comprehensive Multi-Angle Test Suite for Advanced Friday Mail Intelligence (Pillars 1 to 6).

Validates:
1. SQLite FTS5 Full-Text Search Engine (prefix, multi-word, keyword search).
2. Cybersecurity Sentinel (Phishing, Brand Impersonation, SPF/DKIM verification).
3. Autonomous Background Watcher Daemon (thread lifecycle, polling status).
4. Two-Way Voice Triage & Bulk Operations (archive email, bulk triage promotional).
5. Deadline & Calendar Event Extraction (deadlines, dates, times, calendar payload).
6. FastAPI REST Endpoints on Port 8012 for all new capabilities.
7. Gemini Live Tool Dispatch and Fast Command Lexer DFA matching.
"""
import time
import pytest
from starlette.testclient import TestClient

from backend.mail_service import mail_service, MailWatcherDaemon
from backend.mail_agent import app as mail_app
from backend.tools import dispatch_tool
from backend.fast_command_lexer import FastCommandLexer
from backend.security_config import FRIDAY_IPC_TOKEN, IPC_HEADER

client = TestClient(mail_app)
lexer = FastCommandLexer()


@pytest.fixture(autouse=True)
def setup_test_inbox():
    """Ensure baseline test messages are populated in memory database."""
    mail_service._sync_mock_inbox("master.bharath@ai.assistant")


# =========================================================================
# 1. SQLITE FTS5 FULL-TEXT SEARCH TESTS
# =========================================================================

def test_fts5_exact_and_prefix_search():
    res = mail_service.search_emails(query="Latency", limit=5)
    assert res["success"] is True
    assert res["match_count"] >= 1
    assert any("latency" in m["subject"].lower() or "latency" in m["snippet"].lower() for m in res["messages"])


def test_fts5_multi_word_search():
    res = mail_service.search_emails(query="cluster investigation", limit=5)
    assert res["success"] is True
    assert res["match_count"] >= 1
    assert any("investigation" in m["subject"].lower() for m in res["messages"])


def test_fts5_empty_or_whitespace_query():
    res_empty = mail_service.search_emails(query="")
    assert res_empty["success"] is False
    assert "cannot be empty" in res_empty["error"]

    res_spaces = mail_service.search_emails(query="   ")
    assert res_spaces["success"] is False


def test_fts5_no_matches_returns_clean_result():
    res = mail_service.search_emails(query="xyz999nonexistentword", limit=5)
    assert res["success"] is True
    assert res["match_count"] == 0
    assert len(res["messages"]) == 0


# =========================================================================
# 2. CYBERSECURITY SENTINEL & PHISHING / SPOOFING TESTS
# =========================================================================

def test_authentic_email_security_audit():
    headers = {"authentication-results": "spf=pass dkim=pass dmarc=pass"}
    sec = mail_service._analyze_email_security(
        sender="Google Cloud <service@google.com>",
        sender_name="Google Cloud",
        subject="Monthly Resource Statement",
        snippet="Your statement is ready",
        headers=headers
    )
    assert sec["threat_level"] == "AUTHENTIC"
    assert sec["is_spoofed"] is False
    assert sec["spf"] == "PASS"
    assert sec["dkim"] == "PASS"
    assert sec["security_score"] >= 0.9


def test_brand_impersonation_detection():
    # Sender displays "Google Security" but actual email is from an untrusted domain
    headers = {"authentication-results": "spf=neutral"}
    sec = mail_service._analyze_email_security(
        sender="Google Security <alert@fake-login-service.xyz>",
        sender_name="Google Security",
        subject="Your account is suspended",
        snippet="Click here to verify password",
        headers=headers
    )
    assert sec["threat_level"] == "PHISHING_THREAT"
    assert sec["is_spoofed"] is True
    assert any("Brand Impersonation" in r for r in sec["reasons"])
    assert sec["security_score"] <= 0.2


def test_dkim_failure_flags_phishing():
    headers = {"authentication-results": "dkim=fail spf=pass"}
    sec = mail_service._analyze_email_security(
        sender="support@legitpartner.com",
        sender_name="Legit Partner",
        subject="Invoice attached",
        snippet="Please review",
        headers=headers
    )
    assert sec["threat_level"] == "PHISHING_THREAT"
    assert any("DKIM signature failed" in r for r in sec["reasons"])


def test_phishing_email_priority_elevation():
    # A spoofed email should be elevated to SECURITY_THREAT with score 1.0
    headers = {"authentication-results": "spf=fail dkim=fail"}
    score, level, reason, action = mail_service.classify_email_priority(
        sender="Amazon Prime <fraud@unverified-deals.top>",
        subject="Amazon Urgent: Update your billing info",
        headers=headers,
        snippet="Account suspended"
    )
    assert level == "SECURITY_THREAT"
    assert score == 1.0
    assert "Phishing" in reason or "Spoofing" in reason


# =========================================================================
# 3. AUTONOMOUS BACKGROUND WATCHER DAEMON TESTS
# =========================================================================

def test_watcher_daemon_lifecycle():
    watcher = MailWatcherDaemon(service=mail_service, poll_interval=1.0)
    assert watcher.is_alive() is False

    watcher.start()
    assert watcher.is_alive() is True

    status = watcher.get_status()
    assert status["is_running"] is True
    assert status["poll_interval_seconds"] == 1.0

    watcher.stop()
    assert watcher.is_alive() is False


# =========================================================================
# 4. TWO-WAY VOICE TRIAGE & BULK ACTIONS
# =========================================================================

def test_archive_single_email():
    res = mail_service.archive_email(uid=1003)
    assert res["success"] is True
    assert res["status"] == "archived"

    # Message 1003 should no longer show up in default unarchived inbox
    inbox = mail_service.get_inbox_messages(filter_mode="all")
    uids = [m["uid"] for m in inbox.get("messages", [])]
    assert 1003 not in uids


def test_bulk_triage_promotional():
    # Ensure a promo message exists
    mail_service._sync_mock_inbox("test@example.com")
    res = mail_service.bulk_triage_promotional(action="archive")
    assert res["success"] is True
    assert "triaged_count" in res
    assert "voice_text_ta" in res
    assert "voice_text_en" in res


# =========================================================================
# 5. DEADLINE & EVENT EXTRACTION TESTS
# =========================================================================

def test_extract_deadlines_and_events():
    # Ensure message with deadline exists
    mail_service._sync_mock_inbox("master.bharath@ai.assistant")
    # Message 1001 contains "report back before 5 PM"
    ev = mail_service.extract_deadlines_and_events(uid=1001)
    assert ev["success"] is True
    assert ev["has_event"] is True
    assert "calendar_event" in ev
    assert ev["calendar_event"]["time"] != ""


def test_extract_deadlines_non_event():
    # Message 1002 is key rotation without specific time match
    ev = mail_service.extract_deadlines_and_events(uid=1002)
    assert ev["success"] is True


# =========================================================================
# 6. FASTAPI REST ENDPOINTS TESTS (PORT 8012)
# =========================================================================

def test_api_search_endpoint():
    res = client.get("/api/mail/search?query=latency&limit=3")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "messages" in data
    assert data["match_count"] >= 1


def test_api_watcher_status_endpoint():
    res = client.get("/api/mail/watcher/status")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "watcher" in data


def test_api_archive_endpoint():
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    res = client.post("/api/mail/archive", json={"uid": 1002}, headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["status"] == "archived"


def test_api_triage_promotional_endpoint():
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    res = client.post("/api/mail/triage_promotional", json={"action": "archive"}, headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "triaged_count" in data


def test_api_security_audit_endpoint():
    res = client.get("/api/mail/security_audit/1001")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "threat_level" in data


def test_api_extract_events_endpoint():
    res = client.get("/api/mail/extract_events/1001")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "has_event" in data


# =========================================================================
# 7. TOOL DISPATCH & DFA LEXER TESTS
# =========================================================================

def test_dispatch_search_emails():
    ui_cmd, res = dispatch_tool("search_emails", {"query": "latency"})
    assert res["success"] is True
    assert ui_cmd["action"] == "open_mail_drawer"
    assert res["match_count"] >= 1


def test_dispatch_bulk_triage_promotional():
    ui_cmd, res = dispatch_tool("bulk_triage_promotional", {"action": "archive"})
    assert res["success"] is True
    assert ui_cmd["action"] == "refresh_inbox"


def test_fast_command_lexer_mail_queries():
    # English search
    m1 = lexer.match("search my emails for Amazon order")
    assert m1 is not None
    assert m1[0] == "search_emails"
    assert m1[1].get("query") == "Amazon order"

    # Tanglish search
    m2 = lexer.match("NxtWave mail thedu")
    assert m2 is not None
    assert m2[0] == "search_emails"
    assert m2[1].get("query") == "NxtWave"

    # Bulk clean
    m3 = lexer.match("clean my inbox")
    assert m3 is not None
    assert m3[0] == "bulk_triage_promotional"

    # Tamil inbox clean
    m4 = lexer.match("இன்பாக்ஸை சுத்தம் பண்ணு")
    assert m4 is not None
    assert m4[0] == "bulk_triage_promotional"
