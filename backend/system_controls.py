"""System Automation & Telemetry Control for Friday AI Voice Agent.

Provides native Windows desktop telemetry (CPU, RAM, Battery, Disk) and Win32
window manipulation (focus window, snap left/right, maximize, minimize).
"""
import ctypes
from ctypes import wintypes
import logging
import subprocess
import time
from typing import Dict, List, Optional
import psutil

log = logging.getLogger("live-dj.system_controls")

user32 = ctypes.windll.user32
dwmapi = getattr(ctypes.windll, "dwmapi", None)

user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.IsWindowVisible.argtypes = [wintypes.HWND]

# Win32 Constants
SW_MINIMIZE = 6
SW_RESTORE = 9
SW_MAXIMIZE = 3
SW_SHOW = 5

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
DWMWA_CLOAKED = 14

class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long)
    ]

WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)


APP_NAME_ALIASES = {
    "chrome": ["chrome", "google chrome", "browser"],
    "browser": ["chrome", "msedge", "firefox", "brave"],
    "google chrome": ["chrome", "google chrome"],
    "edge": ["msedge", "edge", "microsoft edge"],
    "vscode": ["code", "visual studio code", "vscode"],
    "vs code": ["code", "visual studio code", "vscode"],
    "code": ["code", "visual studio code"],
    "spotify": ["spotify"],
    "discord": ["discord"],
    "vlc": ["vlc"],
    "whatsapp": ["whatsapp"],
    "notepad": ["notepad"],
    "terminal": ["windowsterminal", "wt", "cmd", "powershell"],
}


user32.OpenDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
user32.OpenDesktopW.restype = wintypes.HDESK

user32.EnumDesktopWindows.argtypes = None
user32.EnumDesktopWindows.restype = wintypes.BOOL

user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int

user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int

user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL

user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(ctypes.c_ulong)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD


IGNORED_WINDOW_TITLES = {
    "program manager",
    "default ime",
    "msctfime ui",
    "windows input experience",
    "nvidia geforce overlay",
    "nvidia geforce overlay dt",
    "spidy master key - physical usb presence security",
    "settings",
    "command palette",
    "powertoys quick access (preview)",
}

IGNORED_WINDOW_PROCESSES = {
    "nvidia overlay.exe",
    "nvidia share.exe",
    "textinputhost.exe",
    "shellexperiencehost.exe",
    "startmenuexperiencehost.exe",
    "searchhost.exe",
    "pythonw3.13.exe",
    "pythonw.exe",
    "conhost.exe",
}

GENERIC_APP_TERMS = {
    "opened apps", "opened app", "open apps", "open app",
    "the opened apps", "the opened app", "all opened apps", "all apps",
    "apps", "app", "front", "bring front", "bring to front",
    "bring apps front", "bring app front", "bring the apps front",
    "bring the opened apps into front", "bring the opened apps to front",
    "bring the opened app into front", "bring the opened app to front",
    "bring opened apps into front", "bring opened apps to front",
    "bring opened app into front", "bring opened app to front",
    "active apps", "active app", "windows", "window", "opened windows",
    "open windows", "desktop apps", "open application", "opened application",
    "open applications", "opened applications", "opened", "bring it to front",
    "opened apps front", "open apps front"
}


