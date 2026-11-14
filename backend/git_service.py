"""Autonomous Git & Terminal Dev Co-Pilot Service for Friday Voice Assistant.

Provides hands-free voice Git operations (status, diff, smart commit, push, branch creation)
and Terminal Auto-Healing with failure traceback diagnosis.
"""
import subprocess
import os
import re
import logging
from pathlib import Path
from typing import Dict, Any, Optional

log = logging.getLogger("git-service")


def _run_git(args: list, cwd: str = ".") -> tuple[int, str, str]:
    """Execute git command safely in target directory."""
    try:
        p = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15
        )
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except Exception as e:
        return -1, "", str(e)


def git_status(repo_path: str = ".") -> Dict[str, Any]:
    """Get Git branch name, modified files, staged files, and untracked files."""
    rc_branch, branch, _ = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_path)
    if rc_branch != 0:
        return {"success": False, "error": "Not a valid git repository or git not found."}

    rc_status, status_out, _ = _run_git(["status", "-s"], cwd=repo_path)
    
    modified = []
    staged = []
    untracked = []

    if status_out:
        for line in status_out.splitlines():
            if len(line) < 3:
                continue
            x = line[0]
            y = line[1]
            fname = line[3:].strip()
            if x in ["M", "A", "D", "R"]:
                staged.append(fname)
            if y in ["M", "D"]:
                modified.append(fname)
            if x == "?" and y == "?":
                untracked.append(fname)

    total_changes = len(modified) + len(staged) + len(untracked)
    summary_msg = f"On branch '{branch}'. "
    if total_changes == 0:
        summary_msg += "Working tree is clean. Nothing to commit."
    else:
        summary_msg += f"{len(staged)} staged, {len(modified)} modified, {len(untracked)} untracked files."

    return {
        "success": True,
        "branch": branch,
        "clean": total_changes == 0,
        "total_changes": total_changes,
        "staged": staged,
        "modified": modified,
        "untracked": untracked,
        "summary": summary_msg
    }


def git_diff_summary(repo_path: str = ".") -> Dict[str, Any]:
    """Get summarized diff statistics showing files changed, additions, and deletions."""
    rc, stat_out, _ = _run_git(["diff", "--stat"], cwd=repo_path)
    rc_cached, stat_cached, _ = _run_git(["diff", "--cached", "--stat"], cwd=repo_path)

    combined_stat = (stat_cached + "\n" + stat_out).strip()
    if not combined_stat:
        return {
            "success": True,
            "has_diff": False,
            "summary": "No uncommitted diffs found. Working directory matches HEAD."
        }

    lines = combined_stat.splitlines()
    summary_line = lines[-1] if lines else "Files modified."

    return {
        "success": True,
        "has_diff": True,
        "stat": combined_stat,
        "summary": f"Diff summary: {summary_line}"
    }


def git_commit_and_push(message: Optional[str] = None, push: bool = True, repo_path: str = ".") -> Dict[str, Any]:
    """Stage all changes, generate smart commit message if missing, commit, and push."""
    # 1. Check status
    st = git_status(repo_path)
    if not st.get("success"):
        return st
    if st.get("clean"):
        return {"success": False, "message": "Nothing to commit; working directory is completely clean."}

    # 2. Stage all changes
    rc_add, _, err_add = _run_git(["add", "-A"], cwd=repo_path)
    if rc_add != 0:
        return {"success": False, "error": f"Failed to stage files: {err_add}"}

    # 3. Determine commit message
    commit_msg = (message or "").strip()
    if not commit_msg:
        # Synthesize smart commit message based on modified files
        all_files = st.get("staged", []) + st.get("modified", []) + st.get("untracked", [])
        if all_files:
            sample = all_files[:3]
            sample_str = ", ".join(Path(f).name for f in sample)
            commit_msg = f"update: improve {sample_str} and system features"
        else:
            commit_msg = "update: automated assistant improvements"

    # 4. Commit
    rc_commit, out_commit, err_commit = _run_git(["commit", "-m", commit_msg], cwd=repo_path)
    if rc_commit != 0:
        return {"success": False, "error": f"Git commit failed: {err_commit or out_commit}"}

    result_msg = f"Committed successfully with message '{commit_msg}'."

    # 5. Push if requested
    pushed = False
    if push:
        branch = st.get("branch", "main")
        rc_push, out_push, err_push = _run_git(["push", "origin", branch], cwd=repo_path)
        if rc_push == 0:
            pushed = True
            result_msg += f" Pushed changes to origin/{branch}."
        else:
            # Try plain git push
            rc_push2, _, _ = _run_git(["push"], cwd=repo_path)
            if rc_push2 == 0:
                pushed = True
                result_msg += " Pushed changes to remote repository."
            else:
                result_msg += f" Note: Push was deferred ({err_push or 'no upstream branch configured'})."

    return {
        "success": True,
        "commit_message": commit_msg,
        "pushed": pushed,
        "message": result_msg
    }


