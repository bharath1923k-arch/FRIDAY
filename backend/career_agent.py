"""Friday Career Hunter & Opportunity Acquisition Agent Microservice.

Runs as a dedicated local daemon on http://127.0.0.1:8013 handling:
- Multi-channel job opportunity discovery & parsing (Hacker News, YC, LinkedIn, direct portals)
- Anti-bot and email deliverability evaluation (spam trigger detection, human-cadence throttling)
- Single-column ATS resume generation & keyword density audits
- 100% authentic skill-gap framing using the 4 engineering persuasion patterns
- Outreach message queuing and Career CRM status tracking
- REST IPC routing for Friday multi-agent cluster and Gemini Live Voice tools
"""
import sys
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.career_service import career_service
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("career-agent")

app = FastAPI(
    title="Friday Career Hunter Agent",
    description="Autonomous Multi-Channel Career & Opportunity Acquisition Microservice",
    version="1.0.0"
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


class AddOpportunityRequest(BaseModel):
    company: str
    role_title: str
    source: Optional[str] = "manual"
    job_url: Optional[str] = ""
    location: Optional[str] = "Remote"
    raw_jd: Optional[str] = ""
    salary_range: Optional[str] = ""


class ParseJDRequest(BaseModel):
    raw_jd: str
    target_role: Optional[str] = ""


class GeneratePitchRequest(BaseModel):
    company: str
    role_title: str
    recipient_name: str
    recipient_role: Optional[str] = "Hiring Manager"
    channel: Optional[str] = "email"
    missing_skills: Optional[List[str]] = None
    raw_jd: Optional[str] = ""


class GenerateATSResumeRequest(BaseModel):
    target_role: Optional[str] = None
    matching_skills: Optional[List[str]] = None
    raw_jd: Optional[str] = None


class CheckDeliverabilityRequest(BaseModel):
    subject: str
    body: str


class QueueOutreachRequest(BaseModel):
    job_id: str
    recipient_name: str
    recipient_email: str
    channel: str
    subject: str
    body: str


class DiscoverHNRequest(BaseModel):
    hiring_thread_text: str


class EvaluateCompensationRequest(BaseModel):
    salary_or_stipend: str
    location: str = "India"
    role_type: str = "internship"


class LogWinterArcRequest(BaseModel):
    study_minutes: int = 60
    labs_completed: int = 1
    threat_hunts: int = 0
    tech_posts: int = 0
    roles_applied: int = 1
    wins: Optional[List[str]] = None
    notes: str = ""
    date_str: Optional[str] = None


class VAPTScanRequest(BaseModel):
    target_host: str


# Endpoints
@app.get("/health")
async def health_check():
    """Cluster supervisor health probe for Port 8013."""
    profile = career_service.get_profile()
    return {
        "status": "ok",
        "service": "career-agent",
        "port": 8013,
        "candidate": profile.get("personal_info", {}).get("name", "Bharath K"),
        "verified_skills_count": len(career_service.get_flat_verified_skills())
    }


@app.get("/api/career/status")
async def get_status():
    """Real-time telemetry and pipeline metrics."""
    summary = career_service.get_pipeline_summary()
    return {
        "success": True,
        "agent": "Career Hunter Agent",
        "port": 8013,
        "summary": summary
    }


@app.get("/api/career/profile")
async def get_career_profile():
    """Retrieve verified ground-truth candidate profile."""
    return {"success": True, "profile": career_service.get_profile()}


@app.post("/api/career/parse_jd")
async def parse_job_description(req: ParseJDRequest):
    """Scan raw Job Description and extract matching vs missing skills."""
    verified = career_service.get_flat_verified_skills()
    analysis = career_service.ats_engine.parse_job_description(req.raw_jd, verified)
    return {"success": True, "analysis": analysis}


@app.post("/api/career/generate_pitch")
async def generate_pitch(req: GeneratePitchRequest):
    """Synthesize hyper-personalized, 100% authentic pitch with anti-bot audit."""
    pitch_data = career_service.synthesize_pitch(
        company=req.company,
        role_title=req.role_title,
        recipient_name=req.recipient_name,
        recipient_role=req.recipient_role,
        channel=req.channel,
        missing_skills=req.missing_skills,
        raw_jd=req.raw_jd
    )
    return {"success": True, "pitch": pitch_data}


@app.post("/api/career/generate_ats_resume")
async def generate_ats_resume(req: GenerateATSResumeRequest):
    """Compile single-column, 100% ATS-compliant resume with zero-table formatting."""
    profile = career_service.get_profile()
    matching_skills = req.matching_skills

    if not matching_skills and req.raw_jd:
        analysis = career_service.ats_engine.parse_job_description(
            req.raw_jd, career_service.get_flat_verified_skills()
        )
        matching_skills = analysis.get("matching_skills", [])

    compiled = career_service.ats_engine.compile_ats_resume(
        profile=profile,
        matching_skills=matching_skills,
        target_role=req.target_role
    )
    return {"success": True, "resume": compiled}


@app.post("/api/career/check_deliverability")
async def check_deliverability(req: CheckDeliverabilityRequest):
    """Audit email copy against spam triggers, all-caps, and link count."""
    eval_result = career_service.anti_bot.calculate_spam_score(req.subject, req.body)
    return {"success": True, "audit": eval_result}


@app.post("/api/career/opportunities", dependencies=[Depends(require_agent_ipc_auth)])
async def add_opportunity(req: AddOpportunityRequest):
    """Add new job lead to Career CRM."""
    opp = career_service.add_opportunity(
        company=req.company,
        role_title=req.role_title,
        source=req.source,
        job_url=req.job_url,
        location=req.location,
        raw_jd=req.raw_jd,
        salary_range=req.salary_range
    )
    return {"success": True, "opportunity": opp}


@app.post("/api/career/queue_outreach", dependencies=[Depends(require_agent_ipc_auth)])
async def queue_outreach(req: QueueOutreachRequest):
    """Queue pitch for delivery with human cadence throttle."""
    res = career_service.queue_outreach(
        job_id=req.job_id,
        recipient_name=req.recipient_name,
        recipient_email=req.recipient_email,
        channel=req.channel,
        subject=req.subject,
        body=req.body
    )
    if not res.get("success", False):
        raise HTTPException(status_code=400, detail=res.get("error", "Failed to queue outreach"))
    return res


@app.get("/api/career/pipeline")
async def get_pipeline():
    """Retrieve full pipeline overview."""
    return {"success": True, "pipeline": career_service.get_pipeline_summary()}


@app.post("/api/career/discover/hn")
async def discover_hn_jobs(req: DiscoverHNRequest):
    """Parse Hacker News 'Ask HN: Who is hiring?' thread text."""
    parsed = career_service.parse_hacker_news_hiring_post(req.hiring_thread_text)
    return {"success": True, "discovered_count": len(parsed), "opportunities": parsed}


@app.post("/api/career/discover/live_hn")
async def discover_live_hn(limit: int = Query(10, ge=1, le=50), auto_ingest: bool = Query(True)):
    """Fetch and auto-ingest latest live opportunities from Hacker News."""
    return career_service.fetch_live_hacker_news_jobs(limit=limit, auto_ingest=auto_ingest)


@app.get("/api/career/recruiters")
async def find_recruiter_targets(company: str = Query(...), role_title: str = Query("Software Engineer")):
    """Generate targeted LinkedIn Boolean search pathways for decision makers and recruiters."""
    return career_service.search_linkedin_recruiter_targets(company=company, role_title=role_title)


class UpdateStatusRequest(BaseModel):
    status: str
    notes: Optional[str] = ""


@app.patch("/api/career/opportunities/{job_id}/status", dependencies=[Depends(require_agent_ipc_auth)])
async def update_opportunity_status(job_id: str, req: UpdateStatusRequest):
    """Update status in Career CRM."""
    res = career_service.update_opportunity_status(job_id=job_id, new_status=req.status, notes=req.notes)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Failed to update status"))
    return res


@app.get("/api/career/australia/opportunities")
async def get_australian_opportunities(role_keyword: str = Query("penetration testing")):
    """Get curated Australian cyber job boards and top offensive employers."""
    return career_service.search_australian_opportunities(role_keyword=role_keyword)


@app.get("/api/career/australia/visa_roadmap")
async def get_australian_visa_roadmap(graduation_year: int = Query(2028)):
    """Get tailored legal and immigration roadmap for Australia (MATES Scheme, 482 Visa, Contractor)."""
    return career_service.evaluate_australian_visa_readiness(graduation_year=graduation_year)


@app.post("/api/career/evaluate_compensation")
async def evaluate_compensation(req: EvaluateCompensationRequest):
    """Evaluate offer against non-negotiable benchmarks: >=50k INR/mo India and 50-70 LPA international."""
    res = career_service.evaluate_compensation(
        salary_or_stipend=req.salary_or_stipend,
        location=req.location,
        role_type=req.role_type
    )
    return {"success": True, "evaluation": res}


@app.post("/api/career/winter_arc/log")
async def log_winter_arc(req: LogWinterArcRequest):
    """Log daily progress for the 10-Point Winter Arc discipline challenge."""
    res = career_service.log_winter_arc_progress(
        date_str=req.date_str,
        study_minutes=req.study_minutes,
        labs_completed=req.labs_completed,
        threat_hunts=req.threat_hunts,
        tech_posts=req.tech_posts,
        roles_applied=req.roles_applied,
        wins=req.wins,
        notes=req.notes
    )
    return res


@app.get("/api/career/winter_arc/summary")
async def get_winter_arc_summary():
    """Get active streak, total study hours, lab count, and recent daily scores."""
    return {"success": True, "summary": career_service.get_winter_arc_summary()}


@app.get("/api/career/resources")
async def get_resources(query: str = Query(""), category: Optional[str] = Query(None)):
    """Search courses, Drive folders, curated websites, and 16-domain curriculum."""
    return career_service.search_resource_vault(query=query, category=category)


@app.post("/api/career/vapt/scan")
async def run_vapt_scan(req: VAPTScanRequest):
    """Execute automated VAPT reconnaissance, port discovery, and OWASP header audit."""
    from backend.vapt_service import vapt_service
    res = await vapt_service.execute_vapt_recon(target_host=req.target_host)
    return res


@app.post("/api/career/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecuteRequest):
    """Universal tool execution endpoint for Friday cluster inter-agent delegation."""
    tool_name = req.name
    args = req.args or {}
    log.info("Career Agent executing tool '%s' with args: %s", tool_name, args)

    try:
        if tool_name in ["get_career_status", "career_status", "get_pipeline"]:
            return {"success": True, "tool_name": tool_name, "execution_result": career_service.get_pipeline_summary()}

        elif tool_name in ["parse_job_description", "analyze_job"]:
            jd = args.get("raw_jd", "")
            verified = career_service.get_flat_verified_skills()
            res = career_service.ats_engine.parse_job_description(jd, verified)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["generate_pitch", "create_job_pitch"]:
            comp = args.get("company", "")
            role = args.get("role_title", "")
            recip = args.get("recipient_name", "Engineering Manager")
            chan = args.get("channel", "email")
            jd = args.get("raw_jd", "")
            res = career_service.synthesize_pitch(
                company=comp, role_title=role, recipient_name=recip,
                channel=chan, raw_jd=jd
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["generate_ats_resume", "create_resume"]:
            role = args.get("target_role")
            jd = args.get("raw_jd")
            matching = args.get("matching_skills")
            if not matching and jd:
                analysis = career_service.ats_engine.parse_job_description(
                    jd, career_service.get_flat_verified_skills()
                )
                matching = analysis.get("matching_skills", [])
            profile = career_service.get_profile()
            res = career_service.ats_engine.compile_ats_resume(
                profile=profile, matching_skills=matching, target_role=role
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["check_spam_score", "audit_deliverability"]:
            subj = args.get("subject", "")
            body = args.get("body", "")
            res = career_service.anti_bot.calculate_spam_score(subj, body)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["add_job_opportunity", "track_job"]:
            comp = args.get("company", "")
            role = args.get("role_title", "")
            src = args.get("source", "manual")
            jd = args.get("raw_jd", "")
            loc = args.get("location", "Remote")
            res = career_service.add_opportunity(
                company=comp, role_title=role, source=src, raw_jd=jd, location=loc
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["discover_live_jobs", "fetch_hn_jobs"]:
            lim = int(args.get("limit", 10))
            ingest = bool(args.get("auto_ingest", True))
            res = career_service.fetch_live_hacker_news_jobs(limit=lim, auto_ingest=ingest)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["find_recruiter_targets", "search_recruiters"]:
            comp = args.get("company", "")
            role = args.get("role_title", "Software Engineer")
            res = career_service.search_linkedin_recruiter_targets(company=comp, role_title=role)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["search_australian_jobs", "get_australian_opportunities"]:
            kw = args.get("role_keyword", "penetration testing")
            res = career_service.search_australian_opportunities(role_keyword=kw)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["get_australian_visa_roadmap", "australian_visa_roadmap"]:
            yr = int(args.get("graduation_year", 2028))
            res = career_service.evaluate_australian_visa_readiness(graduation_year=yr)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["evaluate_compensation", "evaluate_career_compensation"]:
            sal = args.get("salary_or_stipend", "")
            loc = args.get("location", "India")
            rtype = args.get("role_type", "internship")
            res = career_service.evaluate_compensation(sal, loc, rtype)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["log_winter_arc", "log_winter_arc_progress"]:
            res = career_service.log_winter_arc_progress(
                date_str=args.get("date_str"),
                study_minutes=int(args.get("study_minutes", 60)),
                labs_completed=int(args.get("labs_completed", 1)),
                threat_hunts=int(args.get("threat_hunts", 0)),
                tech_posts=int(args.get("tech_posts", 0)),
                roles_applied=int(args.get("roles_applied", 1)),
                wins=args.get("wins"),
                notes=args.get("notes", "")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["get_winter_arc_summary", "get_winter_arc_status"]:
            res = career_service.get_winter_arc_summary()
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["search_cyber_resources", "search_resources", "get_cyber_resources"]:
            q = args.get("query", "")
            cat = args.get("category")
            res = career_service.search_resource_vault(query=q, category=cat)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name in ["run_vapt_recon_scan", "vapt_scan", "scan_target_vapt"]:
            from backend.vapt_service import vapt_service
            target = args.get("target_host") or args.get("target") or "localhost"
            res = await vapt_service.execute_vapt_recon(target_host=target)
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        else:
            raise HTTPException(status_code=400, detail=f"Unknown career tool: {tool_name}")

    except Exception as e:
        log.error(f"Error executing career tool '{tool_name}': {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