def get_open_windows(include_friday: bool = False) -> List[Dict[str, any]]:
    """Return a list of all visible desktop application windows with HWND, title, and process name.
    
    Robustly filters out:
    - Zero/tiny-sized invisible overlays (GeForce Experience, PowerToys)
    - ToolWindows and OS system background listeners
    - DWM-cloaked background Universal apps
    - Friday's own interface window (unless explicitly requested)
    """
    windows = []

    def enum_windows_callback(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True

        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True

        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        title = str(buffer.value).strip()
        title_lower = title.lower()

        if not title or title_lower in IGNORED_WINDOW_TITLES:
            return True

        # Tool window check: WS_EX_TOOLWINDOW without WS_EX_APPWINDOW
        ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if (ex_style & WS_EX_TOOLWINDOW) and not (ex_style & WS_EX_APPWINDOW):
            return True

        # Size check: minimum 80x80 px
        rc = RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rc))
        if (rc.right - rc.left) <= 80 or (rc.bottom - rc.top) <= 80:
            return True

        # DWM Cloaked check (cloaked background UWP / store processes)
        if dwmapi:
            try:
                cloaked = wintypes.DWORD()
                if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) == 0:
                    if cloaked.value != 0:
                        return True
            except Exception:
                pass

        # Process name check
        p_name = ""
        try:
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            p = psutil.Process(pid.value)
            p_name = p.name().lower()
        except Exception:
            pass

        if p_name in IGNORED_WINDOW_PROCESSES:
            return True

        # Friday Shield: exclude Friday HUD unless specifically requested
        if not include_friday:
            if any(sig in title_lower for sig in ("spider-suit os", "friday ai voice", "127.0.0.1:8000", "localhost:8000")):
                return True

        windows.append({"hwnd": hwnd, "title": title, "pname": p_name})
        return True

    cb = WNDENUMPROC(enum_windows_callback)
    hdesk = None
    try:
        hdesk = user32.OpenDesktopW("Default", 0, False, 0x01FF)  # DESKTOP_ENUMERATE | DESKTOP_READOBJECTS
    except Exception:
        hdesk = None

    if hdesk:
        user32.EnumDesktopWindows(hdesk, cb, 0)
        user32.CloseDesktop(hdesk)
    else:
        user32.EnumWindows(cb, 0)

    return windows


def focus_window(query: str) -> Dict[str, any]:
    """Find an open window matching `query` by title or process name and bring it to the foreground.
    
    If query is generic (e.g. 'bring the opened apps into front', 'opened apps', 'apps front'):
    Restores and assertively brings the top opened application(s) to the physical foreground.
    """
    query_clean = (query or "").lower().strip()
    if not query_clean:
        query_clean = "opened apps"

    include_friday = "friday" in query_clean or "hud" in query_clean
    windows = get_open_windows(include_friday=include_friday)

    is_generic = (
        query_clean in GENERIC_APP_TERMS
        or any(term in query_clean for term in [
            "opened app", "opened apps", "open app", "open apps",
            "bring front", "bring to front", "apps front", "app front",
            "into front", "to front"
        ])
    )

    matching = None
    if is_generic:
        if windows:
            # If user said plural 'apps', un-minimize / restore top applications in reverse Z-order
            is_plural = any(w in query_clean for w in ["apps", "applications", "windows", "all"])
            if is_plural and len(windows) > 1:
                from backend.app_finder import restore_and_focus_window
                for w in reversed(windows[:3]):
                    try:
                        restore_and_focus_window(w["hwnd"])
                    except Exception:
                        pass
            matching = windows[0]
        else:
            return {"success": False, "message": "No open applications found to bring to front."}
    else:
        # Expand aliases
        target_terms = [query_clean]
        for key, aliases in APP_NAME_ALIASES.items():
            if key in query_clean:
                target_terms.extend(aliases)

        # 1. Match by Title
        for w in windows:
            w_title = w["title"].lower()
            if any(term in w_title for term in target_terms):
                matching = w
                break

        # 2. Match by Process Name if no title match
        if not matching:
            for w in windows:
                pname = w.get("pname", "").lower()
                if pname and any(term in pname for term in target_terms):
                    matching = w
                    break

        # 3. Fallback: if not found in open windows, attempt to launch it if it's an app name
        if not matching:
            try:
                from backend.app_finder import launch_application
                ok, msg = launch_application(query_clean)
                return {"success": ok, "message": msg}
            except Exception as e_launch:
                log.warning("Fallback launch failed: %s", e_launch)

    if not matching:
        return {"success": False, "message": f"No open window found matching '{query}'."}

    hwnd = matching["hwnd"]
    title = matching["title"]

    try:
        from backend.app_finder import restore_and_focus_window
        ok = restore_and_focus_window(hwnd)
        if ok:
            return {"success": True, "title": title, "message": f"Brought '{title}' to front."}
        return {"success": False, "message": f"Could not bring '{title}' to front."}
    except Exception as e:
        log.warning(f"Error focusing window {title}: {e}")
        return {"success": False, "message": f"Failed to focus '{title}': {str(e)}"}


