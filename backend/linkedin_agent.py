"""Spider-LinkedIn: Professional Agent Microservice for Friday AI Assistant.

Runs as a dedicated local daemon on http://127.0.0.1:8007 handling:
- Autonomous AI LinkedIn post generation (hooks, formatting, hashtags, CTAs)
- Project launch announcement posts from codebases & repositories
- Personalized connection request notes (under 300 chars) & InMail outreach
- Profile headline & 'About' section recruiter/ATS optimization
- 1-Click web sharing & authenticated LinkedIn REST API publishing
- REST IPC routing for Friday multi-agent cluster
"""
import sys
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.linkedin_service import linkedin_service
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("linkedin-agent")

app = FastAPI(title="Friday LinkedIn Professional Agent", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

MEDIA_DIR = PROJECT_ROOT / "frontend" / "media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")


class ToolExecutionRequest(BaseModel):
    name: str
    args: Optional[Dict[str, Any]] = {}


class GeneratePostRequest(BaseModel):
    topic: str
    tone: Optional[str] = "engaging"
    project_context: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    include_hashtags: Optional[bool] = True


class ProjectAnnounceRequest(BaseModel):
    project_path: str
    repo_url: Optional[str] = None
    highlights: Optional[List[str]] = None


class PublishPostRequest(BaseModel):
    content: str
    hashtags: Optional[List[str]] = None
    audience: Optional[str] = "Anyone"
    comments: Optional[str] = "Anyone"
    media_path: Optional[str] = None
    scheduled_time: Optional[str] = None
    open_browser: Optional[bool] = True
    copy_clipboard: Optional[bool] = True


class OutreachRequest(BaseModel):
    target_name: str
    target_role: str
    company: str
    purpose: Optional[str] = "networking"
    user_context: Optional[str] = None


class ProfileContextRequest(BaseModel):
    profile_url: str
    user_name: Optional[str] = None
    domain_niche: Optional[str] = None
    target_audience: Optional[str] = None


class PlaywrightPublishRequest(BaseModel):
    content: str
    audience: Optional[str] = "Anyone"
    comments: Optional[str] = "Anyone"
    media_path: Optional[str] = None
    scheduled_time: Optional[str] = None
    headless: Optional[bool] = False


class OptimizeProfileRequest(BaseModel):
    current_headline: Optional[str] = ""
    target_roles: Optional[List[str]] = None
    skills: Optional[List[str]] = None


class GitAnnounceRequest(BaseModel):
    project_path: Optional[str] = None
    commit_count: Optional[int] = 5
    tone: Optional[str] = "engaging"


class HooksRequest(BaseModel):
    topic: str
    count: Optional[int] = 5


class ViralityScoreRequest(BaseModel):
    content: str


class CarouselRequest(BaseModel):
    topic: str
    slide_count: Optional[int] = 6
    target_slides: Optional[int] = None
    key_takeaways: Optional[str] = None


class QuickOutreachRequest(BaseModel):
    prospect_info: Optional[str] = None
    prospect_input: Optional[str] = None
    purpose: Optional[str] = "networking"
    user_goal: Optional[str] = None


class UnicodeFormatRequest(BaseModel):
    text: str
    style: Optional[str] = "all"


class PracticeCaptureRequest(BaseModel):
    user_notes: Optional[str] = None


class ExportPdfCarouselRequest(BaseModel):
    topic: str
    slides: List[Dict[str, Any]]


class GenerateCodeCardRequest(BaseModel):
    code_text: str
    language: Optional[str] = "python"
    filename: Optional[str] = "solution.py"


class CommentReplyRequest(BaseModel):
    post_content: str
    comment_text: str


class AiNewsRadarRequest(BaseModel):
    custom_topic: Optional[str] = None


class ProofreadRequest(BaseModel):
    text: str



