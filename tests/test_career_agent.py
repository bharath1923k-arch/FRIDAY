"""Comprehensive Unit, Integration, Anti-Bot & Cluster Tests for Friday Career Hunter Agent (Port 8013).

Validates:
1. Ground Truth Profile Integrity & Anti-Hallucination Guardrails.
2. Anti-Bot Deliverability Engine (Spam scoring, trigger patterns, caps yelling, human-cadence throttling).
3. ATS-Compliant Resume Engine (Single-column structure, canonical headers, zero tables, keyword density).
4. Skill-Gap Framing Engine (The 4 authentic persuasion patterns: Architectural Bridge, Proof-of-Work, Rapid Ramp, Problem-First).
5. Multi-Channel Outreach Synthesizer (Cold email, LinkedIn note <300 chars, Cover letter).
6. Hacker News / YC Job Post Extraction.
7. Career Pipeline CRM Database (SQLite persistence, opportunities, queueing, status updates).
8. FastAPI Microservice REST Endpoints on Port 8013 (Health, Status, Parse JD, Generate Pitch, ATS Resume).
9. Friday Multi-Agent Cluster Integration (Subagent Router delegation, IPC Token Auth).
10. Gemini Live Voice Tool Dispatching.
"""
import pytest
from starlette.testclient import TestClient

from backend.career_service import (
    career_service,
    AntiBotEngine,
    ATSResumeEngine,
    SkillGapFramingEngine,
    CANONICAL_ATS_HEADERS
)
from backend.career_agent import app as career_app
from backend.subagent_router import subagent_router
from backend.tools import dispatch_tool
from backend.security_config import get_friday_ipc_token, IPC_HEADER

client = TestClient(career_app)


# =========================================================================
# 1. PROFILE INTEGRITY & ANTI-HALLUCINATION TESTS
# =========================================================================

def test_ground_truth_profile_loading():
    """Verify that user verified profile loads correctly with core credentials."""
    profile = career_service.get_profile()
    assert "personal_info" in profile
    assert profile["personal_info"]["name"] == "Bharath K"
    assert "verified_skills" in profile
    assert len(profile["verified_skills"]["languages"]) > 0
    assert "Python" in profile["verified_skills"]["languages"]
    assert "FastAPI" in profile["verified_skills"]["frameworks_and_libraries"]


def test_authenticity_validator_catches_hallucinations():
    """Verify that claimed skills outside the verified profile are immediately flagged."""
    valid_skills = ["Python", "FastAPI", "Docker", "SQLite"]
    is_valid, invalid = career_service.validate_authenticity(valid_skills)
    assert is_valid is True
    assert len(invalid) == 0

    fabricated_skills = ["Python", "Quantum Fortran 1970", "COBOL Mainframe 3000"]
    is_valid, invalid = career_service.validate_authenticity(fabricated_skills)
    assert is_valid is False
    assert "Quantum Fortran 1970" in invalid
    assert "COBOL Mainframe 3000" in invalid


# =========================================================================
# 2. ANTI-BOT & DELIVERABILITY ENGINE TESTS
# =========================================================================

def test_spam_score_clean_professional_email():
    """A clean, respectful cold outreach should score PRISTINE (<15)."""
    subj = "Question regarding Stripe's real-time streaming architecture"
    body = (
        "Hi Alex,\n\n"
        "I've been following Stripe's recent blog post on scaling WebSocket gateways. "
        "Recently I built FRIDAY, an autonomous multi-agent operating system coordinating 12 microservices "
        "with sub-100ms bidirectional 16kHz audio streaming.\n\n"
        "You can inspect the open-source code and tests here: https://github.com/bharath1923k-arch/FRIDAY\n\n"
        "Would you be open to a 10-minute technical chat next week if my background aligns with your team?\n\n"
        "Best regards,\nBharath K"
    )
    result = AntiBotEngine.calculate_spam_score(subj, body)
    assert result["spam_score"] < 20
    assert result["deliverability_approved"] is True
    assert result["risk_level"] in ["PRISTINE", "LOW_RISK"]
    assert len(result["triggers_found"]) == 0


