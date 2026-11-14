"""System application launcher, hardware diagnostics, timers, notes, and local file tools for Friday."""
import subprocess
import os
import json
import re
from typing import Dict, Any, Optional
import psutil
from pathlib import Path
import logging
import threading
import datetime
import socket
import time

log = logging.getLogger("live-dj.system")
NOTES_FILE = Path(__file__).resolve().parents[1] / "notes.json"
SHUTDOWN_STATE_FILE = Path(__file__).resolve().parents[1] / "data" / "shutdown_state.json"

APP_MAP = {
    # Special Windows Shell Folders
    "recycle bin": "shell:RecycleBinFolder",
    "recyclebin": "shell:RecycleBinFolder",
    "trash": "shell:RecycleBinFolder",
    "bin": "shell:RecycleBinFolder",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "files": "explorer.exe",
    "my computer": "shell:MyComputerFolder",
    "this pc": "shell:MyComputerFolder",
    "computer": "shell:MyComputerFolder",
    "downloads": "shell:Downloads",
    "documents": "shell:Personal",
    "my documents": "shell:Personal",
    "pictures": "shell:My Pictures",
    "photos folder": "shell:My Pictures",
    "music folder": "shell:My Music",
    "videos folder": "shell:My Video",
    "desktop": "shell:Desktop",

    # Windows System Tools & Admin Utilities
    "control panel": "control",
    "settings": "ms-settings:",
    "system settings": "ms-settings:",
    "task manager": "taskmgr.exe",
    "taskmgr": "taskmgr.exe",
    "device manager": "devmgmt.msc",
    "disk management": "diskmgmt.msc",
    "command prompt": "cmd",
    "cmd": "cmd",
    "terminal": "wt",
    "powershell": "powershell",
    "snipping tool": "snippingtool.exe",
    "snip": "snippingtool.exe",

    # Built-in Apps & UWP Apps
    "camera": "microsoft.windows.camera:",
    "webcam": "microsoft.windows.camera:",
    "photos": "ms-photos:",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "notepad": "notepad.exe",
    "paint": "mspaint.exe",
    "clock": "ms-clock:",
    "alarm": "ms-clock:",
    "timer": "ms-clock:",
    "calendar": "ms-clock:",
    "weather": "msnweather:",
    "store": "ms-windows-store:",
    "microsoft store": "ms-windows-store:",

    # Desktop & Communication Apps
    "whatsapp": "whatsapp:",
    "whatsapp desktop": "whatsapp:",
    "whatsapp web": "https://web.whatsapp.com",
    "spotify": "spotify:",
    "discord": "discord:",
    "telegram": "tg:",
    "zoom": "zoomus:",
    "teams": "msteams:",
    "microsoft teams": "msteams:",
    "skype": "skype:",
    "chrome": "chrome",
    "browser": "chrome",
    "google chrome": "chrome",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "brave": "brave",
    "firefox": "firefox",

    # Office & Productivity Apps
    "word": "winword.exe",
    "excel": "excel.exe",
    "powerpoint": "powerpnt.exe",
    "vscode": "code",
    "vs code": "code",
    "code": "code",
    "visual studio code": "code",
}

