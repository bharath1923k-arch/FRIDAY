"""Comprehensive Unit, Integration & Security Tests for Friday Mail Monitoring Agent (Port 8012).

Validates:
1. Multi-tier importance & urgency classification heuristics (VIP, urgency headers, security, promo dampening).
2. VIP rules CRUD operations and SQLite persistence.
3. Offline mock sync and database ingestion.
4. Executive voice summary and structured response drafting.
5. SMTP send guard and two-step confirmation.
6. FastAPI REST endpoints on Port 8012 (health, status, inbox, sync, draft, execute).
7. Inter-agent subagent delegation routing and Gemini Live tool dispatch.
"""
import pytest
from starlette.testclient import TestClient

from backend.mail_service import mail_service, decode_mime_header_value, sanitize_snippet
from backend.mail_agent import app as mail_app
from backend.subagent_router import execute_subagent_task, subagent_router
from backend.tools import dispatch_tool
from backend.security_config import FRIDAY_IPC_TOKEN, IPC_HEADER

client = TestClient(mail_app)


# =========================================================================
# 1. MIME DECODING & SANITIZATION TESTS
# =========================================================================

def test_decode_mime_header_value():
    # Plain text
    assert decode_mime_header_value("Meeting at 3 PM") == "Meeting at 3 PM"
    # Empty
    assert decode_mime_header_value("") == ""
    # RFC 2047 UTF-8 encoded
    encoded = "=?utf-8?B?8J+TqCBGcmVlIGRpc2NvdW50?="
    decoded = decode_mime_header_value(encoded)
    assert "Free discount" in decoded


def test_sanitize_snippet_masks_sensitive_data():
    raw = "Your Google verification code is 492018. Credit card 4111-2222-3333-4444 approved. <p>Hello World</p>"
    clean = sanitize_snippet(raw)
    assert "[OTP-REDACTED]" in clean
    assert "492018" not in clean
    assert "[CARD-REDACTED]" in clean
    assert "4111-2222-3333-4444" not in clean
    assert "<p>" not in clean


# =========================================================================
# 2. 4-TIER IMPORTANCE & URGENCIES CLASSIFIER TESTS
# =========================================================================

@pytest.mark.parametrize("sender,subject,headers,snippet,expected_level", [
    # VIP Whitelist Domain
    ("lead@company.com", "Project updates", {}, "Sprint notes", "URGENT"),
    # RFC Urgency Header
    ("random@external.org", "Weekly Sync", {"x-priority": "1"}, "Can we meet?", "URGENT"),
    ("random@external.org", "System status", {"importance": "high"}, "Check this out", "URGENT"),
    # Urgent Keywords
    ("ops@infra.net", "CRITICAL: Server Outage in Region East", {}, "Multiple nodes down", "URGENT"),
    ("alex@tech.io", "Immediate action required for deployment", {}, "Build failure", "URGENT"),
    # Security Notice (Action Required)
    ("aws@amazon.com", "AWS Notice: Unusual password reset attempt detected", {}, "New login from Tokyo", "ACTION_REQUIRED"),
    ("no-reply@bank.com", "Verify your identity for payment transfer", {}, "Transfer pending", "ACTION_REQUIRED"),
    # Action Required
    ("hr@partner.com", "Please review and sign employment contract", {}, "DocuSign document attached", "ACTION_REQUIRED"),
    # Promotional Noise Dampening
    ("deals@store.com", "50% off your next purchase! Weekend sale", {"list-unsubscribe": "<mailto:unsub@store.com>"}, "Unsubscribe here", "PROMOTIONAL"),
    ("digest@newsletter.ai", "AI Weekly Digest #42: New developments", {"list-unsubscribe": "<unsub>"}, "News from around the world", "PROMOTIONAL"),
    # Normal
    ("friend@gmail.com", "Coffee this weekend?", {}, "Let me know if you are free on Saturday afternoon", "NORMAL"),
])
def test_classify_email_priority(sender, subject, headers, snippet, expected_level):
    score, level, reason, action = mail_service.classify_email_priority(sender, subject, headers, snippet)
    assert level == expected_level
    if expected_level == "URGENT":
        assert score >= 0.85
    elif expected_level == "ACTION_REQUIRED":
        assert 0.65 <= score < 0.85
    elif expected_level == "PROMOTIONAL":
        assert score <= 0.30


# =========================================================================
# 3. VIP RULES CRUD TESTS
# =========================================================================

