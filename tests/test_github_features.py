"""Comprehensive Tests for the 7 Advanced GitHub Agent Features.

Covers:
1. Hands-Free Voice Git: status, stage, commit, branch switching, stash
2. Pre-Push Safety Guard: test runner check & push blocking
3. Smart Merge Conflict Fixer: conflict marker detection & AI/heuristic resolution
4. Spoken GitHub Notifications & Alerts: streak risks & natural voice summaries
5. Visual Code Inspector & Selective Stager: porcelain diffs & file staging
6. Automatic App Releases & Semantic Version Bumper: version suggestion & binary asset upload
7. Security & Outdated Package Doctor: dependency auditing & health score
8. FastAPI Microservice REST API routes & voice tool dispatcher
"""
import os
import subprocess
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from starlette.testclient import TestClient

from backend.github_service import GitHubService
from backend.github_agent import app as github_agent_app
from backend.tools import dispatch_tool


@pytest.fixture
def temp_git_repo(tmp_path):
    """Create a temporary initialized Git repository."""
    repo_dir = tmp_path / "test_repo"
    repo_dir.mkdir()
    
    # Initialize Git
    subprocess.run(["git", "init"], cwd=str(repo_dir), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "Friday Test Agent"], cwd=str(repo_dir), capture_output=True)
    subprocess.run(["git", "config", "user.email", "friday@spider-suit.local"], cwd=str(repo_dir), capture_output=True)

    # Initial file
    init_file = repo_dir / "app.py"
    init_file.write_text("print('Friday Initial')", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=str(repo_dir), capture_output=True)
    subprocess.run(["git", "commit", "-m", "chore: initial commit"], cwd=str(repo_dir), capture_output=True)

    return repo_dir


@pytest.fixture
def gh_service():
    service = GitHubService()
    service._token = "mock-token-abc"
    service._username = "spider-tester"
    return service


# =========================================================================
# FEATURE 1: HANDS-FREE VOICE GIT
# =========================================================================
def test_voice_git_workflow(gh_service, temp_git_repo):
    # 1. Status clean
    st = gh_service.execute_voice_git(str(temp_git_repo), "status")
    assert st["success"] is True
    assert st["clean"] is True

    # 2. Modify file and check status dirty
    (temp_git_repo / "new_module.py").write_text("def run(): pass\n", encoding="utf-8")
    st_dirty = gh_service.execute_voice_git(str(temp_git_repo), "status")
    assert st_dirty["success"] is True
    assert st_dirty["clean"] is False

    # 3. Stage
    stage_res = gh_service.execute_voice_git(str(temp_git_repo), "stage", files=["new_module.py"])
    assert stage_res["success"] is True

    # 4. Commit
    commit_res = gh_service.execute_voice_git(str(temp_git_repo), "commit", commit_message="feat: add new module")
    assert commit_res["success"] is True
    assert "feat: add new module" in commit_res["commit_message"]

    # 5. Switch / Create Branch
    branch_res = gh_service.execute_voice_git(str(temp_git_repo), "switch_branch", branch="feature/voice-ops")
    assert branch_res["success"] is True
    assert branch_res["branch"] == "feature/voice-ops"

    # 6. Stash and Stash Pop
    (temp_git_repo / "temp.txt").write_text("wip", encoding="utf-8")
    subprocess.run(["git", "add", "temp.txt"], cwd=str(temp_git_repo), capture_output=True)
    stash_res = gh_service.execute_voice_git(str(temp_git_repo), "stash")
    assert stash_res["success"] is True

    pop_res = gh_service.execute_voice_git(str(temp_git_repo), "stash_pop")
    assert pop_res["success"] is True