class SchedulePostRequest(BaseModel):
    content: Optional[str] = None
    text: Optional[str] = None
    scheduled_time: Optional[str] = None
    scheduled_date: Optional[str] = None
    audience: Optional[str] = "Anyone"
    comments: Optional[str] = "Anyone"
    media_url: Optional[str] = None


class PollFormatRequest(BaseModel):
    question: str
    options: List[str]
    duration: Optional[str] = "1 week"


class EventFormatRequest(BaseModel):
    event_name: str
    start_date: str
    start_time: str
    event_type: Optional[str] = "Online"
    description: Optional[str] = ""
    speakers: Optional[str] = ""

class CelebrateRequest(BaseModel):
    occasion_type: str
    details: Optional[str] = ""


class LinkAccountRequest(BaseModel):
    access_token: str
    person_urn: Optional[str] = None


@app.get("/")
async def root():
    status = linkedin_service.get_status()
    return {
        "status": "online",
        "agent": "Friday LinkedIn Professional Agent Microservice",
        "port": 8007,
        **status
    }


@app.get("/api/linkedin/status")
async def get_linkedin_status():
    return linkedin_service.get_status()


@app.post("/api/linkedin/link")
async def api_link_account(req: LinkAccountRequest):
    try:
        res = linkedin_service.link_account(token=req.access_token, person_urn=req.person_urn)
        if not res.get("success"):
            raise HTTPException(status_code=400, detail=res.get("error", "Failed to link LinkedIn account"))
        return res
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error linking LinkedIn account: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/unlink")
async def api_unlink_account():
    try:
        res = linkedin_service.unlink_account()
        return res
    except Exception as e:
        log.error(f"Error unlinking LinkedIn account: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/linkedin/profile-context")
async def api_get_profile_context():
    return linkedin_service.get_profile_context()


@app.post("/api/linkedin/profile-context")
async def api_save_profile_context(req: ProfileContextRequest):
    try:
        res = linkedin_service.save_profile_context(
            profile_url=req.profile_url,
            user_name=req.user_name,
            domain_niche=req.domain_niche,
            target_audience=req.target_audience
        )
        return res
    except Exception as e:
        log.error(f"Error saving LinkedIn profile context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/linkedin/browser-session")
async def api_get_browser_session():
    return linkedin_service.verify_browser_session()


@app.post("/api/linkedin/post/playwright")
async def api_publish_playwright(req: PlaywrightPublishRequest):
    try:
        res = linkedin_service.publish_via_playwright(
            content=req.content,
            audience=req.audience or "Post to Anyone",
            comments=req.comments or "Comments: Anyone",
            media_path=req.media_path,
            scheduled_time=req.scheduled_time,
            headless=bool(req.headless)
        )
        return res
    except Exception as e:
        log.error(f"Error in Playwright LinkedIn publish: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/post/generate")
async def api_generate_post(req: GeneratePostRequest):
    try:
        res = linkedin_service.generate_post(
            topic=req.topic,
            tone=req.tone or "engaging",
            project_context=req.project_context,
            tech_stack=req.tech_stack,
            include_hashtags=bool(req.include_hashtags)
        )
        return res
    except Exception as e:
        log.error(f"Error generating LinkedIn post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/project/announce")
async def api_announce_project(req: ProjectAnnounceRequest):
    try:
        res = linkedin_service.generate_project_launch_post(
            project_path=req.project_path,
            repo_url=req.repo_url,
            highlights=req.highlights
        )
        return res
    except Exception as e:
        log.error(f"Error announcing project on LinkedIn: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/post/publish")
async def api_publish_post(req: PublishPostRequest):
    try:
        res = linkedin_service.publish_or_share(
            content=req.content,
            hashtags=req.hashtags,
            audience=req.audience or "Post to Anyone",
            comments=req.comments or "Comments: Anyone",
            media_path=req.media_path,
            scheduled_time=req.scheduled_time,
            open_browser=bool(req.open_browser),
            copy_clipboard=bool(req.copy_clipboard)
        )
        return res
    except Exception as e:
        log.error(f"Error publishing LinkedIn post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/post/proofread")