def test_vip_rules_crud():
    pat = "test_vip_partner@vipdomain.org"
    add_res = mail_service.add_vip_rule(pattern=pat, rule_type="EMAIL", importance_boost=0.95, label="Key Partner")
    assert add_res["success"] is True

    rules = mail_service.list_vip_rules()
    patterns = [r["pattern"] for r in rules]
    assert pat in patterns

    # Classification should pick it up
    score, level, reason, _ = mail_service.classify_email_priority(pat, "Regular hello", {}, "Hey there")
    assert level == "URGENT"
    assert score >= 0.95

    # Remove rule
    del_res = mail_service.remove_vip_rule(pat)
    assert del_res["success"] is True


# =========================================================================
# 4. INBOX SYNC, CACHING & EXECUTIVE SUMMARY TESTS
# =========================================================================

def test_mock_inbox_sync_and_persistence():
    sync_res = mail_service.sync_inbox()
    assert sync_res["success"] is True
    assert sync_res["mode"] in ("mock", "live_imap")

    inbox_urgent = mail_service.get_inbox_messages(filter_mode="urgent")
    assert inbox_urgent["success"] is True

    inbox_all = mail_service.get_inbox_messages(filter_mode="all")
    assert inbox_all["success"] is True


def test_executive_summary_generation():
    summary = mail_service.generate_executive_summary()
    assert summary["success"] is True
    assert "briefing_text" in summary
    assert "Sir, you have" in summary["briefing_text"]


def test_draft_reply_and_send_guard(monkeypatch):
    # Ensure a message exists for drafting
    mail_service._sync_mock_inbox("test.user@company.com")
    draft = mail_service.draft_reply(uid=1001, instructions="I am investigating the gateway nodes right now.", tone="concise")
    assert draft["success"] is True
    assert "Re:" in draft["subject"]
    assert "investigating the gateway nodes" in draft["draft_body"]

    # Send without confirmation -> MUST be blocked by safety guard
    blocked = mail_service.send_email(to="cto@company.com", subject="Update", body="Working on it", confirm=False)
    assert blocked["success"] is False
    assert "Confirmation barrier active" in blocked["error"]

    # Send with confirmation -> mock SMTP to avoid actual network delivery during test
    monkeypatch.setattr(mail_service, "get_config", lambda: {
        "username": "test@domain.com", "password": "", "imap_server": "", "imap_port": 993,
        "smtp_server": "", "smtp_port": 465, "use_ssl": True, "is_mock_mode": True
    })
    allowed = mail_service.send_email(to="cto@company.com", subject="Update", body="Working on it", confirm=True)
    assert allowed["success"] is True
    assert allowed["mode"] == "mock"


# =========================================================================
# 5. FASTAPI REST API TESTS (PORT 8012)
# =========================================================================

def test_api_health():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["port"] == 8012


def test_api_status():
    res = client.get("/api/mail/status")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["port"] == 8012
    assert "unread_total" in data
    assert "urgent_total" in data


def test_api_inbox_and_sync():
    sync_res = client.post("/api/mail/sync")
    assert sync_res.status_code == 200

    inbox_res = client.get("/api/mail/inbox?filter_mode=urgent&limit=10")
    assert inbox_res.status_code == 200
    inbox_data = inbox_res.json()
    assert inbox_data["success"] is True
    assert "messages" in inbox_data


def test_api_summarize():
    res = client.post("/api/mail/summarize?limit=3")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "briefing_text" in data


def test_api_execute_tool_delegation():
    # Test checking emails via IPC execute
    headers = {IPC_HEADER: FRIDAY_IPC_TOKEN}
    payload = {
        "name": "check_important_emails",
        "args": {"filter_mode": "urgent", "limit": 5}
    }
    res = client.post("/api/mail/execute", json=payload, headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["tool_name"] == "check_important_emails"
    assert "execution_result" in data


# =========================================================================
# 6. SUBAGENT ROUTER & VOICE TOOLS DISPATCH TESTS
# =========================================================================

def test_subagent_router_delegation_to_mail():
    res = execute_subagent_task(target_agent="mail", task="check urgent emails")
    assert res["success"] is True
    assert res["agent_key"] == "mail"
    assert res["port"] == 8012
    assert "Mail Agent" in res["spoken_summary"]


def test_tool_dispatch_check_important_emails():
    ui_cmd, tool_res = dispatch_tool("check_important_emails", {"filter_mode": "urgent"})
    assert tool_res["result"] == "ok"
    assert "messages" in tool_res
    assert ui_cmd["action"] == "open_mail_drawer"


def test_tool_dispatch_sync_mailbox():
    ui_cmd, tool_res = dispatch_tool("sync_mailbox", {})
    assert tool_res["result"] == "ok"
    assert ui_cmd["action"] == "open_mail_drawer"