def focus_window_by_keywords(keywords: list, sync: bool = False):
    """Bring matching window to front using native Win32 APIs,
    intelligently prioritizing matching window titles and skipping Friday HUD windows."""
    clean_kws = [k.strip().lower() for k in keywords if k and len(k.strip()) > 1]
    if not clean_kws:
        return False

    explicit_friday = any(f_kw in clean_kws for f_kw in ["friday", "spider-suit", "hud", "overlay"])

    def _focus_worker(max_attempts: int = 16) -> bool:
        import ctypes
        from ctypes import wintypes
        import psutil
        user32 = ctypes.windll.user32
        
        SW_RESTORE = 9
        SW_SHOW = 5

        for attempt in range(max_attempts):
            if attempt > 0:
                time.sleep(0.25)
            candidates = []
            
            def enum_windows_callback(hwnd, extra):
                if not user32.IsWindowVisible(hwnd):
                    return True
                
                length = user32.GetWindowTextLengthW(hwnd)
                if length == 0:
                    return True
                
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                title = str(buff.value).strip()
                title_lower = title.lower()

                if title in ["Program Manager", "Default IME", "MSCTFIME UI", "Windows Input Experience"]:
                    return True

                # Exclude Friday HUD / screen sharing window unless caller explicitly targeted Friday
                if not explicit_friday:
                    if any(ign in title_lower for ign in [
                        "127.0.0.1:8000", "localhost:8000", "sharing your screen",
                        "spider-suit", "spidy master key"
                    ]):
                        return True

                # Get process name for deep keyword comparison
                p_name = ""
                try:
                    pid = ctypes.c_ulong()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    p = psutil.Process(pid.value)
                    p_name = p.name().lower()
                except Exception:
                    pass

                score = 0
                for kw in clean_kws:
                    if kw in title_lower:
                        score += 20  # High score for title match (e.g. 'youtube', 'google')
                    elif p_name and kw in p_name:
                        score += 5   # Medium score for process match (e.g. 'chrome.exe')

                if score > 0:
                    candidates.append((score, hwnd, title))
                return True

            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            try:
                hdesk = user32.OpenDesktopW("Default", 0, False, 0x0100)
                if hdesk:
                    user32.EnumDesktopWindows(hdesk, WNDENUMPROC(enum_windows_callback), 0)
                else:
                    user32.EnumWindows(WNDENUMPROC(enum_windows_callback), 0)
            except Exception:
                user32.EnumWindows(WNDENUMPROC(enum_windows_callback), 0)

            if candidates:
                candidates.sort(key=lambda x: x[0], reverse=True)
                target_hwnd = candidates[0][1]
                target_title = candidates[0][2]

                try:
                    try:
                        user32.AllowSetForegroundWindow(-1)
                    except Exception:
                        pass

                    if user32.IsIconic(target_hwnd):
                        user32.ShowWindow(target_hwnd, SW_RESTORE)
                    else:
                        user32.ShowWindow(target_hwnd, SW_SHOW)

                    fore_hwnd = user32.GetForegroundWindow()
                    if fore_hwnd and fore_hwnd != target_hwnd:
                        fore_thread = user32.GetWindowThreadProcessId(fore_hwnd, None)
                        app_thread = user32.GetWindowThreadProcessId(target_hwnd, None)
                        if fore_thread != app_thread:
                            user32.AttachThreadInput(fore_thread, app_thread, True)
                            user32.BringWindowToTop(target_hwnd)
                            user32.SetForegroundWindow(target_hwnd)
                            user32.AttachThreadInput(fore_thread, app_thread, False)
                        else:
                            user32.BringWindowToTop(target_hwnd)
                            user32.SetForegroundWindow(target_hwnd)
                    else:
                        user32.keybd_event(0x12, 0, 0, 0)
                        user32.BringWindowToTop(target_hwnd)
                        user32.SetForegroundWindow(target_hwnd)
                        user32.keybd_event(0x12, 0, 2, 0)

                    log.info(f"Successfully brought window '{target_title}' (HWND {target_hwnd}) to foreground via Win32 API.")
                    return True
                except Exception as fe:
                    log.warning(f"Error focusing window '{target_title}' ({target_hwnd}): {fe}")
        return False

    if sync:
        return _focus_worker(max_attempts=3)
    else:
        threading.Thread(target=_focus_worker, daemon=True).start()
        return True


from backend.app_finder import launch_application

def open_app(app_name: str) -> str:
    name = (app_name or "").strip().lower()
    if not name:
        return "Please specify an application name to open."

    log.info(f"Received request to open application: '{name}'")
    # Deep application discovery, single-instance verification & elevation to foreground
    success, msg = launch_application(name)
    if success:
        return msg

    return f"Could not locate or open {app_name}. Please verify that {app_name} is installed on your computer."

def take_screenshot() -> str:
    try:
        from backend.vision_service import capture_vision_frame
        cap = capture_vision_frame()
        if cap.get("success"):
            src_path = Path(cap["filepath"])
            desktop_dir = Path.home() / "Desktop"
            if desktop_dir.exists():
                try:
                    shutil.copy2(src_path, desktop_dir / src_path.name)
                except Exception:
                    pass
            log.info(f"Silent screenshot captured successfully: {src_path}")
            return f"Screenshot captured successfully and saved as {src_path.name}."
        else:
            return f"Failed to take screenshot: {cap.get('error', 'Capture failed')}"
    except Exception as e:
        return f"Failed to take screenshot: {e}"

def empty_recycle_bin() -> str:
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"], capture_output=True, text=True)
        return "Recycle Bin cleared successfully."
    except Exception as e:
        return f"Could not empty Recycle Bin: {e}"

def lock_pc() -> str:
    try:
        import ctypes
        ctypes.windll.user32.LockWorkStation()
        return "Computer screen locked."
    except Exception as e:
        return f"Failed to lock PC: {e}"

def minimize_all_windows() -> str:
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).MinimizeAll()"], capture_output=True, text=True)
        return "Minimized all windows to show Desktop."
    except Exception as e:
        return f"Failed to minimize windows: {e}"