def test_spam_score_detects_aggressive_triggers():
    """Aggressive spam triggers should drive score up and fail deliverability."""
    subj = "URGENT RESPONSE REQUIRED! 100% FREE GUARANTEED HIRE $$$"
    body = "CLICK HERE NOW! ACT NOW and WINNER gets an unbeatable offer! Make money immediately!!!"
    result = AntiBotEngine.calculate_spam_score(subj, body)
    assert result["spam_score"] >= 60
    assert result["deliverability_approved"] is False
    assert result["risk_level"] == "HIGH_SPAM_RISK"
    assert any("Trigger phrase" in t for t in result["triggers_found"])


def test_spam_score_detects_excessive_hyperlinks():
    """More than 2 hyperlinks in a first cold email triggers spam warnings."""
    subj = "Engineering portfolio"
    body = (
        "Hi, check my repos: https://github.com/a, https://github.com/b, https://github.com/c, and https://github.com/d. "
        "I am looking for a job as a senior engineer. Let me know if you are hiring at your company."
    )
    result = AntiBotEngine.calculate_spam_score(subj, body)
    assert any("More than 2 URLs" in t for t in result["triggers_found"])


def test_human_cadence_scheduling():
    """Verify human cadence prevents spam flooding and calculates delays."""
    # Under limit
    res_under = AntiBotEngine.calculate_human_cadence_delay(daily_sent_count=5)
    assert res_under["daily_sent_count"] == 5
    assert 12 <= res_under["delay_minutes"] <= 30

    # Over 20/day limit
    res_over = AntiBotEngine.calculate_human_cadence_delay(daily_sent_count=20)
    assert res_over["can_send_now"] is False


# =========================================================================
# 3. ATS-COMPLIANT RESUME ENGINE TESTS
# =========================================================================

def test_parse_job_description_extracts_and_matches_skills():
    """Verify JD parser matches candidate skills and detects missing ones."""
    sample_jd = (
        "We are looking for a Backend AI Engineer with strong Python and FastAPI experience. "
        "Must know Docker, Git, and PostgreSQL. Experience with Go, Kubernetes, and Kafka is a huge plus."
    )
    verified = career_service.get_flat_verified_skills()
    analysis = ATSResumeEngine.parse_job_description(sample_jd, verified)

    assert "Python" in analysis["matching_skills"]
    assert "FastAPI" in analysis["matching_skills"]
    assert "Docker" in analysis["matching_skills"]
    assert "GO" in analysis["missing_skills"] or "Go" in analysis["missing_skills"]
    assert "KUBERNETES" in analysis["missing_skills"] or "Kubernetes" in analysis["missing_skills"]
    assert analysis["match_score_pct"] > 40.0


def test_compile_ats_resume_structure():
    """Verify compiled resume meets all ATS parser standards (single-column, canonical headers, no tables)."""
    profile = career_service.get_profile()
    result = ATSResumeEngine.compile_ats_resume(
        profile=profile,
        matching_skills=["Python", "FastAPI", "Docker", "PostgreSQL"],
        target_role="Backend AI Systems Engineer"
    )
    markdown = result["markdown_resume"]
    audit = result["ats_audit"]

    # 1. Must contain all 5 canonical ATS headers
    for header in CANONICAL_ATS_HEADERS:
        assert f"## {header}" in markdown

    # 2. Must be single column (no markdown table delimiters)
    assert "-|-" not in markdown
    assert audit["single_column"] is True
    assert audit["tables_detected"] is False

    # 3. Must not have image markdown
    assert "![" not in markdown
    assert audit["images_or_icons_detected"] is False

    # 4. ATS compatibility score must be >= 95%
    assert audit["ats_compatibility_score"] >= 95


# =========================================================================
# 4. SKILL-GAP FRAMING ENGINE TESTS
# =========================================================================

def test_skill_gap_framing_architectural_bridge():
    """Verify missing skills with known bridges generate architectural bridge copy."""
    profile = career_service.get_profile()
    bridges = SkillGapFramingEngine.generate_gap_bridges(
        missing_skills=["Go", "Kubernetes"],
        profile=profile,
        target_role="Distributed Systems Engineer",
        company_name="CloudScale"
    )

    assert len(bridges) == 2
    go_bridge = next(b for b in bridges if "Go" in b["skill"])
    assert go_bridge["strategy"] == "architectural_bridge"
    assert "goroutines" in go_bridge["pitch"] or "concurrency" in go_bridge["pitch"]

    k8s_bridge = next(b for b in bridges if "Kubernetes" in b["skill"])
    assert "microservices" in k8s_bridge["pitch"] or "orchestrating" in k8s_bridge["pitch"]