def snap_window(action: str, query: Optional[str] = None) -> Dict[str, any]:
    """Snap, maximize, minimize, or position a window.
    
    Actions: 'maximize', 'minimize', 'snap_left', 'snap_right', 'restore'
    """
    if query:
        res = focus_window(query)
        if not res["success"]:
            return res

    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return {"success": False, "message": "No active foreground window found."}

    try:
        if action == "maximize":
            user32.ShowWindow(hwnd, SW_MAXIMIZE)
            return {"success": True, "action": "maximized"}
        elif action == "minimize":
            user32.ShowWindow(hwnd, SW_MINIMIZE)
            return {"success": True, "action": "minimized"}
        elif action == "restore":
            user32.ShowWindow(hwnd, SW_RESTORE)
            return {"success": True, "action": "restored"}
        elif action in ["snap_left", "snap_right"]:
            # Screen work area dimensions
            rect = wintypes.RECT()
            user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
            width = (rect.right - rect.left) // 2
            height = rect.bottom - rect.top
            
            x = rect.left if action == "snap_left" else rect.left + width
            y = rect.top
            
            user32.ShowWindow(hwnd, SW_RESTORE)
            user32.MoveWindow(hwnd, x, y, width, height, True)
            return {"success": True, "action": action}
        else:
            return {"success": False, "message": f"Unknown snap action: {action}"}
    except Exception as e:
        log.warning(f"Error executing snap_window ({action}): {e}")
        return {"success": False, "message": str(e)}


def get_system_telemetry() -> Dict[str, any]:
    """Gather live Windows system diagnostic metrics (CPU, RAM, Battery, Disk)."""
    try:
        cpu_pct = psutil.cpu_percent(interval=0.1)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        
        battery_data = None
        battery = psutil.sensors_battery()
        if battery:
            battery_data = {
                "percent": round(battery.percent),
                "power_plugged": battery.power_plugged,
            }

        return {
            "success": True,
            "cpu_percent": round(cpu_pct, 1),
            "ram_percent": round(ram.percent, 1),
            "ram_used_gb": round(ram.used / (1024 ** 3), 1),
            "ram_total_gb": round(ram.total / (1024 ** 3), 1),
            "disk_percent": round(disk.percent, 1),
            "battery": battery_data,
        }
    except Exception as e:
        log.warning(f"Error gathering telemetry: {e}")
        return {"success": False, "error": str(e)}


_cached_brightness = 50
_last_brightness_query_time = 0.0
_BRIGHTNESS_CACHE_TTL = 2.0  # seconds: cache to prevent high-frequency GDI gamma queries


class RAMP(ctypes.Structure):
    _fields_ = [
        ('Red', wintypes.WORD * 256),
        ('Green', wintypes.WORD * 256),
        ('Blue', wintypes.WORD * 256)
    ]


def _apply_gamma_brightness(level: int) -> bool:
    """Apply display brightness via Windows GDI Gamma Ramp.
    Works universally across desktop monitors and laptops where WMI/DDC is unsupported.
    Uses calibrated monotonic curve accepted by all Windows display drivers.
    """
    try:
        level = max(0, min(100, int(level)))
        norm = level / 100.0
        factor = 0.55 + 0.45 * norm
        gamma = 1.0 + (1.0 - norm) * 1.5

        ramp = RAMP()
        for i in range(256):
            v = (i / 255.0) ** gamma * factor
            val = int(max(0, min(65535, round(v * 65535.0))))
            ramp.Red[i] = val
            ramp.Green[i] = val
            ramp.Blue[i] = val

        gdi32 = ctypes.windll.gdi32
        user32 = ctypes.windll.user32
        hdc = user32.GetDC(0)
        if not hdc:
            return False
        try:
            return bool(gdi32.SetDeviceGammaRamp(hdc, ctypes.byref(ramp)))
        finally:
            user32.ReleaseDC(0, hdc)
    except Exception as e:
        log.warning(f"Gamma ramp brightness error: {e}")
        return False


