"""Spider-DevOps: GitHub Agent Microservice for Friday AI Assistant.

Runs as a dedicated local daemon on http://127.0.0.1:8006 handling:
- Autonomous project uploads & Git repository provisioning
- Git commit & push pipeline
- GitHub profile, repository, and streak tracking
- REST IPC routing for Friday multi-agent cluster
"""
import sys
import logging
import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.github_service import github_service
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("github-agent")

app = FastAPI(title="Friday GitHub DevOps Agent", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class ToolExecutionRequest(BaseModel):
    name: str
    args: Optional[Dict[str, Any]] = {}


class ProjectUploadRequest(BaseModel):
    path: str
    repo_name: Optional[str] = None
    is_private: Optional[bool] = False
    description: Optional[str] = None
    branch: Optional[str] = "main"
    bypass_secret_scan: Optional[bool] = False
    generate_ci: Optional[bool] = True
    custom_commit_msg: Optional[str] = None
    enable_safety_guard: Optional[bool] = False
    bypass_safety_guard: Optional[bool] = False


class CreateIssueRequest(BaseModel):
    repo_name: str
    title: str
    body: Optional[str] = None
    labels: Optional[list] = None


class CreateReleaseRequest(BaseModel):
    repo_name: str
    tag_name: str
    target_branch: Optional[str] = "main"
    name: Optional[str] = None
    body: Optional[str] = None
    generate_ai_notes: Optional[bool] = True
    asset_path: Optional[str] = None


class DeployPagesRequest(BaseModel):
    path: str
    repo_name: Optional[str] = None
    branch: Optional[str] = "gh-pages"


class ReviewPRRequest(BaseModel):
    repo_name: str
    pull_number: int


class AutoFixIssueRequest(BaseModel):
    path: str
    repo_name: str
    issue_number: int


class InjectBadgesRequest(BaseModel):
    path: str
    repo_name: Optional[str] = None


class CreateGistRequest(BaseModel):
    description: Optional[str] = "Friday AI Code Snippet"
    files: Dict[str, str]
    is_public: Optional[bool] = False


class PathRequest(BaseModel):
    path: str


class VoiceGitRequest(BaseModel):
    path: str
    action: str
    commit_message: Optional[str] = None
    branch: Optional[str] = None
    files: Optional[list] = None


class PrePushCheckRequest(BaseModel):
    path: str
    command: Optional[str] = None


class ConflictResolveRequest(BaseModel):
    path: str
    target_branch: Optional[str] = None
    auto_apply: Optional[bool] = False


class DiffRequest(BaseModel):
    path: str
    file_path: Optional[str] = None


class StageRequest(BaseModel):
    path: str
    files: Optional[list] = None
    action: Optional[str] = "stage"


class BumpSuggestRequest(BaseModel):
    repo_name: str
    path: Optional[str] = None


class DoctorRequest(BaseModel):
    path: str
    auto_upgrade: Optional[bool] = False


class RadarAnalyzeRequest(BaseModel):
    repo: str
    force: Optional[bool] = False


class RadarScanRequest(BaseModel):
    force: Optional[bool] = False
    max_per_domain: Optional[int] = 4


@app.get("/")
async def root():
    prof = github_service.get_user_profile()
    return {
        "status": "online",
        "agent": "Friday GitHub DevOps Agent Microservice",
        "port": 8006,
        "authenticated_user": prof.get("user", {}).get("username")
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "github-agent"}


@app.get("/api/github/status")
async def get_github_status():
    prof = github_service.get_user_profile()
    if not prof.get("success"):
        return {"online": False, "error": prof.get("error")}
    return {"online": True, **prof}


@app.get("/api/github/realtime")
async def get_github_realtime(force: bool = False):
    res = await asyncio.to_thread(github_service.get_realtime_overview, force_refresh=force)
    return res


@app.get("/api/github/repos")
async def get_github_repos(limit: int = 15):
    res = github_service.list_repositories(limit=limit)
    return res


@app.get("/api/github/streak")
async def get_github_streak():
    res = await asyncio.to_thread(github_service.get_streak_and_contributions)
    return res


@app.get("/api/github/issues")
async def get_github_issues(repo_name: Optional[str] = None, state: str = "open", limit: int = 15):
    res = await asyncio.to_thread(github_service.list_issues_and_prs, repo_name=repo_name, state=state, limit=limit)
    return res


@app.post("/api/github/issues/create")
async def handle_create_issue(req: CreateIssueRequest):
    res = await asyncio.to_thread(github_service.create_issue, repo_name=req.repo_name, title=req.title, body=req.body, labels=req.labels)
    return res


@app.post("/api/github/release")
async def handle_create_release(req: CreateReleaseRequest):
    res = await asyncio.to_thread(
        github_service.create_release,
        repo_name=req.repo_name,
        tag_name=req.tag_name,
        target_branch=req.target_branch or "main",
        name=req.name,
        body=req.body,
        generate_ai_notes=bool(req.generate_ai_notes),
        asset_path=req.asset_path
    )
    return res


@app.post("/api/github/scan-secrets")
async def handle_scan_secrets(req: PathRequest):
    res = await asyncio.to_thread(github_service.scan_project_for_secrets, req.path)
    return res


@app.post("/api/github/commit-message")
async def handle_generate_commit_message(req: PathRequest):
    res = await asyncio.to_thread(github_service.generate_ai_commit_message, req.path)
    return res


@app.get("/api/github/traffic")
async def get_github_traffic(repo_name: str):
    res = await asyncio.to_thread(github_service.get_repo_traffic_and_stars, repo_name=repo_name)
    return res


@app.post("/api/github/pages/deploy")
async def handle_deploy_pages(req: DeployPagesRequest):
    res = await asyncio.to_thread(github_service.deploy_to_github_pages, project_path=req.path, repo_name=req.repo_name, branch=req.branch or "gh-pages")
    return res


@app.post("/api/github/pulls/review")
async def handle_review_pr(req: ReviewPRRequest):
    res = await asyncio.to_thread(github_service.review_pull_request, repo_name=req.repo_name, pull_number=req.pull_number)
    return res


@app.post("/api/github/issues/autofix")
async def handle_autofix_issue(req: AutoFixIssueRequest):
    res = await asyncio.to_thread(github_service.auto_fix_issue, project_path=req.path, repo_name=req.repo_name, issue_number=req.issue_number)
    return res


@app.post("/api/github/badges/inject")
async def handle_inject_badges(req: InjectBadgesRequest):
    res = await asyncio.to_thread(github_service.generate_and_inject_badges, project_path=req.path, repo_name=req.repo_name)
    return res


@app.post("/api/github/gists/create")
async def handle_create_gist(req: CreateGistRequest):
    res = await asyncio.to_thread(github_service.create_gist, description=req.description or "", files_dict=req.files, is_public=bool(req.is_public))
    return res


@app.post("/api/github/upload")
async def handle_project_upload(req: ProjectUploadRequest):
    log.info("GitHub Agent received upload request for: %s (repo=%s, private=%s, branch=%s)", req.path, req.repo_name, req.is_private, req.branch)
    res = await asyncio.to_thread(
        github_service.upload_project,
        project_path=req.path,
        repo_name=req.repo_name,
        is_private=bool(req.is_private),
        description=req.description,
        branch=req.branch or "main",
        bypass_secret_scan=bool(req.bypass_secret_scan),
        generate_ci=bool(req.generate_ci),
        custom_commit_msg=req.custom_commit_msg,
        enable_safety_guard=bool(req.enable_safety_guard),
        bypass_safety_guard=bool(req.bypass_safety_guard)
    )
    return res


@app.post("/api/github/git-exec")
async def handle_voice_git(req: VoiceGitRequest):
    res = await asyncio.to_thread(
        github_service.execute_voice_git,
        project_path=req.path,
        action=req.action,
        commit_message=req.commit_message,
        branch=req.branch,
        files=req.files
    )
    return res


@app.post("/api/github/pre-push-check")
async def handle_pre_push_check(req: PrePushCheckRequest):
    res = await asyncio.to_thread(
        github_service.run_pre_push_safety_guard,
        project_path=req.path,
        command=req.command
    )
    return res


@app.post("/api/github/conflicts/check")
async def handle_conflicts_check(req: ConflictResolveRequest):
    res = await asyncio.to_thread(
        github_service.detect_and_resolve_conflicts,
        project_path=req.path,
        target_branch=req.target_branch,
        auto_apply=False
    )
    return res


@app.post("/api/github/conflicts/resolve")
async def handle_conflicts_resolve(req: ConflictResolveRequest):
    res = await asyncio.to_thread(
        github_service.detect_and_resolve_conflicts,
        project_path=req.path,
        target_branch=req.target_branch,
        auto_apply=True
    )
    return res


@app.get("/api/github/alerts")
async def get_github_alerts(force: bool = False):
    res = await asyncio.to_thread(
        github_service.get_notifications_and_alerts,
        force_refresh=force
    )
    return res


@app.post("/api/github/diff")
async def handle_git_diff(req: DiffRequest):
    res = await asyncio.to_thread(
        github_service.get_working_tree_diff,
        project_path=req.path,
        file_path=req.file_path
    )
    return res


@app.post("/api/github/stage")
async def handle_git_stage(req: StageRequest):
    res = await asyncio.to_thread(
        github_service.stage_or_unstage_files,
        project_path=req.path,
        files=req.files or [],
        action=req.action or "stage"
    )
    return res


@app.post("/api/github/release/bump-suggest")
async def handle_bump_suggest(req: BumpSuggestRequest):
    res = await asyncio.to_thread(
        github_service.suggest_and_bump_version,
        repo_name=req.repo_name,
        project_path=req.path
    )
    return res


@app.post("/api/github/doctor/audit")
async def handle_doctor_audit(req: DoctorRequest):
    res = await asyncio.to_thread(
        github_service.audit_and_doctor_dependencies,
        project_path=req.path,
        auto_upgrade=False
    )
    return res


@app.post("/api/github/doctor/fix")
async def handle_doctor_fix(req: DoctorRequest):
    res = await asyncio.to_thread(
        github_service.audit_and_doctor_dependencies,
        project_path=req.path,
        auto_upgrade=True
    )
    return res


# -------------------------------------------------------------------------
# GitHub Continuous Radar & Deep Analysis Endpoints
# -------------------------------------------------------------------------

@app.get("/api/github/radar/monitored")
async def get_radar_monitored(force: bool = False):
    res = await asyncio.to_thread(github_service.get_monitored_radar, force_refresh=force)
    return res


@app.post("/api/github/radar/scan")
async def handle_radar_scan(req: RadarScanRequest = RadarScanRequest()):
    res = await asyncio.to_thread(
        github_service.scan_monitored_domains,
        force_refresh=bool(req.force),
        max_repos_per_domain=req.max_per_domain or 4
    )
    return res


@app.post("/api/github/radar/analyze")
async def handle_radar_analyze(req: RadarAnalyzeRequest):
    res = await asyncio.to_thread(
        github_service.deep_analyze_repository,
        repo_identifier=req.repo,
        force_reanalyze=bool(req.force)
    )
    return res


@app.post("/api/github/radar/toggle")
async def handle_radar_toggle():
    res = await asyncio.to_thread(github_service.toggle_continuous_monitor)
    return res


@app.get("/api/github/radar/status")
async def get_radar_status():
    res = await asyncio.to_thread(github_service.get_radar_status)
    return res


@app.get("/api/github/realtime/pulse")
async def get_realtime_pulse():
    res = await asyncio.to_thread(github_service.get_realtime_pulse)
    return res


@app.post("/api/github/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecutionRequest):
    t_name = req.name
    t_args = req.args or {}
    log.info("GitHub Agent executing IPC tool '%s' with args: %s", t_name, t_args)

    if t_name == "upload_project_to_github":
        path_str = t_args.get("path", "")
        repo_name = t_args.get("repo_name", None)
        is_priv = t_args.get("is_private", False)
        desc = t_args.get("description", None)
        branch = t_args.get("branch", "main")
        bypass = t_args.get("bypass_secret_scan", False)
        gen_ci = t_args.get("generate_ci", True)
        msg_custom = t_args.get("custom_commit_msg", None)

        res = await asyncio.to_thread(
            github_service.upload_project,
            project_path=path_str,
            repo_name=repo_name,
            is_private=is_priv,
            description=desc,
            branch=branch,
            bypass_secret_scan=bypass,
            generate_ci=gen_ci,
            custom_commit_msg=msg_custom
        )
        msg = res.get("message") if res.get("success") else f"Failed to upload project: {res.get('error')}"
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "play_command": {"action": "github_upload_complete", "result": res},
            "execution_result": {"status": "ok" if res.get("success") else "error", "message": msg, **res}
        }

    elif t_name == "get_github_overview":
        prof = await asyncio.to_thread(github_service.get_user_profile)
        repos = await asyncio.to_thread(github_service.list_repositories, 5)
        streak = await asyncio.to_thread(github_service.get_streak_and_contributions)
        return {
            "success": True,
            "tool_name": t_name,
            "execution_result": {
                "user": prof.get("user"),
                "streak": streak,
                "recent_repositories": repos.get("repositories", [])
            }
        }

    elif t_name == "check_github_streak":
        streak = await asyncio.to_thread(github_service.get_streak_and_contributions)
        cur_streak = streak.get("current_streak", 0)
        committed = streak.get("committed_today", False)
        msg = f"Your current GitHub streak is {cur_streak} day(s). "
        if committed:
            msg += "You have committed code today. Keep it up!"
        else:
            msg += "You haven't committed yet today. Your streak is at risk before midnight!"
        return {
            "success": True,
            "tool_name": t_name,
            "execution_result": {"status": "ok", "message": msg, **streak}
        }

    elif t_name == "get_github_issues_and_prs":
        repo_name = t_args.get("repo_name", None)
        state = t_args.get("state", "open")
        res = await asyncio.to_thread(github_service.list_issues_and_prs, repo_name=repo_name, state=state, limit=10)
        items = res.get("items", [])
        return {
            "success": True,
            "tool_name": t_name,
            "execution_result": {
                "status": "ok",
                "count": len(items),
                "items": items,
                "summary": f"Found {len(items)} {state} issue(s)/PR(s)."
            }
        }

    elif t_name == "create_github_issue":
        repo = t_args.get("repo_name", "")
        title = t_args.get("title", "")
        body = t_args.get("body", None)
        res = await asyncio.to_thread(github_service.create_issue, repo_name=repo, title=title, body=body)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "publish_github_release":
        repo = t_args.get("repo_name", "")
        tag = t_args.get("tag_name", "v1.0.0")
        name = t_args.get("name", None)
        body = t_args.get("body", None)
        res = await asyncio.to_thread(github_service.create_release, repo_name=repo, tag_name=tag, name=name, body=body)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "generate_github_commit_message":
        path_str = t_args.get("path", ".")
        res = await asyncio.to_thread(github_service.generate_ai_commit_message, path_str)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "get_github_traffic_and_stars":
        repo_name = t_args.get("repo_name", "")
        res = await asyncio.to_thread(github_service.get_repo_traffic_and_stars, repo_name)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "deploy_github_pages":
        path_str = t_args.get("path", ".")
        repo_name = t_args.get("repo_name", None)
        branch = t_args.get("branch", "gh-pages")
        res = await asyncio.to_thread(github_service.deploy_to_github_pages, path_str, repo_name, branch)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "review_github_pull_request":
        repo_name = t_args.get("repo_name", "")
        pull_num = int(t_args.get("pull_number", 1))
        res = await asyncio.to_thread(github_service.review_pull_request, repo_name, pull_num)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "auto_fix_github_issue":
        path_str = t_args.get("path", ".")
        repo_name = t_args.get("repo_name", "")
        issue_num = int(t_args.get("issue_number", 1))
        res = await asyncio.to_thread(github_service.auto_fix_issue, path_str, repo_name, issue_num)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "inject_readme_badges":
        path_str = t_args.get("path", ".")
        repo_name = t_args.get("repo_name", None)
        res = await asyncio.to_thread(github_service.generate_and_inject_badges, path_str, repo_name)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "create_github_gist":
        desc = t_args.get("description", "Friday AI Gist")
        fn = t_args.get("filename", "snippet.txt")
        content = t_args.get("content", "")
        is_pub = bool(t_args.get("is_public", False))
        res = await asyncio.to_thread(github_service.create_gist, desc, {fn: content}, is_pub)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "git_voice_command":
        p_dir = t_args.get("path", ".")
        act = t_args.get("action", "status")
        msg = t_args.get("commit_message", None)
        branch = t_args.get("branch", None)
        files = t_args.get("files", None)
        res = await asyncio.to_thread(
            github_service.execute_voice_git,
            project_path=p_dir,
            action=act,
            commit_message=msg,
            branch=branch,
            files=files
        )
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "run_pre_push_guard":
        p_dir = t_args.get("path", ".")
        cmd = t_args.get("command", None)
        res = await asyncio.to_thread(github_service.run_pre_push_safety_guard, p_dir, cmd)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "resolve_git_conflicts":
        p_dir = t_args.get("path", ".")
        branch = t_args.get("target_branch", None)
        auto_app = bool(t_args.get("auto_apply", False))
        res = await asyncio.to_thread(github_service.detect_and_resolve_conflicts, p_dir, branch, auto_app)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "get_github_alerts":
        res = await asyncio.to_thread(github_service.get_notifications_and_alerts)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "audit_project_dependencies":
        p_dir = t_args.get("path", ".")
        auto_up = bool(t_args.get("auto_upgrade", False))
        res = await asyncio.to_thread(github_service.audit_and_doctor_dependencies, p_dir, auto_up)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "radar_scan_github":
        force = bool(t_args.get("force", False))
        max_d = int(t_args.get("max_per_domain", 4))
        res = await asyncio.to_thread(github_service.scan_monitored_domains, force, max_d)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "deep_analyze_github_repo":
        repo_id = t_args.get("repo", "")
        force = bool(t_args.get("force", False))
        res = await asyncio.to_thread(github_service.deep_analyze_repository, repo_id, force)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    elif t_name == "get_github_radar_alerts":
        alerts = await asyncio.to_thread(github_service._load_radar_alerts)
        return {
            "success": True,
            "tool_name": t_name,
            "execution_result": {"alerts": alerts}
        }

    elif t_name == "toggle_github_radar_monitor":
        res = await asyncio.to_thread(github_service.toggle_continuous_monitor)
        return {
            "success": res.get("success", False),
            "tool_name": t_name,
            "execution_result": res
        }

    else:
        return {"success": False, "tool_name": t_name, "error": f"Unknown github tool: {t_name}"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.github_agent:app", host="127.0.0.1", port=8006, reload=False)