def test_skill_gap_framing_fallback_proof_of_work():
    """Verify unmapped missing skills use proof-of-work and rapid-ramp pattern."""
    profile = career_service.get_profile()
    bridges = SkillGapFramingEngine.generate_gap_bridges(
        missing_skills=["Zig"],
        profile=profile,
        target_role="Systems Engineer",
        company_name="LowLatency Co"
    )
    assert len(bridges) == 1
    assert bridges[0]["strategy"] == "proof_of_work_and_ramp"
    assert "sub-100ms" in bridges[0]["pitch"]
    assert "Zig" in bridges[0]["pitch"]


# =========================================================================
# 5. MULTI-CHANNEL OUTREACH SYNTHESIZER TESTS
# =========================================================================

def test_synthesize_linkedin_note_under_300_chars():
    """LinkedIn connection notes must stay strictly under 300 characters."""
    pitch = career_service.synthesize_pitch(
        company="Vercel",
        role_title="Full Stack Engineer",
        recipient_name="Guillermo",
        channel="linkedin_note"
    )
    assert len(pitch["body"]) <= 300
    assert "Vercel" in pitch["body"]
    assert "Guillermo" in pitch["body"]


def test_synthesize_cold_email_passes_anti_bot_audit():
    """Cold email pitch must include real proof-of-work and pass anti-bot audit."""
    pitch = career_service.synthesize_pitch(
        company="OpenAI",
        role_title="AI Infrastructure Engineer",
        recipient_name="Sam",
        recipient_role="Engineering Director",
        channel="email",
        missing_skills=["Kubernetes"]
    )
    assert "Sam" in pitch["body"]
    assert "OpenAI" in pitch["body"]
    assert "FRIDAY" in pitch["body"]
    assert pitch["anti_bot_audit"]["deliverability_approved"] is True
    assert pitch["anti_bot_audit"]["spam_score"] < 25


# =========================================================================
# 6. HACKER NEWS / YC SOURCING TESTS
# =========================================================================

def test_parse_hacker_news_hiring_post():
    """Verify parsing of monthly 'Ask HN: Who is hiring?' comment format."""
    hn_comment = (
        "Linear | Senior Backend Engineer | Remote (US/EU) | Full-Time | https://linear.app\n\n"
        "Linear is looking for backend engineers who love building high-performance systems. "
        "Our stack is Node.js, TypeScript, PostgreSQL, and Redis. "
        "Reach out directly to jobs@linear.app with your GitHub."
    )
    results = career_service.parse_hacker_news_hiring_post(hn_comment)
    assert len(results) == 1
    job = results[0]
    assert job["company"] == "Linear"
    assert "Senior Backend Engineer" in job["role_title"]
    assert job["contact_email"] == "jobs@linear.app"
    assert job["source"] == "hacker_news"


# =========================================================================
# 7. CAREER CRM & SQLITE PERSISTENCE TESTS
# =========================================================================

def test_career_crm_add_and_query_opportunity():
    """Verify opportunities persist and compute real match scores."""
    raw_jd = "FastAPI, Python, Docker, WebSockets, PostgreSQL engineer wanted."
    res = career_service.add_opportunity(
        company="Retool",
        role_title="Backend Platform Engineer",
        source="hacker_news",
        location="Remote",
        raw_jd=raw_jd
    )
    assert res["job_id"].startswith("job_")
    assert res["company"] == "Retool"
    assert res["match_analysis"]["match_score_pct"] > 50.0

    summary = career_service.get_pipeline_summary()
    assert summary["total_jobs_tracked"] >= 1