# =========================================================================
# FEATURE 2: PRE-PUSH SAFETY GUARD
# =========================================================================
def test_pre_push_safety_guard_pass_and_fail(gh_service, temp_git_repo):
    # Pass scenario
    pass_res = gh_service.run_pre_push_safety_guard(
        str(temp_git_repo),
        command="python -c 'print(\"Tests passed\")'"
    )
    assert pass_res["success"] is True
    assert pass_res["passed"] is True

    # Fail scenario: tests exit with code 1
    fail_res = gh_service.run_pre_push_safety_guard(
        str(temp_git_repo),
        command="python -c 'import sys; sys.exit(1)'"
    )
    assert fail_res["success"] is True
    assert fail_res["passed"] is False

    # Integration with upload_project: blocking push if safety guard fails
    with patch.object(gh_service, "run_pre_push_safety_guard", return_value={"success": True, "passed": False, "output": "AssertionError: 1 != 2"}):
        upload_res = gh_service.upload_project(
            project_path=str(temp_git_repo),
            enable_safety_guard=True,
            bypass_safety_guard=False
        )
        assert upload_res["success"] is False
        assert upload_res.get("blocked_by_safety_guard") is True
        assert "Pre-Push Safety Guard" in upload_res["error"]


# =========================================================================
# FEATURE 3: SMART MERGE CONFLICT FIXER
# =========================================================================
def test_merge_conflict_detection_and_resolution(gh_service, temp_git_repo):
    conflicted_file = temp_git_repo / "conflict_sample.py"
    conflicted_content = """def calculate_total():
<<<<<<< HEAD
    return 100 + 10
=======
    return 100 + 20
>>>>>>> feature-branch
"""
    conflicted_file.write_text(conflicted_content, encoding="utf-8")

    # 1. Detection (auto_apply=False)
    scan_res = gh_service.detect_and_resolve_conflicts(str(temp_git_repo), auto_apply=False)
    assert scan_res["success"] is True
    assert scan_res["conflicts_count"] >= 1
    assert any(f["file"] == "conflict_sample.py" for f in scan_res["files"])

    # 2. Resolution (auto_apply=True)
    resolve_res = gh_service.detect_and_resolve_conflicts(str(temp_git_repo), auto_apply=True)
    assert resolve_res["success"] is True

    # Verify conflict markers have been eliminated from the file
    resolved_text = conflicted_file.read_text(encoding="utf-8")
    assert "<<<<<<<" not in resolved_text
    assert "=======" not in resolved_text
    assert ">>>>>>>" not in resolved_text


# =========================================================================
# FEATURE 4: SPOKEN NOTIFICATIONS & ALERTS
# =========================================================================
def test_spoken_notifications_and_alerts(gh_service):
    with patch.object(gh_service, "get_streak_and_contributions", return_value={"current_streak": 7, "committed_today": False}), \
         patch.object(gh_service, "get_user_profile", return_value={"user": {"username": "spider-tester", "public_repos": 12}}), \
         patch.object(gh_service, "list_issues_and_prs", return_value={"items": [{"number": 42, "title": "Critical fix"}]}):
        
        alerts_res = gh_service.get_notifications_and_alerts()
        assert alerts_res["success"] is True
        assert alerts_res["streak_at_risk"] is True
        assert alerts_res["current_streak"] == 7
        assert any(a["type"] == "streak_risk" for a in alerts_res["alerts"])
        assert any(a["type"] == "open_issues" for a in alerts_res["alerts"])
        assert "7-day GitHub streak is at risk" in alerts_res["spoken_summary"]