def git_create_branch(branch_name: str, repo_path: str = ".") -> Dict[str, Any]:
    """Create and switch to a new Git branch."""
    clean_name = re.sub(r"[^a-zA-Z0-9_\-\/]", "-", (branch_name or "").strip()).strip("-")
    if not clean_name:
        return {"success": False, "error": "Invalid branch name provided."}

    rc, out, err = _run_git(["checkout", "-b", clean_name], cwd=repo_path)
    if rc == 0:
        return {"success": True, "branch": clean_name, "message": f"Created and switched to new branch '{clean_name}'."}
    else:
        return {"success": False, "error": err or out}


def terminal_auto_heal(command: str, auto_apply: bool = False) -> Dict[str, Any]:
    """Execute a terminal command with automated root-cause diagnosis if it fails."""
    if not command or not command.strip():
        return {"success": False, "error": "No command specified."}

    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=25
        )
        stdout = p.stdout.strip()
        stderr = p.stderr.strip()

        if p.returncode == 0:
            return {
                "success": True,
                "command": command,
                "exit_code": 0,
                "output": stdout or "Command completed with exit code 0."
            }

        # Failure diagnosis
        combined_err = f"{stderr}\n{stdout}".strip()
        diagnosis = "Execution failure detected."
        recommended_fix = None

        if "ModuleNotFoundError" in combined_err or "No module named" in combined_err:
            m = re.search(r"No module named ['\"]?([a-zA-Z0-9_\-]+)['\"]?", combined_err)
            missing_pkg = m.group(1) if m else "package"
            diagnosis = f"Missing Python dependency '{missing_pkg}'."
            recommended_fix = f"pip install {missing_pkg}"
        elif "Cannot find module" in combined_err:
            diagnosis = "Missing Node.js dependency."
            recommended_fix = "npm install"
        elif "port is already in use" in combined_err.lower() or "address already in use" in combined_err.lower():
            diagnosis = "Port conflict detected: A previous server instance is already occupying the port."
            recommended_fix = "Get-Process -Name python,node | Stop-Process -Force"
        elif "is not recognized as an internal or external command" in combined_err or "commandnotfoundexception" in combined_err.lower():
            diagnosis = "CLI executable is not installed or not in Windows PATH environment variable."
        elif "git" in command.lower() and "rejected" in combined_err.lower():
            diagnosis = "Git remote has newer commits. A pull/rebase is required before pushing."
            recommended_fix = "git pull --rebase"

        auto_healed = False
        if auto_apply and recommended_fix:
            try:
                heal_proc = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", recommended_fix],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=30
                )
                auto_healed = (heal_proc.returncode == 0)
            except Exception:
                pass

        return {
            "success": False,
            "command": command,
            "exit_code": p.returncode,
            "error_output": combined_err[:600],
            "diagnosis": diagnosis,
            "recommended_fix": recommended_fix,
            "auto_applied": auto_apply,
            "auto_healed": auto_healed,
            "voice_summary": f"Command failed. {diagnosis}" + (f" Recommended fix: run {recommended_fix}" if recommended_fix else "")
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Command execution timed out after 25 seconds."}
    except Exception as e:
        return {"success": False, "error": str(e)}