def test_queue_outreach_blocks_spam_and_accepts_clean():
    """Verify queuing blocks high spam scores and accepts clean pitches."""
    job = career_service.add_opportunity(company="Brex", role_title="Full Stack Engineer")
    job_id = job["job_id"]

    # Blocked spam attempt
    blocked = career_service.queue_outreach(
        job_id=job_id,
        recipient_name="Recruiter",
        recipient_email="recruiter@brex.com",
        channel="email",
        subject="URGENT! 100% FREE HIRE $$$",
        body="CLICK HERE NOW TO HIRE ME IMMEDIATELY!!!"
    )
    assert blocked["success"] is False
    assert "Spam score too high" in blocked["error"]

    # Accepted clean attempt
    clean = career_service.queue_outreach(
        job_id=job_id,
        recipient_name="Sarah",
        recipient_email="sarah@brex.com",
        channel="email",
        subject="Question regarding Brex backend services",
        body="Hi Sarah,\n\nI admired Brex's financial infra. Built a 12-microservice system with FastAPI.\n\nBest,\nBharath"
    )
    assert clean["success"] is True
    assert clean["status"] == "queued"
    assert clean["outreach_id"].startswith("out_")


# =========================================================================
# 8. FASTAPI REST ENDPOINTS TESTS (PORT 8013)
# =========================================================================

