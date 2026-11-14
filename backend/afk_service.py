"""AFK Executive Briefing & Desktop Activity Summarizer for Friday AI Voice Assistant.

Provides "What happened while I was away" briefings:
- Recent downloads (new files, sizes, timestamps).
- Git repository changes and uncommitted files.
- Battery and hardware telemetry state.
- Working memory tasks and agenda status.
"""
import os
import time
import logging
from pathlib import Path
from typing import Dict, Any, List

from backend.hardware_service import get_full_health_report
from backend.git_service import git_status
from backend.memory_service import memory

log = logging.getLogger("live-dj.afk_service")

# Global session tracker
_AFK_STATE = {
    "is_away": False,
    "away_since": None,
    "last_briefing": None
}


def record_afk_session(status: str = "away") -> Dict[str, Any]:
    """Record user stepping away or returning."""
    clean_status = status.lower().strip()
    now = time.time()
    if clean_status in ["away", "afk", "leaving", "stepping_out"]:
        _AFK_STATE["is_away"] = True
        _AFK_STATE["away_since"] = now
        return {
            "success": True,
            "status": "away",
            "message": "Recorded departure. Friday is monitoring desktop activity in the background."
        }
    else:
        was_away = _AFK_STATE["is_away"]
        duration_minutes = round((now - (_AFK_STATE["away_since"] or now)) / 60, 1)
        _AFK_STATE["is_away"] = False
        _AFK_STATE["away_since"] = None
        _AFK_STATE["last_briefing"] = now
        return {
            "success": True,
            "status": "returned",
            "minutes_away": duration_minutes if was_away else 0,
            "message": f"Welcome back! You were away for {duration_minutes} minutes." if was_away else "Welcome back!"
        }


def _get_recent_downloads(hours: float = 3.0) -> List[Dict[str, Any]]:
    """Scan user's Downloads directory for files modified within the last N hours."""
    downloads_dir = Path.home() / "Downloads"
    if not downloads_dir.exists():
        return []

    now = time.time()
    cutoff = now - (hours * 3600)
    recent = []

    try:
        for p in downloads_dir.glob("*"):
            if p.is_file() and not p.name.startswith((".", "~")):
                try:
                    mtime = p.stat().st_mtime
                    if mtime >= cutoff:
                        size_mb = round(p.stat().st_size / (1024 * 1024), 2)
                        mins_ago = round((now - mtime) / 60)
                        recent.append({
                            "name": p.name,
                            "size_mb": size_mb,
                            "minutes_ago": mins_ago
                        })
                except Exception:
                    pass
    except Exception as e:
        log.warning(f"Error scanning downloads: {e}")

    recent.sort(key=lambda x: x["minutes_ago"])
    return recent[:6]


def get_afk_briefing(hours_away: float = 2.0) -> Dict[str, Any]:
    """Generate an executive summary of what happened while the user was away."""
    now = time.time()
    # Calculate effective hours if session was actively tracked
    if _AFK_STATE["away_since"]:
        elapsed_hours = (now - _AFK_STATE["away_since"]) / 3600
        effective_hours = max(0.2, min(24.0, elapsed_hours))
    else:
        effective_hours = hours_away

    # 1. Downloads activity
    recent_downloads = _get_recent_downloads(effective_hours)

    # 2. Git working tree activity
    git_info = {}
    try:
        git_info = git_status()
    except Exception:
        pass

    # 3. Hardware & battery state
    hw_report = {}
    try:
        hw_report = get_full_health_report()
    except Exception:
        pass

    # 4. Active working memory tasks
    tasks = []
    try:
        tasks = memory.get_active_tasks()
    except Exception:
        pass

    # Synthesize spoken voice briefing
    briefing_bullets = []
    if recent_downloads:
        dl_names = ", ".join(d["name"] for d in recent_downloads[:2])
        briefing_bullets.append(f"{len(recent_downloads)} new file(s) arrived in Downloads ({dl_names})")
    else:
        briefing_bullets.append("No new files downloaded")

    if git_info.get("success"):
        mod_count = len(git_info.get("modified_files", []))
        branch = git_info.get("current_branch", "main")
        if mod_count > 0:
            briefing_bullets.append(f"{mod_count} uncommitted file changes pending on branch '{branch}'")
        else:
            briefing_bullets.append(f"Git branch '{branch}' is clean")

    battery = hw_report.get("battery") or {}
    if battery and "percent" in battery:
        pct = battery.get("percent")
        plugged = battery.get("power_plugged", True)
        status_str = "charging/plugged in" if plugged else "running on battery"
        briefing_bullets.append(f"Suit battery is at {pct}% ({status_str})")

    if tasks:
        briefing_bullets.append(f"Active task on scratchpad: '{tasks[0]['task']}'")

    spoken_summary = (
        f"While you were away: {briefing_bullets[0]}. "
        + (" ".join(briefing_bullets[1:]) + ".")
    )

    return {
        "success": True,
        "hours_checked": round(effective_hours, 1),
        "spoken_summary": spoken_summary,
        "recent_downloads": recent_downloads,
        "git_state": git_info,
        "active_tasks": tasks,
        "telemetry_overview": {
            "battery_percent": battery.get("percent", "N/A") if battery else "N/A",
            "power_plugged": battery.get("power_plugged", True) if battery else True,
            "cpu_percent": hw_report.get("cpu_percent", "N/A"),
            "memory_percent": hw_report.get("memory_percent", "N/A")
        }
    }