# =========================================================================
# FEATURE 5: VISUAL CODE INSPECTOR & SELECTIVE STAGER
# =========================================================================
def test_diff_inspector_and_selective_stager(gh_service, temp_git_repo):
    mod_file = temp_git_repo / "app.py"
    mod_file.write_text("print('Friday Updated Code Line 1')\nprint('Line 2')", encoding="utf-8")

    new_file = temp_git_repo / "untracked.py"
    new_file.write_text("# Untracked\n", encoding="utf-8")

    # 1. Inspect diff
    diff_res = gh_service.get_working_tree_diff(str(temp_git_repo))
    assert diff_res["success"] is True
    assert diff_res["clean"] is False
    assert diff_res["files_count"] >= 2
    assert diff_res["additions"] >= 1

    # 2. Stage specific file
    stage_res = gh_service.stage_or_unstage_files(str(temp_git_repo), ["app.py"], action="stage")
    assert stage_res["success"] is True
    app_status = next(f for f in stage_res["files"] if f["file"] == "app.py")
    assert app_status["staged"] is True

    # 3. Unstage file
    unstage_res = gh_service.stage_or_unstage_files(str(temp_git_repo), ["app.py"], action="unstage")
    assert unstage_res["success"] is True
    app_status_after = next(f for f in unstage_res["files"] if f["file"] == "app.py")
    assert app_status_after["staged"] is False


# =========================================================================
# FEATURE 6: AUTOMATIC APP RELEASES & VERSION BUMPER
# =========================================================================
def test_semantic_version_bumper_and_asset_upload(gh_service, temp_git_repo):
    # 1. Version bumper suggestion
    bump_res = gh_service.suggest_and_bump_version("test-repo", str(temp_git_repo))
    assert bump_res["success"] is True
    assert bump_res["suggested_tag"].startswith("v")

    # 2. Release asset upload
    dummy_apk = temp_git_repo / "Friday.apk"
    dummy_apk.write_bytes(b"PK\x03\x04MockAPKBinaryContent")

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_resp = MagicMock()
        mock_resp.read.return_value = b'{"id": 999, "browser_download_url": "https://github.com/releases/Friday.apk"}'
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        asset_res = gh_service.upload_release_asset("test-repo", release_id=123, asset_path=str(dummy_apk))
        assert asset_res["success"] is True
        assert asset_res["name"] == "Friday.apk"
        assert asset_res["size"] == len(b"PK\x03\x04MockAPKBinaryContent")


# =========================================================================
# FEATURE 7: SECURITY & OUTDATED PACKAGE DOCTOR
# =========================================================================
def test_dependency_doctor(gh_service, temp_git_repo):
    with patch("subprocess.run") as mock_subproc:
        mock_subproc.return_value = MagicMock(
            returncode=0,
            stdout='[{"name": "requests", "version": "2.25.0", "latest_version": "2.31.0", "latest_filetype": "wheel"}]',
            stderr=''
        )
        doc_res = gh_service.audit_and_doctor_dependencies(str(temp_git_repo), auto_upgrade=False)
        assert doc_res["success"] is True
        assert doc_res["outdated_count"] == 1
        assert doc_res["health_score"] <= 100
        assert any(v["package"] == "requests" for v in doc_res["vulnerabilities"])


# =========================================================================
# FASTAPI ENDPOINTS & VOICE TOOL DISPATCHER VERIFICATION
# =========================================================================
def test_fastapi_endpoints_and_tools(gh_service, temp_git_repo):
    client = TestClient(github_agent_app)

    # 1. /api/github/diff endpoint
    res_diff = client.post("/api/github/diff", json={"path": str(temp_git_repo)})
    assert res_diff.status_code == 200
    assert res_diff.json()["success"] is True

    # 2. /api/github/git-exec endpoint
    res_git = client.post("/api/github/git-exec", json={"path": str(temp_git_repo), "action": "status"})
    assert res_git.status_code == 200
    assert res_git.json()["action"] == "status"

    # 3. /api/github/alerts endpoint
    with patch("backend.github_service.github_service.get_notifications_and_alerts", return_value={"success": True, "alerts": []}):
        res_alerts = client.get("/api/github/alerts")
        assert res_alerts.status_code == 200
        assert res_alerts.json()["success"] is True

    # 4. Voice Tool execution in backend/tools.py
    cmd, tool_res = dispatch_tool("git_voice_command", {"path": str(temp_git_repo), "action": "status"})
    assert tool_res["result"] == "ok"
    assert tool_res["action"] == "status"
