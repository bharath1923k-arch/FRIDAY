"""Alarms, Reminders & Windows Countdown Timer Service for Friday AI Voice Agent.

Provides active countdown timers, scheduled alarms, and persistent reminders.
"""
import asyncio
import logging
import time
from typing import Dict, List, Any, Optional

log = logging.getLogger("live-dj.reminder_service")

_active_timers: List[Dict[str, Any]] = []


def set_timer(seconds: int, label: str = "Timer") -> Dict[str, Any]:
    """Start an active background countdown timer for `seconds` with a `label`."""
    target_time = time.time() + max(1, int(seconds))
    timer_obj = {
        "id": f"timer_{int(time.time())}_{len(_active_timers)}",
        "label": label,
        "seconds": seconds,
        "target_time": target_time,
        "completed": False
    }
    _active_timers.append(timer_obj)
    
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(_timer_countdown_task(timer_obj))
    except RuntimeError:
        import threading
        t = threading.Thread(target=lambda: (time.sleep(max(0.1, seconds)), timer_obj.update({"completed": True})), daemon=True)
        t.start()
    
    mins = seconds // 60
    secs = seconds % 60
    time_str = f"{mins} minute{'s' if mins != 1 else ''}" if mins > 0 else f"{secs} seconds"
    if mins > 0 and secs > 0:
        time_str += f" and {secs} seconds"

    return {
        "success": True,
        "timer": timer_obj,
        "message": f"Started {label} countdown timer for {time_str}."
    }


async def _timer_countdown_task(timer_obj: Dict[str, Any]):
    """Background task to count down and mark timer complete."""
    wait_sec = max(0.1, timer_obj["target_time"] - time.time())
    await asyncio.sleep(wait_sec)
    timer_obj["completed"] = True
    log.info(f"Countdown timer '{timer_obj['label']}' expired!")
    try:
        from backend.system_service import check_and_trigger_conditional_shutdown
        check_and_trigger_conditional_shutdown("timer_complete")
        if "shutdown" in timer_obj.get("label", "").lower():
            check_and_trigger_conditional_shutdown("shutdown_timer")
    except Exception as e_hook:
        log.warning("Conditional shutdown timer hook error: %s", e_hook)


def list_active_timers() -> Dict[str, Any]:
    """List all active and recently completed countdown timers."""
    now = time.time()
    active = []
    for t in _active_timers:
        remaining = max(0, int(t["target_time"] - now))
        if not t["completed"] and remaining > 0:
            active.append({
                "label": t["label"],
                "remaining_seconds": remaining,
                "remaining_str": f"{remaining // 60}m {remaining % 60}s"
            })
    return {"success": True, "active_timers": active}


def cancel_all_timers() -> Dict[str, Any]:
    """Cancel all active countdown timers."""
    global _active_timers
    count = len([t for t in _active_timers if not t["completed"]])
    _active_timers = []
    return {"success": True, "message": f"Cancelled {count} active timer(s)."}