def close_app(app_name: str) -> str:
    name = (app_name or "").strip().lower()
    if not name:
        return "Please specify an application name to close."
    try:
        clean_name = name.replace(".exe", "")
        ps_script = f"Get-Process | Where-Object {{ $_.ProcessName -like '*{clean_name}*' -or $_.MainWindowTitle -like '*{clean_name}*' }} | Stop-Process -Force"
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True)
        return f"Closed {app_name}."
    except Exception as e:
        return f"Could not close {app_name}: {e}"

def open_website(url_or_site: str) -> str:
    site = (url_or_site or "").strip().lower()
    if not site:
        return "Please specify a website URL or name."
    if not (site.startswith("http://") or site.startswith("https://")):
        if "." not in site:
            site = f"https://www.{site}.com"
        else:
            site = f"https://{site}"
    try:
        from backend.web_controller import _open_url_and_focus
        domain = site.replace("https://", "").replace("http://", "").split("/")[0].replace("www.", "")
        _open_url_and_focus(site, [domain, site, "chrome", "msedge", "firefox", "brave", "browser"])
        return f"Opening {site} in your default browser."
    except Exception as e:
        log.warning(f"Error with _open_url_and_focus for {site}: {e}")
        try:
            os.startfile(site)
            return f"Opening {site} in your default browser."
        except Exception as os_e:
            return f"Failed to open website {site}: {os_e}"

def get_ip_address() -> str:
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        return f"Hostname: {hostname}, Local IP Address: {local_ip}"
    except Exception as e:
        return f"Failed to retrieve IP info: {e}"

def add_note(text: str) -> str:
    if not text or not text.strip():
        return "Note text cannot be empty."
    notes = get_all_notes()
    notes.append(text.strip())
    try:
        NOTES_FILE.write_text(json.dumps(notes, indent=2), encoding="utf-8")
        return f"Note saved: '{text.strip()}'."
    except Exception as e:
        return f"Failed to save note: {e}"

