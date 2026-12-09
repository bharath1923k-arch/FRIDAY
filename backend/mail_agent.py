"""Friday Mail Monitoring & Priority Intelligence Agent Microservice.

Runs as a dedicated local daemon on http://127.0.0.1:8012 handling:
- Continuous mailbox monitoring and real-time urgent email detection
- Multi-tier priority triage (VIP, urgency headers, security/action alerts, noise filtering)
- AI-powered executive email briefings and response drafting
- REST IPC routing for the Friday multi-agent cluster
"""
import sys
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from backend.mail_service import mail_service
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("mail-agent")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan hook: start autonomous watcher daemon on boot, stop on shutdown."""
    try:
        mail_service.watcher.start()
    except Exception as ex:
        log.warning("Could not launch watcher daemon on startup: %s", ex)
    yield
    try:
        mail_service.watcher.stop()
    except Exception as ex:
        log.warning("Could not cleanly stop watcher daemon: %s", ex)


app = FastAPI(
    title="Friday Mail Monitoring Agent",
    description="Autonomous Inbox Surveillance, AI Priority Triage & Voice Briefing Microservice",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Request Models
class ToolExecuteRequest(BaseModel):
    name: str
    args: Optional[Dict[str, Any]] = {}


class DraftRequest(BaseModel):
    uid: int
    instructions: Optional[str] = ""
    tone: Optional[str] = "professional"


class SendEmailRequest(BaseModel):
    to: str
    subject: str
    body: str
    confirm: Optional[bool] = False


class MarkReadRequest(BaseModel):
    uid: int
    account_email: Optional[str] = None


class AddVipRequest(BaseModel):
    pattern: str
    rule_type: Optional[str] = "EMAIL"
    importance_boost: Optional[float] = 0.9
    label: Optional[str] = ""


class ArchiveRequest(BaseModel):
    uid: int
    account_email: Optional[str] = None


class TriagePromotionalRequest(BaseModel):
    action: Optional[str] = "archive"


# Health and Status Endpoints
@app.get("/health")
async def health_check():
    """Cluster supervisor health probe for Port 8012."""
    cfg = mail_service.get_config()
    return {
        "status": "ok",
        "service": "mail-agent",
        "port": 8012,
        "mode": "mock" if cfg["is_mock_mode"] else "live_imap",
        "account": cfg["username"]
    }


@app.get("/api/mail/status")
async def get_status():
    """Real-time mailbox monitoring telemetry, unread totals, and urgent counts."""
    cfg = mail_service.get_config()
    inbox = mail_service.get_inbox_messages(limit=1)
    return {
        "success": True,
        "agent": "Mail Monitoring Agent",
        "port": 8012,
        "mode": "mock" if cfg["is_mock_mode"] else "live_imap",
        "account": cfg["username"],
        "unread_total": inbox.get("unread_total", 0),
        "urgent_total": inbox.get("urgent_total", 0),
        "vip_rules_count": len(mail_service.list_vip_rules())
    }


@app.get("/api/mail/inbox")
async def get_inbox(
    filter_mode: str = Query("all", pattern="^(all|unread|urgent|action|vip)$"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """Retrieve filtered email messages."""
    return mail_service.get_inbox_messages(filter_mode=filter_mode, limit=limit, offset=offset)


@app.post("/api/mail/sync")
async def sync_mailbox():
    """Trigger an immediate mailbox fetch and priority classification pass."""
    return mail_service.sync_inbox()


@app.post("/api/mail/summarize")
async def summarize_inbox(limit: int = 5):
    """Generate an AI executive voice summary of unread emails."""
    return mail_service.generate_executive_summary(limit=limit)


@app.post("/api/mail/draft", dependencies=[Depends(require_agent_ipc_auth)])
async def draft_response(req: DraftRequest):
    """Generate a draft response to an email."""
    return mail_service.draft_reply(uid=req.uid, instructions=req.instructions, tone=req.tone)


@app.post("/api/mail/send", dependencies=[Depends(require_agent_ipc_auth)])
async def send_email(req: SendEmailRequest):
    """Send an approved email via SMTP (requires explicit confirm=True)."""
    return mail_service.send_email(to=req.to, subject=req.subject, body=req.body, confirm=req.confirm)


@app.post("/api/mail/mark_read")
async def mark_read(req: MarkReadRequest):
    """Mark a message as read in cache and on the mail server."""
    return mail_service.mark_as_read(uid=req.uid, account_email=req.account_email)


@app.get("/api/mail/vip")
async def list_vips():
    """List all VIP rules."""
    return {"success": True, "rules": mail_service.list_vip_rules()}


@app.post("/api/mail/vip", dependencies=[Depends(require_agent_ipc_auth)])
async def add_vip(req: AddVipRequest):
    """Add a new VIP sender or domain pattern."""
    return mail_service.add_vip_rule(
        pattern=req.pattern,
        rule_type=req.rule_type,
        importance_boost=req.importance_boost,
        label=req.label
    )


@app.get("/api/mail/watcher/status")
async def get_watcher_status():
    """Get the active background watcher status and sync metrics."""
    return {"success": True, "watcher": mail_service.watcher.get_status()}


@app.get("/api/mail/search")
async def search_mailbox(query: str = Query(..., min_length=1), limit: int = Query(10, ge=1, le=50)):
    """Fast FTS5 indexed search across mailbox."""
    return mail_service.search_emails(query=query, limit=limit)


@app.post("/api/mail/archive", dependencies=[Depends(require_agent_ipc_auth)])
async def archive_message(req: ArchiveRequest):
    """Archive an email message."""
    return mail_service.archive_email(uid=req.uid, account_email=req.account_email)


@app.post("/api/mail/triage_promotional", dependencies=[Depends(require_agent_ipc_auth)])
async def bulk_triage_promo(req: TriagePromotionalRequest):
    """Bulk archive or mark read all promotional newsletters."""
    return mail_service.bulk_triage_promotional(action=req.action or "archive")


@app.get("/api/mail/security_audit/{uid}")
async def get_security_audit(uid: int):
    """Run full cybersecurity audit on an email (SPF, DKIM, DMARC, Spoofing)."""
    return mail_service.security_audit_email(uid=uid)


@app.get("/api/mail/extract_events/{uid}")
async def get_extracted_events(uid: int):
    """Extract actionable calendar events and deadlines from an email."""
    return mail_service.extract_deadlines_and_events(uid=uid)


@app.delete("/api/mail/vip/{pattern}", dependencies=[Depends(require_agent_ipc_auth)])
async def remove_vip(pattern: str):
    """Delete a VIP rule."""
    return mail_service.remove_vip_rule(pattern=pattern)


@app.post("/api/mail/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecuteRequest):
    """Universal tool execution endpoint for cluster inter-agent delegation."""
    tool_name = req.name
    args = req.args or {}
    log.info("Mail Agent executing tool '%s' with args: %s", tool_name, args)

    try:
        if tool_name in ["check_emails", "check_important_emails", "get_inbox"]:
            f_mode = args.get("filter_mode", "urgent" if "urgent" in tool_name else "unread")
            limit = int(args.get("limit", 10))
            res = mail_service.get_inbox_messages(filter_mode=f_mode, limit=limit)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["summarize_emails", "get_mail_briefing"]:
            limit = int(args.get("limit", 5))
            res = mail_service.generate_executive_summary(limit=limit)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "sync_inbox":
            res = mail_service.sync_inbox()
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "draft_reply":
            uid = int(args.get("uid", 0))
            inst = args.get("instructions", "")
            tone = args.get("tone", "professional")
            res = mail_service.draft_reply(uid=uid, instructions=inst, tone=tone)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "send_email":
            to = args.get("to", "")
            subj = args.get("subject", "")
            body = args.get("body", "")
            confirm = bool(args.get("confirm", False))
            res = mail_service.send_email(to=to, subject=subj, body=body, confirm=confirm)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "mark_as_read":
            uid = int(args.get("uid", 0))
            res = mail_service.mark_as_read(uid=uid)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "add_vip_rule":
            pat = args.get("pattern", "")
            rtype = args.get("rule_type", "EMAIL")
            boost = float(args.get("importance_boost", 0.9))
            lbl = args.get("label", "")
            res = mail_service.add_vip_rule(pattern=pat, rule_type=rtype, importance_boost=boost, label=lbl)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["search_emails", "find_email"]:
            q = args.get("query", "")
            lim = int(args.get("limit", 10))
            res = mail_service.search_emails(query=q, limit=lim)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["archive_email", "archive_mail"]:
            uid = int(args.get("uid", 0))
            res = mail_service.archive_email(uid=uid)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["bulk_triage_promotional", "clean_promotional_emails"]:
            action = args.get("action", "archive")
            res = mail_service.bulk_triage_promotional(action=action)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["security_audit_email", "check_email_security"]:
            uid = int(args.get("uid", 0))
            res = mail_service.security_audit_email(uid=uid)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["extract_deadlines_and_events", "extract_email_deadline"]:
            uid = int(args.get("uid", 0))
            res = mail_service.extract_deadlines_and_events(uid=uid)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "get_latest_email":
            q = args.get("query", "")
            res = mail_service.get_latest_email(query=q)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        else:
            raise HTTPException(status_code=400, detail=f"Unknown tool '{tool_name}' for Mail Agent")

    except Exception as ex:
        log.error("Execution of tool '%s' failed: %s", tool_name, ex)
        return {"success": False, "tool_name": tool_name, "error": str(ex)}