async def api_proofread_post(req: ProofreadRequest):
    try:
        res = linkedin_service.proofread_post(text=req.text)
        return res
    except Exception as e:
        log.error(f"Error proofreading post: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@app.get("/api/linkedin/schedule/list")
async def api_get_scheduled_posts():
    return {"success": True, "posts": linkedin_service.get_scheduled_posts()}


@app.post("/api/linkedin/schedule/add")
async def api_add_scheduled_post(req: SchedulePostRequest):
    try:
        post_text = req.content or req.text or ""
        post_time = req.scheduled_time or req.scheduled_date or "Tomorrow 10:00 AM"
        res = linkedin_service.schedule_post(
            content=post_text,
            scheduled_time=post_time,
            audience=req.audience or "Anyone",
            comments=req.comments or "Anyone",
            media_url=req.media_url
        )
        return res
    except Exception as e:
        log.error(f"Error scheduling post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/linkedin/schedule/{post_id}")
async def api_cancel_scheduled_post(post_id: str):
    try:
        return linkedin_service.cancel_scheduled_post(post_id)
    except Exception as e:
        log.error(f"Error canceling scheduled post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/poll/format")
async def api_format_poll(req: PollFormatRequest):
    try:
        return linkedin_service.format_poll_post(
            question=req.question,
            options=req.options,
            duration=req.duration or "1 week"
        )
    except Exception as e:
        log.error(f"Error formatting poll: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/event/format")
async def api_format_event(req: EventFormatRequest):
    try:
        return linkedin_service.format_event_post(
            event_name=req.event_name,
            start_date=req.start_date,
            start_time=req.start_time,
            event_type=req.event_type or "Online",
            description=req.description or "",
            speakers=req.speakers or ""
        )
    except Exception as e:
        log.error(f"Error formatting event: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/auto/git")
async def api_auto_git(req: Optional[GitAnnounceRequest] = None):
    try:
        p_path = (req.project_path if req else None) or str(PROJECT_ROOT)
        c_count = (req.commit_count if req else None) or 5
        tone = (req.tone if req else None) or "engaging"
        return linkedin_service.generate_post_from_git(
            project_path=p_path,
            commit_count=c_count,
            tone=tone
        )
    except Exception as e:
        log.error(f"Error in auto git post generation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/auto/practice")
async def api_auto_practice(req: Optional[PracticeCaptureRequest] = None):
    try:
        notes = (req.user_notes if req else "") or ""
        return linkedin_service.capture_and_generate_practice_post(user_notes=notes)
    except Exception as e:
        log.error(f"Error in practice screen post generation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/auto/radar")
async def api_auto_radar(req: Optional[AiNewsRadarRequest] = None):
    try:
        topic = req.custom_topic if req else None
        return linkedin_service.generate_ai_news_radar(custom_topic=topic)
    except Exception as e:
        log.error(f"Error in AI news radar generation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/linkedin/golden-hour")
async def api_golden_hour():
    return linkedin_service.get_golden_hour_info()

@app.post("/api/linkedin/celebrate")
async def api_celebrate_occasion(req: CelebrateRequest):
    try:
        res = linkedin_service.celebrate_occasion(
            occasion_type=req.occasion_type,
            details=req.details or ""
        )
        return res
    except Exception as e:
        log.error(f"Error generating celebration post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/outreach/generate")
async def api_generate_outreach(req: OutreachRequest):
    try:
        res = linkedin_service.draft_outreach_message(
            target_name=req.target_name,
            target_role=req.target_role,
            company=req.company,
            purpose=req.purpose or "networking",
            user_context=req.user_context
        )
        return res
    except Exception as e:
        log.error(f"Error generating LinkedIn outreach: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/profile/optimize")
async def api_optimize_profile(req: OptimizeProfileRequest):
    try:
        res = linkedin_service.optimize_profile_headline(
            current_headline=req.current_headline or "",
            target_roles=req.target_roles,
            skills=req.skills
        )
        return res
    except Exception as e:
        log.error(f"Error optimizing LinkedIn profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/linkedin/posts")
async def api_get_posts(limit: int = 15):
    return {"success": True, "posts": linkedin_service.get_posts_history(limit=limit)}


@app.post("/api/linkedin/git/announce")
async def api_git_announce(req: GitAnnounceRequest):
    try:
        res = linkedin_service.generate_post_from_git(
            project_path=req.project_path,
            commit_count=req.commit_count or 5,
            tone=req.tone or "engaging"
        )
        return res
    except Exception as e:
        log.error(f"Error generating git post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/hooks/generate")
async def api_generate_hooks(req: HooksRequest):
    try:
        res = linkedin_service.generate_hooks(topic=req.topic, count=req.count or 5)
        return res
    except Exception as e:
        log.error(f"Error generating hooks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/virality/score")
async def api_score_virality(req: ViralityScoreRequest):
    try:
        res = linkedin_service.calculate_virality_score(content=req.content)
        return res
    except Exception as e:
        log.error(f"Error calculating virality: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/carousel/generate")
async def api_generate_carousel(req: CarouselRequest):
    try:
        count = req.target_slides or req.slide_count or 6
        res = linkedin_service.generate_carousel_outline(
            topic=req.topic,
            slide_count=count,
            key_takeaways=req.key_takeaways
        )
        return res
    except Exception as e:
        log.error(f"Error generating carousel: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/quick-outreach")
async def api_quick_outreach(req: QuickOutreachRequest):
    try:
        info = req.prospect_input or req.prospect_info or ""
        goal = req.user_goal or req.purpose or "networking"
        res = linkedin_service.quick_outreach(prospect_info=info, purpose=goal)
        return res
    except Exception as e:
        log.error(f"Error in quick outreach: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/format/unicode")
async def api_format_unicode(req: UnicodeFormatRequest):
    try:
        formatted = linkedin_service.format_unicode(text=req.text, style=req.style or "all")
        return {"success": True, "formatted_text": formatted}
    except Exception as e:
        log.error(f"Error formatting unicode: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/practice/capture")
async def api_capture_practice_post(req: PracticeCaptureRequest):
    try:
        res = linkedin_service.capture_and_generate_practice_post(user_notes=req.user_notes)
        return res
    except Exception as e:
        log.error(f"Error capturing practice post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/carousel/export-pdf")
async def api_export_carousel_pdf(req: ExportPdfCarouselRequest):
    try:
        res = linkedin_service.render_carousel_pdf(topic=req.topic, slides=req.slides)
        return res
    except Exception as e:
        log.error(f"Error rendering carousel PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/code-card/generate")
async def api_generate_code_card(req: GenerateCodeCardRequest):
    try:
        res = linkedin_service.render_code_card(
            code_text=req.code_text,
            language=req.language or "python",
            filename=req.filename or "solution.py"
        )
        return res
    except Exception as e:
        log.error(f"Error generating code card: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/comments/reply")
async def api_generate_comment_replies(req: CommentReplyRequest):
    try:
        res = linkedin_service.generate_comment_replies(
            post_content=req.post_content,
            comment_text=req.comment_text
        )
        return res
    except Exception as e:
        log.error(f"Error generating comment replies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/linkedin/schedule/golden-hour")
async def api_get_golden_hour():
    try:
        res = linkedin_service.get_golden_hour_info()
        return res
    except Exception as e:
        log.error(f"Error calculating golden hour: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/radar/generate")
async def api_generate_ai_radar(req: AiNewsRadarRequest):
    try:
        res = linkedin_service.generate_ai_news_radar(custom_topic=req.custom_topic)
        return res
    except Exception as e:
        log.error(f"Error generating AI news radar post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class VaultPostRequest(BaseModel):
    file_id: str
    user_prompt: Optional[str] = ""


@app.post("/api/linkedin/post-from-vault")
async def api_post_from_vault(req: VaultPostRequest):
    try:
        res = linkedin_service.create_post_from_vault_file(file_id=req.file_id, user_prompt=req.user_prompt or "")
        return res
    except Exception as e:
        log.error(f"Error creating post from vault file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/linkedin/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_linkedin_tool(req: ToolExecutionRequest):
    """IPC tool execution endpoint called by Friday Multi-Agent Gateway (Port 8000)."""
    name = req.name
    args = req.args or {}
    log.info(f"LinkedIn Agent executing tool '{name}' with args {args}")

    if name == "generate_linkedin_post":
        topic = args.get("topic", "Software engineering insights")
        tone = args.get("tone", "engaging")
        context = args.get("project_context", None)
        tech = args.get("tech_stack", None)
        res = linkedin_service.generate_post(topic=topic, tone=tone, project_context=context, tech_stack=tech)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "composer",
                "draft": res.get("content", "")
            },
            "execution_result": {
                "status": "success",
                "message": f"Generated {tone} LinkedIn post on '{topic}'. Opened in LinkedIn Composer.",
                **res
            }
        }

    elif name == "publish_linkedin_post":
        content = args.get("content", "")
        hashtags = args.get("hashtags", None)
        preview_only = bool(args.get("preview_only", False))

        if preview_only:
            return {
                "play_command": {"action": "open_linkedin_drawer", "tab": "composer", "draft": content},
                "execution_result": {"status": "preview", "content": content}
            }

        res = linkedin_service.publish_or_share(content=content, hashtags=hashtags, open_browser=True)
        return {
            "play_command": {
                "action": "linkedin_shared",
                "share_url": res.get("share_url"),
                "mode": res.get("mode")
            },
            "execution_result": {
                "status": "success",
                "message": res.get("message"),
                **res
            }
        }

    elif name == "share_project_on_linkedin":
        p_path = args.get("project_path", str(PROJECT_ROOT))
        r_url = args.get("repo_url", None)
        highlights = args.get("highlights", None)
        res = linkedin_service.generate_project_launch_post(project_path=p_path, repo_url=r_url, highlights=highlights)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "project",
                "draft": res.get("content", "")
            },
            "execution_result": {
                "status": "success",
                "message": f"Crafted LinkedIn launch post for project '{res.get('project_name')}'. Ready in composer.",
                **res
            }
        }

    elif name == "draft_linkedin_outreach":
        name_t = args.get("target_name", "Connection")
        role_t = args.get("target_role", "Engineer")
        comp = args.get("company", "Tech Company")
        purp = args.get("purpose", "networking")
        res = linkedin_service.draft_outreach_message(target_name=name_t, target_role=role_t, company=comp, purpose=purp)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "outreach",
                "outreach": res
            },
            "execution_result": {
                "status": "success",
                "message": f"Drafted personalized connection note and InMail for {name_t} ({role_t} at {comp}).",
                **res
            }
        }

    elif name == "optimize_linkedin_profile":
        head = args.get("current_headline", "")
        roles = args.get("target_roles", None)
        skills = args.get("skills", None)
        res = linkedin_service.optimize_profile_headline(current_headline=head, target_roles=roles, skills=skills)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "optimize",
                "optimization": res
            },
            "execution_result": {
                "status": "success",
                "message": "Generated 4 high-impact LinkedIn headlines and an About section rewrite.",
                **res
            }
        }

    elif name == "create_linkedin_post_from_git":
        p_path = args.get("project_path", str(PROJECT_ROOT))
        commits = int(args.get("commit_count", 5))
        res = linkedin_service.generate_post_from_git(project_path=p_path, commit_count=commits)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "studio",
                "draft": res.get("content", "")
            },
            "execution_result": {
                "status": "success",
                "message": "Synthesized viral LinkedIn post from recent git commits.",
                **res
            }
        }

    elif name == "generate_linkedin_carousel":
        topic = args.get("topic", "Software Architecture")
        slides = int(args.get("slide_count", 6))
        res = linkedin_service.generate_carousel_outline(topic=topic, slide_count=slides)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "carousel",
                "carousel": res
            },
            "execution_result": {
                "status": "success",
                "message": f"Generated {slides}-slide LinkedIn carousel for '{topic}'.",
                **res
            }
        }

    elif name == "score_linkedin_post":
        content = args.get("content", "")
        res = linkedin_service.calculate_virality_score(content=content)
        return {
            "play_command": {"action": "open_linkedin_drawer", "tab": "studio"},
            "execution_result": {
                "status": "success",
                "message": f"Post virality score: {res.get('score')}/100 (Grade: {res.get('grade')}).",
                **res
            }
        }

    elif name == "open_linkedin_drawer":
        tab = args.get("tab", "studio")
        return {
            "play_command": {"action": "open_linkedin_drawer", "tab": tab},
            "execution_result": {"status": "success", "message": f"Opened LinkedIn Drawer on {tab} tab."}
        }

    elif name == "capture_learning_screenshot_post":
        notes = args.get("user_notes", None)
        res = linkedin_service.capture_and_generate_practice_post(user_notes=notes)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "composer",
                "draft": res.get("post_content", ""),
                "media_url": res.get("media_url"),
                "hashtags": res.get("hashtags", [])
            },
            "execution_result": {
                **res,
                "status": "success",
                "post_status": res.get("status", "VERIFIED_READY_TO_POST"),
                "message": f"Captured active practice screen! Formulated learning-in-public post with verified screenshot ({res.get('screenshot_path')})."
            }
        }

    elif name == "generate_ai_news_radar":
        topic = args.get("topic", None)
        res = linkedin_service.generate_ai_news_radar(custom_topic=topic)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "composer",
                "draft": res.get("post_content", ""),
                "hashtags": res.get("hashtags", [])
            },
            "execution_result": {
                "status": "success",
                "message": "Synthesized AI News & ArXiv Thought-Leadership post for LinkedIn.",
                **res
            }
        }

    elif name == "create_post_from_vault_file":
        f_id = args.get("file_id", "")
        u_prompt = args.get("user_prompt", "")
        res = linkedin_service.create_post_from_vault_file(file_id=f_id, user_prompt=u_prompt)
        return {
            "play_command": {
                "action": "open_linkedin_drawer",
                "tab": "composer",
                "draft": res.get("post_content", ""),
                "media_url": res.get("media_url"),
                "hashtags": res.get("hashtags", [])
            },
            "execution_result": {
                "status": "success" if res.get("success") else "error",
                "message": f"Formulated LinkedIn post from attached vault file '{res.get('filename')}'.",
                **res
            }
        }

    elif name == "link_linkedin_profile_context":
        p_url = args.get("profile_url", "")
        u_name = args.get("user_name", None)
        d_niche = args.get("domain_niche", None)
        t_audience = args.get("target_audience", None)
        res = linkedin_service.save_profile_context(p_url, u_name, d_niche, t_audience)
        return {
            "play_command": {"action": "open_linkedin_drawer", "tab": "link"},
            "execution_result": {
                "status": "success" if res.get("success") else "error",
                "message": res.get("message", "Updated LinkedIn profile context."),
                **res
            }
        }

    elif name == "verify_linkedin_browser_session":
        res = linkedin_service.verify_browser_session()
        return {
            "play_command": {"action": "open_linkedin_drawer", "tab": "link"},
            "execution_result": {
                "status": "success",
                "message": res.get("message"),
                **res
            }
        }

    return {
        "play_command": None,
        "execution_result": {"status": "error", "message": f"Unknown tool '{name}'"}
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8007, log_level="info")