def get_current_brightness() -> Dict[str, any]:
    """Read actual live Windows screen brightness percentage with TTL caching."""
    global _cached_brightness, _last_brightness_query_time
    now = time.time()
    if (now - _last_brightness_query_time) < _BRIGHTNESS_CACHE_TTL:
        return {"brightness": _cached_brightness, "success": True}

    try:
        gdi32 = ctypes.windll.gdi32
        user32 = ctypes.windll.user32
        hdc = user32.GetDC(0)
        if hdc:
            try:
                ramp = RAMP()
                if gdi32.GetDeviceGammaRamp(hdc, ctypes.byref(ramp)):
                    val_255 = ramp.Red[255]
                    factor = val_255 / 65535.0
                    norm = max(0.0, min(1.0, (factor - 0.55) / 0.45))
                    level = int(round(norm * 100))
                    _cached_brightness = level
                    _last_brightness_query_time = now
                    return {"brightness": level, "success": True}
            finally:
                user32.ReleaseDC(0, hdc)
    except Exception as e:
        log.debug(f"Live GDI gamma read notice: {e}")

    _last_brightness_query_time = now
    return {"brightness": _cached_brightness, "success": True}


def set_brightness(
    level: Optional[int] = None,
    action: Optional[str] = "",
    delta: Optional[int] = None
) -> Dict[str, any]:
    """Set Windows display screen brightness percentage (0 to 100).
    Supports absolute levels (e.g. level=30) and relative actions (e.g. action='down', delta=20).
    """
    global _cached_brightness

    # 1. Read live hardware brightness so relative down/up are always accurate across all processes
    cur_info = get_current_brightness()
    cur_level = cur_info.get("brightness", _cached_brightness)

    step = int(delta) if delta is not None else 20
    action_clean = (action or "").lower().strip()

    if action_clean in ["down", "decrease", "reduce", "dim", "brightness_down", "lower"]:
        target = cur_level - step
    elif action_clean in ["up", "increase", "boost", "brighten", "brightness_up", "higher"]:
        target = cur_level + step
    elif level is not None:
        target = int(level)
    else:
        target = cur_level

    target = max(0, min(100, target))
    _cached_brightness = target
    global _last_brightness_query_time
    _last_brightness_query_time = time.time()

    # 1. Apply native Windows GDI Gamma Ramp (Immediate visual change on desktop & all monitors - 0.1ms latency)
    gamma_applied = _apply_gamma_brightness(target)

    # 2. Also attempt DXVA2 DDC/CI hardware command in background daemon thread (does not block instant 6ms UI response)
    import threading
    def _bg_hardware_sync(b_target):
        try:
            dxva2 = ctypes.windll.dxva2
            user32 = ctypes.windll.user32
            class PHYSICAL_MONITOR(ctypes.Structure):
                _fields_ = [('hPhysicalMonitor', wintypes.HANDLE), ('szPhysicalMonitorDescription', wintypes.WCHAR * 128)]
            hwnd = user32.GetDesktopWindow()
            hMonitor = user32.MonitorFromWindow(hwnd, 1)
            count = wintypes.DWORD()
            if dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR(hMonitor, ctypes.byref(count)) and count.value > 0:
                monitors = (PHYSICAL_MONITOR * count.value)()
                if dxva2.GetPhysicalMonitorsFromHMONITOR(hMonitor, count.value, monitors):
                    hPhys = monitors[0].hPhysicalMonitor
                    dxva2.SetMonitorBrightness(hPhys, b_target)
                    dxva2.DestroyPhysicalMonitors(count.value, monitors)
        except Exception:
            pass

    threading.Thread(target=_bg_hardware_sync, args=(target,), daemon=True).start()

    # 3. Only if GDI gamma ramp could not be applied, dispatch WMI in a background thread to prevent blocking event loop
    if not gamma_applied:
        def _bg_wmi_set(b_target):
            try:
                ps_cmd = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {b_target})"
                subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_cmd], capture_output=True, timeout=1)
            except Exception:
                pass
        threading.Thread(target=_bg_wmi_set, args=(target,), daemon=True).start()

    return {
        "success": True,
        "brightness": target,
        "action": action_clean or "set",
        "gamma_applied": gamma_applied
    }