def test_fastapi_health_endpoint():
    """Verify Port 8013 health endpoint returns 200."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["service"] == "career-agent"
    assert data["port"] == 8013


def test_fastapi_parse_jd_endpoint():
    """Verify /api/career/parse_jd endpoint."""
    res = client.post("/api/career/parse_jd", json={
        "raw_jd": "Looking for Python, FastAPI, Docker, and AWS."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "Python" in data["analysis"]["matching_skills"]


def test_fastapi_generate_ats_resume_endpoint():
    """Verify /api/career/generate_ats_resume endpoint."""
    res = client.post("/api/career/generate_ats_resume", json={
        "target_role": "Backend AI Systems Engineer"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "PROFESSIONAL SUMMARY" in data["resume"]["markdown_resume"]
    assert data["resume"]["ats_audit"]["ats_compatibility_score"] >= 95


def test_fastapi_check_deliverability_endpoint():
    """Verify /api/career/check_deliverability endpoint."""
    res = client.post("/api/career/check_deliverability", json={
        "subject": "Quick inquiry about engineering",
        "body": "Hello Alex, loved your post on microservices. Built an autonomous voice OS. Would love to chat."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["audit"]["deliverability_approved"] is True


def test_fastapi_ipc_auth_protected_endpoints():
    """Verify protected endpoints reject untrusted cross-origin requests and accept valid IPC tokens."""
    # Cross-origin request without token -> 403 Forbidden
    unauth = client.post(
        "/api/career/opportunities",
        json={"company": "Figma", "role_title": "Software Engineer"},
        headers={"Origin": "https://unauthorized-external-site.com", "Sec-Fetch-Site": "cross-site"}
    )
    assert unauth.status_code == 403

    # With valid IPC token -> 200 OK
    token = get_friday_ipc_token()
    auth_res = client.post(
        "/api/career/opportunities",
        json={"company": "Figma", "role_title": "Software Engineer"},
        headers={IPC_HEADER: token}
    )
    assert auth_res.status_code == 200
    assert auth_res.json()["opportunity"]["company"] == "Figma"


# =========================================================================
# 9. SUBAGENT ROUTER DELEGATION TESTS
# =========================================================================

def test_subagent_router_delegates_to_career_agent():
    """Verify Subagent Router recognizes 'career' or 'job' and executes tasks."""
    res = subagent_router.execute_subagent_task("career", "Check career pipeline status")
    assert "Career Agent reports" in res["spoken_summary"]
    assert "total_jobs_tracked" in res["details"]

    pitch_res = subagent_router.execute_subagent_task("job", "Generate pitch for Stripe", {
        "company": "Stripe", "role_title": "Backend Systems Engineer"
    })
    assert "Career Agent generated anti-bot pitch" in pitch_res["spoken_summary"]
    assert pitch_res["details"]["anti_bot_audit"]["deliverability_approved"] is True


# =========================================================================
# 10. GEMINI LIVE VOICE TOOL DISPATCH TESTS
# =========================================================================

def test_voice_tools_dispatch_career_functions():
    """Verify voice tool declarations dispatch smoothly."""
    # Pipeline status
    cmd1, res1 = dispatch_tool("get_career_pipeline", {})
    assert res1["result"] == "ok"
    assert "pipeline" in res1
    assert cmd1["action"] == "open_career_drawer"

    # Generate pitch
    cmd2, res2 = dispatch_tool("generate_career_pitch", {
        "company": "Datadog",
        "role_title": "Distributed Systems Engineer"
    })
    assert res2["result"] == "ok"
    assert "Datadog" in res2["pitch_details"]["body"]

    # ATS Resume
    cmd3, res3 = dispatch_tool("generate_ats_resume", {
        "target_role": "Full Stack Engineer"
    })
    assert res3["result"] == "ok"
    assert res3["ats_score"] >= 95

    # Deliverability audit
    cmd4, res4 = dispatch_tool("audit_career_deliverability", {
        "subject": "Engineering discussion",
        "body": "Hi, I admire your engineering work on distributed systems. Would love to connect."
    })
    assert res4["result"] == "ok"
    assert res4["anti_bot_audit"]["deliverability_approved"] is True


# =========================================================================
# 11. ADVANCED SOURCING & RECRUITER TARGETING TESTS
# =========================================================================

def test_fetch_live_hacker_news_jobs():
    """Verify live/curated Hacker News job discovery and ingestion."""
    res = career_service.fetch_live_hacker_news_jobs(limit=3, auto_ingest=True)
    assert res["success"] is True
    assert res["jobs_found"] >= 1
    assert res["ingested_into_crm"] >= 1


def test_search_linkedin_recruiter_targets():
    """Verify generation of Boolean search URLs for hiring managers, recruiters, and alumni."""
    res = career_service.search_linkedin_recruiter_targets(company="Netflix", role_title="Senior Platform Engineer")
    assert res["company"] == "Netflix"
    assert len(res["targets"]) == 3
    
    # Check personas
    personas = [t["persona"] for t in res["targets"]]
    assert any("Hiring Manager" in p for p in personas)
    assert any("Recruiter" in p for p in personas)
    assert any("Alumni" in p for p in personas)

    # Check search URL formatting
    hm_target = next(t for t in res["targets"] if "Hiring Manager" in t["persona"])
    assert "https://www.linkedin.com/search/results/people/" in hm_target["linkedin_search_url"]
    assert "Netflix" in hm_target["boolean_query"]


def test_update_opportunity_status_and_fastapi_endpoints():
    """Verify updating job status in CRM via career_service and REST API."""
    job = career_service.add_opportunity(company="Uber", role_title="Distributed Systems Engineer")
    job_id = job["job_id"]

    # Update via service
    upd = career_service.update_opportunity_status(job_id=job_id, new_status="interviewing", notes="Round 1 scheduled")
    assert upd["success"] is True
    assert upd["new_status"] == "interviewing"

    # Verify via REST endpoint with IPC token
    token = get_friday_ipc_token()
    res = client.patch(
        f"/api/career/opportunities/{job_id}/status",
        json={"status": "offered", "notes": "Offer letter received!"},
        headers={IPC_HEADER: token}
    )
    assert res.status_code == 200
    assert res.json()["new_status"] == "offered"

    # Verify recruiters endpoint
    rec_res = client.get("/api/career/recruiters?company=Uber&role_title=AI%20Engineer")
    assert rec_res.status_code == 200
    assert len(rec_res.json()["targets"]) == 3


# =========================================================================
# 12. AUSTRALIAN CYBERSECURITY & MATES VISA PATHWAY TESTS
# =========================================================================

def test_search_australian_opportunities():
    """Verify Australian job boards (SEEK Australia) and top offensive cyber employers."""
    res = career_service.search_australian_opportunities(role_keyword="penetration testing")
    assert "SEEK Australia" in res["australian_job_boards"][0]["platform"]
    assert "https://www.seek.com.au/" in res["australian_job_boards"][0]["url"]

    # Check top employers
    emp_names = [e["name"] for e in res["top_australian_employers"]]
    assert "Assetnote" in emp_names
    assert "Atlassian" in emp_names
    assert "Canva" in emp_names
    assert "CyberCX" in emp_names
    assert "Bugcrowd" in emp_names

    # Test via REST endpoint
    api_res = client.get("/api/career/australia/opportunities?role_keyword=penetration%20testing")
    assert api_res.status_code == 200
    assert len(api_res.json()["top_australian_employers"]) >= 5


def test_evaluate_australian_visa_readiness():
    """Verify MATES Scheme and 2028 graduation roadmap evaluation."""
    roadmap = career_service.evaluate_australian_visa_readiness(graduation_year=2028)
    assert "2028" in roadmap["candidate_status"]
    
    pathway_names = [p["pathway_name"] for p in roadmap["pathways"]]
    assert any("MATES" in p for p in pathway_names)
    assert any("Internal MNC Transfer" in p for p in pathway_names)
    assert any("Offshore Security Contractor" in p for p in pathway_names)

    # Test via REST endpoint
    api_res = client.get("/api/career/australia/visa_roadmap?graduation_year=2028")
    assert api_res.status_code == 200
    assert "MATES" in api_res.text


def test_synthesize_pitch_australian_direct_tone():
    """Verify authentic Australian tech communication style passes anti-bot deliverability."""
    pitch = career_service.synthesize_pitch(
        company="Assetnote",
        role_title="Offensive Security Researcher",
        recipient_name="Shubham",
        recipient_role="Founder & CEO",
        channel="email",
        tone="australian_direct"
    )
    assert "Hi Shubham" in pitch["body"]
    assert "Assetnote" in pitch["body"]
    assert "2028" in pitch["body"]
    assert "FRIDAY" in pitch["body"]
    assert "Cheers," in pitch["body"]
    assert pitch["anti_bot_audit"]["deliverability_approved"] is True
    assert pitch["anti_bot_audit"]["spam_score"] < 20


# =========================================================================
# 13. COMPENSATION BENCHMARK & WINTER ARC ACCOUNTABILITY TESTS
# =========================================================================

def test_compensation_evaluation_india_and_international():
    """Verify compensation evaluation against ₹50k/mo India & 50-70 LPA International."""
    # Test India below target (< 50k)
    low_res = career_service.evaluate_compensation("₹25,000 / month", location="India", role_type="internship")
    assert low_res["meets_target"] is False
    assert low_res["verdict"] == "BELOW_INDIA_TARGET"
    assert low_res["parsed_monthly_inr"] == 25000.0

    # Test India meets target (>= 50k)
    target_res = career_service.evaluate_compensation("₹60,000 / month", location="Bengaluru, India", role_type="internship")
    assert target_res["meets_target"] is True
    assert target_res["verdict"] == "TARGET_ACHIEVED_INDIA"
    assert "Meets your non-negotiable threshold of ₹50,000/month" in target_res["strategic_guidance"]

    # Test International meets 50-70 LPA target
    intl_res = career_service.evaluate_compensation("65 LPA", location="Sydney, Australia", role_type="full-time")
    assert intl_res["meets_target"] is True
    assert intl_res["verdict"] == "TARGET_ACHIEVED_INTERNATIONAL"
    assert "vital financial security for your father" in intl_res["strategic_guidance"]

    # Test International below 50 LPA
    intl_low = career_service.evaluate_compensation("30 LPA", location="Australia", role_type="full-time")
    assert intl_low["meets_target"] is False
    assert intl_low["verdict"] == "BELOW_INTERNATIONAL_TARGET"


def test_winter_arc_logging_and_streaks():
    """Verify daily 10-Point Winter Arc logging, daily scores, wins tracking, and streak calculation."""
    import datetime
    today_str = datetime.date.today().isoformat()
    yesterday_str = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()

    # Log day 1 (yesterday)
    res1 = career_service.log_winter_arc_progress(
        date_str=yesterday_str,
        study_minutes=75,
        labs_completed=2,
        threat_hunts=1,
        tech_posts=1,
        roles_applied=1,
        wins=[
            "Completed TryHackMe Linux Privilege Escalation room",
            "Scattered 0-day SSRF defense audit on Friday microservices",
            "Read 2 RFC networking specifications (DNS and TCP)",
            "Drafted technical LinkedIn post on enum4linux-ng Active Directory scanning",
            "Hit 60-minute deep work session without phone distraction"
        ],
        notes="High energy day. Fully aligned with 2028 Australia VAPT trajectory."
    )
    assert res1["success"] is True
    assert res1["daily_score"] >= 8
    assert res1["score_rating"] == "ELITE"
    assert res1["wins_recorded"] == 5

    # Log day 2 (today)
    res2 = career_service.log_winter_arc_progress(
        date_str=today_str,
        study_minutes=60,
        labs_completed=1,
        wins=["Solved PortSwigger CORS lab", "Sent outreach to Deloitte Cyber Practice"],
        notes="Solid session."
    )
    assert res2["success"] is True
    assert res2["daily_score"] >= 5

    # Check summary and streaks
    summary = career_service.get_winter_arc_summary()
    assert summary["total_logged_days"] >= 2
    assert summary["active_streak_days"] >= 1
    assert summary["total_study_hours"] >= 2.0
    assert summary["total_labs_completed"] >= 3
    assert len(summary["recent_history"]) >= 2


def test_winter_arc_and_compensation_fastapi_and_voice_tools():
    """Verify REST endpoints and Gemini Live voice tool dispatch for Winter Arc and Compensation."""
    # REST endpoint for compensation
    comp_api = client.post("/api/career/evaluate_compensation", json={
        "salary_or_stipend": "70 LPA",
        "location": "Melbourne, Australia",
        "role_type": "full-time"
    })
    assert comp_api.status_code == 200
    assert comp_api.json()["evaluation"]["meets_target"] is True

    # REST endpoint for Winter Arc log
    arc_api = client.post("/api/career/winter_arc/log", json={
        "study_minutes": 90,
        "labs_completed": 1,
        "wins": ["Win 1", "Win 2", "Win 3", "Win 4", "Win 5"]
    })
    assert arc_api.status_code == 200
    assert arc_api.json()["daily_score"] >= 7

    # REST summary
    summary_api = client.get("/api/career/winter_arc/summary")
    assert summary_api.status_code == 200
    assert summary_api.json()["summary"]["total_logged_days"] >= 1

    # Voice tool dispatch: evaluate_career_compensation
    _, v_comp = dispatch_tool("evaluate_career_compensation", {
        "salary_or_stipend": "₹75,000 / month",
        "location": "Bengaluru, India"
    })
    assert v_comp["result"] == "ok"
    assert v_comp["evaluation"]["meets_target"] is True

    # Voice tool dispatch: log_winter_arc_progress
    _, v_log = dispatch_tool("log_winter_arc_progress", {
        "study_minutes": 60,
        "labs_completed": 2,
        "wins": ["Win A", "Win B"]
    })
    assert v_log["result"] == "ok"
    assert v_log["winter_arc_log"]["success"] is True

    # Voice tool dispatch: get_winter_arc_status
    _, v_status = dispatch_tool("get_winter_arc_status", {})
    assert v_status["result"] == "ok"
    assert "active_streak_days" in v_status["winter_arc_status"]


def test_search_cyber_resource_vault():
    """Verify searching course drives, curated tools, and 16-domain curriculum."""
    # Search for CEH
    ceh_res = career_service.search_resource_vault(query="CEH")
    assert ceh_res["matching_drives_count"] >= 3
    assert any("drive.google.com" in d["url"] for d in ceh_res["course_drives"])

    # Search for Red Team
    red_res = career_service.search_resource_vault(query="Red Team")
    assert red_res["matching_drives_count"] >= 1

    # Search for regex tool
    regex_res = career_service.search_resource_vault(query="regex")
    assert regex_res["matching_sites_count"] >= 1
    assert any("regex101.com" in s["domain"] for s in regex_res["curated_websites"])

    # Test REST endpoint
    api_res = client.get("/api/career/resources?query=OffSec")
    assert api_res.status_code == 200
    assert api_res.json()["matching_drives_count"] >= 1

    # Test voice tool dispatch
    _, v_res = dispatch_tool("search_cyber_resources", {"query": "virustotal"})
    assert v_res["result"] == "ok"
    assert v_res["search_results"]["matching_sites_count"] >= 1