def get_all_notes() -> list:
    if NOTES_FILE.exists():
        try:
            return json.loads(NOTES_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []

def list_notes() -> str:
    notes = get_all_notes()
    if not notes:
        return "You have no saved notes."
    return "Your saved notes:\n" + "\n".join([f"- {n}" for n in notes])

def get_system_info() -> str:
    try:
        cpu = psutil.cpu_percent(interval=0.2)
        mem = psutil.virtual_memory().percent
        disk = psutil.disk_usage("/").percent
        batt = psutil.sensors_battery()
        batt_str = f"{batt.percent}% ({'plugged in' if batt.power_plugged else 'on battery'})" if batt else "AC Desktop Power"
        return f"System status: CPU usage is {cpu}%, RAM usage is {mem}%, primary disk usage is {disk}%, battery status: {batt_str}."
    except Exception as e:
        return f"Error retrieving system diagnostics: {e}"

def read_file(filepath: str) -> str:
    path_str = (filepath or "").strip()
    if not path_str:
        return "Please provide a valid file path."
    from backend.security_config import is_sensitive_path
    is_sens, reason = is_sensitive_path(path_str)
    if is_sens:
        return f"Access blocked for security reasons: {reason}"
    p = Path(path_str)
    if not p.exists():
        return f"File '{path_str}' does not exist."
    try:
        content = p.read_text(encoding="utf-8", errors="ignore")[:2000]
        return f"Contents of {p.name}:\n{content}"
    except Exception as e:
        return f"Error reading file {path_str}: {e}"

def _load_shutdown_state() -> Dict[str, Any]:
    if SHUTDOWN_STATE_FILE.exists():
        try:
            return json.loads(SHUTDOWN_STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}

def _save_shutdown_state(state: Dict[str, Any]):
    try:
        SHUTDOWN_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        SHUTDOWN_STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except Exception as e:
        log.warning("Failed to save shutdown state: %s", e)

def get_system_time() -> Dict[str, Any]:
    """Return live system time, date, and timezone telemetry for the Friday HUD."""
    now = datetime.datetime.now()
    return {
        "success": True,
        "iso": now.isoformat(),
        "time": now.strftime("%I:%M:%S %p"),
        "time_short": now.strftime("%I:%M %p"),
        "date": now.strftime("%A, %b %d, %Y"),
        "timestamp": now.timestamp(),
        "hour": now.hour,
        "minute": now.minute,
        "second": now.second
    }

def schedule_system_shutdown(
    seconds: Optional[int] = None,
    target_time: Optional[str] = None,
    minutes: Optional[int] = None,
    reason: str = "Friday AI Scheduled Shutdown"
) -> Dict[str, Any]:
    """Schedule automatic Windows system shutdown at a target time or after specified minutes/seconds."""
    now = datetime.datetime.now()
    sec = None

    if target_time:
        t_str = str(target_time).strip().upper()
        match = re.match(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(AM|PM)?$", t_str)
        if match:
            h = int(match.group(1))
            m = int(match.group(2))
            s = int(match.group(3)) if match.group(3) else 0
            meridiem = match.group(4)
            if meridiem:
                if meridiem == "PM" and h < 12:
                    h += 12
                elif meridiem == "AM" and h == 12:
                    h = 0
            target_dt = now.replace(hour=h, minute=m, second=s, microsecond=0)
            if target_dt <= now:
                target_dt += datetime.timedelta(days=1)
            sec = max(30, int((target_dt - now).total_seconds()))

    if sec is None:
        if minutes is not None:
            sec = max(30, int(minutes * 60))
        elif seconds is not None:
            sec = max(30, int(seconds))
        else:
            # Default to 20 minutes (1200 seconds)
            sec = 1200

    target_dt = now + datetime.timedelta(seconds=sec)
    target_time_str = target_dt.strftime("%I:%M:%S %p")
    target_date_str = target_dt.strftime("%A, %b %d, %Y")

    # Cancel any previous active shutdown first to prevent conflict error 1190
    try:
        subprocess.run(["shutdown", "/a"], capture_output=True)
    except Exception:
        pass

    # Execute Windows native shutdown schedule
    res = subprocess.run(
        ["shutdown", "/s", "/t", str(sec), "/c", reason],
        capture_output=True,
        text=True
    )

    if res.returncode == 0:
        state = {
            "active": True,
            "target_timestamp": target_dt.timestamp(),
            "target_time_str": target_time_str,
            "target_date_str": target_date_str,
            "scheduled_seconds": sec,
            "scheduled_at": now.timestamp(),
            "reason": reason
        }
        _save_shutdown_state(state)
        mins = sec // 60
        s_rem = sec % 60
        msg = f"Automatic shutdown scheduled successfully for {target_time_str} ({mins}m {s_rem:02d}s from now)."
        log.info(msg)
        return {
            "success": True,
            "active": True,
            "target_time": target_time_str,
            "target_date": target_date_str,
            "remaining_seconds": sec,
            "remaining_str": f"{mins}m {s_rem:02d}s",
            "message": msg
        }
    else:
        err = (res.stderr or res.stdout).strip()
        log.error("Failed to schedule shutdown: %s", err)
        return {
            "success": False,
            "active": False,
            "error": err,
            "message": f"Failed to schedule system shutdown: {err}"
        }

def cancel_system_shutdown() -> Dict[str, Any]:
    """Abort and cancel any pending automatic Windows system shutdown."""
    res = subprocess.run(["shutdown", "/a"], capture_output=True, text=True)
    state = {
        "active": False,
        "target_timestamp": 0,
        "target_time_str": "",
        "remaining_seconds": 0,
        "cancelled_at": time.time()
    }
    _save_shutdown_state(state)
    msg = "Scheduled system shutdown has been aborted/cancelled successfully."
    log.info(msg)
    return {
        "success": True,
        "active": False,
        "message": msg
    }

def get_system_shutdown_status() -> Dict[str, Any]:
    """Get active shutdown status, remaining seconds and target time."""
    state = _load_shutdown_state()
    if not state or not state.get("active"):
        return {
            "success": True,
            "active": False,
            "remaining_seconds": 0,
            "remaining_str": "0m 00s",
            "message": "No system shutdown is currently scheduled."
        }

    target_ts = state.get("target_timestamp", 0)
    now_ts = time.time()
    remaining = int(target_ts - now_ts)

    if remaining <= 0:
        state["active"] = False
        _save_shutdown_state(state)
        return {
            "success": True,
            "active": False,
            "remaining_seconds": 0,
            "remaining_str": "0m 00s",
            "message": "Scheduled shutdown time reached."
        }

    mins = remaining // 60
    secs = remaining % 60
    return {
        "success": True,
        "active": True,
        "remaining_seconds": remaining,
        "remaining_str": f"{mins}m {secs:02d}s",
        "target_time": state.get("target_time_str", ""),
        "target_date": state.get("target_date_str", ""),
        "reason": state.get("reason", "Friday AI Scheduled Shutdown"),
        "message": f"System scheduled to shut down at {state.get('target_time_str')} (in {mins}m {secs:02d}s)."
    }

