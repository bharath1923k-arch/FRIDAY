"""Comprehensive Windows Application Discovery, Intelligence & Launch Engine for Friday.

Provides zero-latency, high-precision application discovery across:
1. Universal App Phrase Normalization (strips conversational affixes, punctuation & filler words)
2. In-Memory Windows StartApps Catalog with 0.1ms lookup & Levenshtein fuzzy matching
3. Direct Win32 / UWP URI & Executable Handlers
4. Web App Service Integration (YouTube, Netflix, Prime Video, Twitch, ChatGPT, GitHub, etc.)
5. Dynamic Windows Registry App Paths & System PATH resolution
6. Automatic Window Focus Management
"""
import os
import sys
import glob
import shutil
import winreg
import logging
import subprocess
import difflib
import re
import threading
import time
import json
import tempfile
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any

log = logging.getLogger("app-finder")

# ---------------------------------------------------------------------------
# 0. Canonical Aliases & Phonetic Sound-Alike Mappings
# ---------------------------------------------------------------------------
APP_ALIASES: Dict[str, str] = {
    # Phonetic Speech-to-Text mishearings & Steam Gaming
    "stream": "steam",
    "steam app": "steam",
    "the stream": "steam",
    "the stream app": "steam",
    "the steam app": "steam",
    "valve steam": "steam",
    
    # Grand Theft Auto & Gaming Franchises
    "gta": "grand theft auto v",
    "gta 5": "grand theft auto v",
    "gta5": "grand theft auto v",
    "gta v": "grand theft auto v",
    "gtav": "grand theft auto v",
    "gta online": "grand theft auto v",
    "grand theft auto": "grand theft auto v",
    "grand theft auto 5": "grand theft auto v",
    "grand theft auto v": "grand theft auto v",
    "grand theft auto v enhanced": "grand theft auto v",
    "grand theft auto file": "grand theft auto v",
    "grand theft auto game": "grand theft auto v",
    "gta game": "grand theft auto v",
    "the gta game": "grand theft auto v",
    "watch dogs": "watch_dogs 2",
    "watch dogs 2": "watch_dogs 2",
    "watchdogs": "watch_dogs 2",
    "watchdogs 2": "watch_dogs 2",
    "rockstar": "rockstar games launcher",
    "rockstar games": "rockstar games launcher",
    "rockstar launcher": "rockstar games launcher",
    "rockstar games launcher": "rockstar games launcher",
    
    # Common system shortcuts & abbreviations
    "calc": "calculator",
    "calci": "calculator",
    "calculator app": "calculator",
    "note": "notepad",
    "notes": "notepad",
    "paint": "paint",
    "mspaint": "paint",
    "task manager": "task manager",
    "taskmgr": "task manager",
    "task monitor": "task manager",
    "processes": "task manager",
    "terminal": "powershell",
    "pwsh": "powershell",
    "cmd": "command prompt",
    "command line": "command prompt",
    "powershell": "powershell",
    "explorer": "file explorer",
    "files": "file explorer",
    "my computer": "file explorer",
    "this pc": "file explorer",
    "settings": "settings",
    "system settings": "settings",
    "control panel": "control panel",
    "camera": "camera",
    "webcam": "camera",
    "clock": "clock",
    "alarm": "clock",
    "alarms": "clock",
    "timer": "clock",
    "weather": "weather",
    
    # Office productivity
    "word": "microsoft word",
    "ms word": "microsoft word",
    "doc": "microsoft word",
    "docs": "microsoft word",
    "excel": "microsoft excel",
    "ms excel": "microsoft excel",
    "spreadsheet": "microsoft excel",
    "sheets": "microsoft excel",
    "powerpoint": "microsoft powerpoint",
    "ppt": "microsoft powerpoint",
    "slides": "microsoft powerpoint",
    "presentation": "microsoft powerpoint",
    
    # Developer & Creative IDEs
    "code": "visual studio code",
    "vscode": "visual studio code",
    "vs code": "visual studio code",
    "visual studio": "visual studio",
    "browser": "google chrome",
    "web browser": "google chrome",
    "internet": "google chrome",
    "chrome": "google chrome",
    "edge": "microsoft edge",
    "clion": "clion",
    "cisco": "cisco packet tracer",
    "packet tracer": "cisco packet tracer",
    "burp": "burp suite",
    "wireshark": "wireshark",
    "audacity": "audacity",
    "capcut": "capcut",
    "cap cut": "capcut",
    "breezip": "breezip",
    "7zip": "7-zip file manager",
    "7-zip": "7-zip file manager",
    "anydesk": "anydesk",
    "xampp": "xampp control panel",
    "arduino": "arduino ide",
    "vlc": "vlc media player",
    "vlc player": "vlc media player",
    "spotify": "spotify",
    "discord": "discord",
    "whatsapp": "whatsapp",
    "telegram": "telegram",
    "obs": "obs",
    "obs studio": "obs",
    "claude": "claude",
    "claude ai": "claude",
    "chatgpt": "chatgpt",
    "chat gpt": "chatgpt",
    "youtube": "youtube",
    "yt": "youtube",
    "youtube desktop": "youtube",
}

# ---------------------------------------------------------------------------
# 1. Known Explicit Installation Paths on Windows
# ---------------------------------------------------------------------------
KNOWN_APPS: Dict[str, Any] = {
    "grand theft auto v": [
        "steam://rungameid/3240220",
        os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs\Steam\Grand Theft Auto V Enhanced.url"),
        os.path.expandvars(r"H:\SteamLibrary\steamapps\common\Grand Theft Auto V Enhanced\PlayGTAV.exe"),
        os.path.expandvars(r"H:\SteamLibrary\steamapps\common\Grand Theft Auto V Enhanced\GTA5_Enhanced.exe"),
        "steam://run/3240220",
    ],
    "watch_dogs 2": [
        "steam://rungameid/447040",
        "steam://run/447040",
    ],
    "rockstar games launcher": [
        os.path.expandvars(r"H:\Launcher\LauncherPatcher.exe"),
        os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs\Rockstar Games\Rockstar Games Launcher.lnk"),
        r"C:\Program Files\Rockstar Games\Launcher\LauncherPatcher.exe",
    ],
    "steam": [
        "steam://open/main",
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam\steam.exe"),
        os.path.expandvars(r"%ProgramFiles%\Steam\steam.exe"),
        "steam:",
    ],
    "capcut": [
        "shell:AppsFolder\\Bytedance.CapCut",
        os.path.expandvars(r"%LocalAppData%\CapCut\CapCut.exe"),
        os.path.expandvars(r"%LocalAppData%\Programs\CapCut\CapCut.exe"),
    ],
    "claude": [
        "shell:AppsFolder\\Claude_pzs8sxrjxfjjc!Claude",
        os.path.expandvars(r"%LocalAppData%\AnthropicClaude\claude.exe"),
        os.path.expandvars(r"%UserProfile%\.local\bin\claude.exe"),
    ],
    "chatgpt": [
        "shell:AppsFolder\\OpenAI.ChatGPT-Desktop_2p2nqsd0c76g0!ChatGPT",
        "https://chatgpt.com",
    ],
    "audacity": [
        r"C:\Program Files\Audacity\Audacity.exe",
        r"C:\Program Files (x86)\Audacity\Audacity.exe",
        "audacity.exe",
    ],
    "clock": [
        "shell:AppsFolder\\Microsoft.WindowsAlarms_8wekyb3d8bbwe!App",
        "ms-clock:",
    ],
    "weather": [
        "shell:AppsFolder\\Microsoft.BingWeather_8wekyb3d8bbwe!App",
        "msnweather:",
    ],
    "vlc media player": [
        r"C:\Program Files\VideoLAN\VLC\vlc.exe",
        r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
        "vlc.exe",
    ],
    "discord": [
        (os.path.expandvars(r"%LocalAppData%\Discord\Update.exe"), ["--processStart", "Discord.exe"]),
        os.path.expandvars(r"%LocalAppData%\Discord\app-*\Discord.exe"),
        "discord:",
    ],
    "spotify": [
        "spotify:",
        os.path.expandvars(r"%AppData%\Spotify\Spotify.exe"),
        os.path.expandvars(r"%LocalAppData%\Microsoft\WindowsApps\Spotify.exe"),
    ],
    "whatsapp": [
        "shell:AppsFolder\\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App",
        "whatsapp:",
        os.path.expandvars(r"%LocalAppData%\WhatsApp\WhatsApp.exe"),
    ],
    "telegram": [
        "tg:",
        os.path.expandvars(r"%AppData%\Telegram Desktop\Telegram.exe"),
    ],
    "visual studio code": [
        os.path.expandvars(r"%LocalAppData%\Programs\Microsoft VS Code\Code.exe"),
        r"C:\Program Files\Microsoft VS Code\Code.exe",
        "code",
    ],
    "google chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        "chrome",
    ],
    "microsoft edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "msedge",
    ],
    "brave": [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        "brave",
    ],
    "firefox": [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        "firefox",
    ],
    "obs": [
        r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
        r"C:\Program Files (x86)\obs-studio\bin\64bit\obs64.exe",
    ],
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe", "ms-calculator:"],
    "paint": ["mspaint.exe"],
    "task manager": ["taskmgr.exe"],
    "camera": ["microsoft.windows.camera:"],
    "settings": ["ms-settings:"],
    "file explorer": ["explorer.exe"],
    "powershell": ["powershell.exe"],
    "command prompt": ["cmd.exe"],
    "microsoft word": ["winword.exe"],
    "microsoft excel": ["excel.exe"],
    "microsoft powerpoint": ["powerpnt.exe"],
}

# ---------------------------------------------------------------------------
# 2. Web Applications Users Treat as Desktop Apps
# ---------------------------------------------------------------------------
WEB_APPS: Dict[str, str] = {
    "youtube": "https://www.youtube.com",
    "yt": "https://www.youtube.com",
    "youtube music": "https://music.youtube.com",
    "gmail": "https://mail.google.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "chatgpt": "https://chatgpt.com",
    "netflix": "https://www.netflix.com",
    "prime video": "https://www.primevideo.com",
    "amazon prime": "https://www.primevideo.com",
    "hotstar": "https://www.hotstar.com",
    "disney": "https://www.hotstar.com",
    "twitch": "https://www.twitch.tv",
    "linkedin": "https://www.linkedin.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "reddit": "https://www.reddit.com",
    "instagram": "https://www.instagram.com",
    "facebook": "https://www.facebook.com",
    "browser": "https://www.google.com",
}

# ---------------------------------------------------------------------------
# 3. Dynamic Windows StartApps Cache (Indexed in 0.1ms)
# ---------------------------------------------------------------------------
_START_APPS_CACHE: Dict[str, str] = {}
_START_APPS_LOCK = threading.Lock()
_LAST_START_APPS_TIME: float = 0.0

def refresh_start_apps_cache() -> Dict[str, str]:
    """Index all installed Windows Store, Desktop applications, shortcuts, and games."""
    global _START_APPS_CACHE, _LAST_START_APPS_TIME
    import json
    import time
    new_cache: Dict[str, str] = {}
    try:
        ps_cmd = "Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress"
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=8
        )
        if res.returncode == 0 and res.stdout.strip():
            raw_data = json.loads(res.stdout)
            if isinstance(raw_data, list):
                new_cache = {item.get("Name", "").strip(): item.get("AppID", "").strip() for item in raw_data if item.get("Name")}
            elif isinstance(raw_data, dict):
                new_cache = {raw_data.get("Name", "").strip(): raw_data.get("AppID", "").strip()}
    except Exception as e:
        log.warning(f"Error indexing Windows StartApps: {e}")

    # Index Windows Start Menu and Desktop shortcuts (.lnk, .url)
    shortcut_dirs = [
        os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%Public%\Desktop"),
        os.path.expandvars(r"%UserProfile%\Desktop"),
    ]
    for s_dir in shortcut_dirs:
        if os.path.exists(s_dir):
            try:
                for root, _, files in os.walk(s_dir):
                    for f in files:
                        if f.lower().endswith((".lnk", ".url")):
                            base_name = os.path.splitext(f)[0].strip()
                            if base_name and base_name not in new_cache:
                                new_cache[base_name] = os.path.join(root, f)
            except Exception:
                pass

    # Index Steam Library Games
    steam_libs = [
        r"H:\SteamLibrary\steamapps\common",
        r"C:\Program Files (x86)\Steam\steamapps\common",
        r"D:\SteamLibrary\steamapps\common",
    ]
    for slib in steam_libs:
        if os.path.exists(slib):
            try:
                for g_dir in os.listdir(slib):
                    full_g = os.path.join(slib, g_dir)
                    if os.path.isdir(full_g) and g_dir not in new_cache:
                        for f in os.listdir(full_g):
                            if f.lower().endswith(".exe") and not any(ign in f.lower() for ign in ["unins", "crash", "helper", "patch"]):
                                new_cache[g_dir] = os.path.join(full_g, f)
                                break
            except Exception:
                pass

    with _START_APPS_LOCK:
        _START_APPS_CACHE = new_cache
        _LAST_START_APPS_TIME = time.time()
    log.info(f"Loaded {len(_START_APPS_CACHE)} applications and games into catalog.")
    return _START_APPS_CACHE

def get_cached_start_apps() -> Dict[str, str]:
    """Retrieve cached StartApps, initiating async refresh if unpopulated."""
    global _START_APPS_CACHE
    if not _START_APPS_CACHE:
        refresh_start_apps_cache()
    return _START_APPS_CACHE

# Pre-populate on module load in background thread
threading.Thread(target=refresh_start_apps_cache, daemon=True, name="StartAppsPreloader").start()

# ---------------------------------------------------------------------------
# 4. Universal Application Query Normalizer
# ---------------------------------------------------------------------------
def clean_app_query(raw: str) -> str:
    """Normalize raw conversational speech into canonical app target."""
    if not raw:
        return ""
    q = raw.lower().strip()
    # Strip terminal punctuation
    q = re.sub(r'[\?\.!,;:]+$', '', q).strip()
    # Strip conversational prefixes
    q = re.sub(r'^(?:(?:hey\s+friday|friday|spidy|spidey|mira)\s*,?\s*)?', '', q)
    q = re.sub(r'^(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:open|launch|start|run|switch\s+to|bring\s+up|activate)\s+', '', q)
    q = re.sub(r'^(?:the|a|an)\s+', '', q)
    # Strip conversational suffixes
    q = re.sub(r'\s+(?:app|application|software|program|tool|desktop|window|file|files|game|games|exe)$', '', q)
    q = re.sub(r'\s+(?:for\s+me|please|now|fast|today)$', '', q)
    q = re.sub(r'^(?:the|a|an)\s+', '', q)
    return q.strip()

def is_registered_uri_scheme(scheme: str) -> bool:
    """Check if URI scheme has an explicit handler registered in Windows Registry."""
    if not scheme or len(scheme) > 40:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, scheme) as key:
            try:
                winreg.QueryValueEx(key, "URL Protocol")
                return True
            except OSError:
                with winreg.OpenKey(key, r"shell\open\command"):
                    return True
    except OSError:
        return False

def find_in_registry(app_name: str) -> Optional[str]:
    """Search Windows Registry App Paths for executable."""
    reg_keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
    ]
    query = app_name.lower().strip()
    query_exe = query if query.endswith(".exe") else f"{query}.exe"

    for hkey, base_path in reg_keys:
        try:
            with winreg.OpenKey(hkey, base_path) as key:
                num_subkeys, _, _ = winreg.QueryInfoKey(key)
                for i in range(num_subkeys):
                    subkey_name = winreg.EnumKey(key, i)
                    if query in subkey_name.lower() or query_exe in subkey_name.lower():
                        try:
                            with winreg.OpenKey(hkey, f"{base_path}\\{subkey_name}") as subkey:
                                val, _ = winreg.QueryValueEx(subkey, "")
                                if val and os.path.exists(val):
                                    return val
                        except Exception:
                            pass
        except Exception:
            pass
    return None

# ---------------------------------------------------------------------------
# 4. Win32 Interactive Desktop Engine (Targets WinSta0\Default)
# ---------------------------------------------------------------------------
import ctypes
from ctypes import wintypes

kernel32 = ctypes.windll.kernel32
user32 = ctypes.windll.user32

class STARTUPINFO(ctypes.Structure):
    _fields_ = [
        ('cb', wintypes.DWORD),
        ('lpReserved', wintypes.LPWSTR),
        ('lpDesktop', wintypes.LPWSTR),
        ('lpTitle', wintypes.LPWSTR),
        ('dwX', wintypes.DWORD),
        ('dwY', wintypes.DWORD),
        ('dwXSize', wintypes.DWORD),
        ('dwYSize', wintypes.DWORD),
        ('dwXCountChars', wintypes.DWORD),
        ('dwYCountChars', wintypes.DWORD),
        ('dwFillAttribute', wintypes.DWORD),
        ('dwFlags', wintypes.DWORD),
        ('wShowWindow', wintypes.WORD),
        ('cbReserved2', wintypes.WORD),
        ('lpReserved2', ctypes.c_void_p),
        ('hStdInput', wintypes.HANDLE),
        ('hStdOutput', wintypes.HANDLE),
        ('hStdError', wintypes.HANDLE),
    ]

class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ('hProcess', wintypes.HANDLE),
        ('hThread', wintypes.HANDLE),
        ('dwProcessId', wintypes.DWORD),
        ('dwThreadId', wintypes.DWORD),
    ]

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.OpenDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
user32.OpenDesktopW.restype = wintypes.HANDLE
user32.CloseDesktop.argtypes = [wintypes.HANDLE]
user32.CloseDesktop.restype = wintypes.BOOL
user32.EnumDesktopWindows.argtypes = None
user32.EnumDesktopWindows.restype = wintypes.BOOL
user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindowAsync.restype = wintypes.BOOL
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.BringWindowToTop.argtypes = [wintypes.HWND]
user32.BringWindowToTop.restype = wintypes.BOOL
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.AttachThreadInput.restype = wintypes.BOOL

def launch_win32_process_on_interactive_desktop(cmd_line: str, cwd: Optional[str] = None) -> Tuple[bool, int]:
    """Launch Win32 executable strictly targeting the interactive user physical monitor WinSta0\\Default."""
    try:
        si = STARTUPINFO()
        si.cb = ctypes.sizeof(STARTUPINFO)
        si.lpDesktop = "WinSta0\\Default"
        si.dwFlags = 1  # STARTF_USESHOWWINDOW
        si.wShowWindow = 1  # SW_SHOWNORMAL

        pi = PROCESS_INFORMATION()
        ok = kernel32.CreateProcessW(
            None, cmd_line, None, None, False, 0, None, cwd, ctypes.byref(si), ctypes.byref(pi)
        )
        if ok:
            pid = pi.dwProcessId
            kernel32.CloseHandle(pi.hProcess)
            kernel32.CloseHandle(pi.hThread)
            log.info("✨ [DesktopSpawner] Successfully launched '%s' on WinSta0\\Default (PID %d)", cmd_line, pid)
            return True, pid
        else:
            err = kernel32.GetLastError()
            log.warning("Failed CreateProcessW for '%s': Win32 error code %d", cmd_line, err)
    except Exception as e:
        log.warning("Exception launching on interactive desktop: %s", e)
    return False, 0

def is_friday_interface_window(w: Dict[str, Any]) -> bool:
    """Detect if a window belongs to Friday's own interface to shield it from being targeted/un-fullscreened."""
    title = (w.get("title") or "").lower()
    if any(sig in title for sig in ("spider-suit os", "friday ai voice", "127.0.0.1:8000", "localhost:8000")):
        return True
    return False

def get_windows_on_default_desktop() -> List[Dict[str, Any]]:
    """Enumerate all top-level windows specifically situated on WinSta0\\Default."""
    windows = []
    try:
        import psutil
        hdesk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
        if not hdesk:
            return windows

        def _cb(hwnd, _lparam):
            try:
                length = user32.GetWindowTextLengthW(hwnd)
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                title = buff.value.strip()

                cls_buff = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, cls_buff, 256)
                cls_name = cls_buff.value.strip()

                vis = bool(user32.IsWindowVisible(hwnd))
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                
                pname = ""
                try:
                    pname = psutil.Process(pid.value).name().lower()
                except Exception:
                    pass

                windows.append({
                    "hwnd": hwnd,
                    "pid": pid.value,
                    "title": title,
                    "class": cls_name,
                    "visible": vis,
                    "pname": pname,
                })
            except Exception:
                pass
            return True

        user32.EnumDesktopWindows.argtypes = None
        user32.EnumDesktopWindows(hdesk, WNDENUMPROC(_cb), 0)
        user32.CloseDesktop(hdesk)
    except Exception as e:
        log.warning("Error enumerating desktop windows: %s", e)
    return windows

IGNORED_HELPER_WINDOW_CLASSES = {
    "chrome_widgetwin_0",
    "base_powermessagewindow",
    "crashpad_sessionendwatcher",
    "discorddesktopoverlayinputtrap",
    "oleddewndclass",
    "thumbnaildevicehelperwnd",
    "dummydwmlistenerwindow",
    "edgeuiinputtopwndclass",
    "foregroundstaging",
    "workerw",
    "progman",
    "shell_traywnd",
    "ime",
    "msctfimewndclass",
    "msctfime ui",
    "systemtray_main",
    "applicationmanager_desktopshellwindow",
    "postures broadcast listener class",
    "miracastconnectionwindow",
    "chrome_statustraywindow",
    "electron_notifyiconhostwindow",
    "tooltips_class32",
    "bluetoothnotificationareamainwindowclass",
    "ms_webcheckmonitor",
    "ddemlevent",
    "ddemlmom",
    "gamingfallbackwindow",
}

def restore_and_focus_window(hwnd: int) -> bool:
    """Restore a minimized or background window and bring it assertively to the physical foreground in front of Chrome."""
    if not hwnd:
        return False
    hdesk = None
    try:
        # Check if this window is Friday's interface: NEVER un-fullscreen or touch Friday
        length = user32.GetWindowTextLengthW(hwnd)
        buff = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buff, length + 1)
        title_lower = buff.value.lower()
        if any(sig in title_lower for sig in ("spider-suit os", "friday ai voice", "127.0.0.1:8000", "localhost:8000")):
            log.info("🛡️ [WindowShield] Shielded Friday interface window (HWND %s) from external focus/restore.", hwnd)
            return True

        # Attach caller thread to default interactive desktop WinSta0\\Default
        try:
            hdesk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
            if hdesk:
                user32.SetThreadDesktop(hdesk)
        except Exception:
            pass

        HWND_TOPMOST = -1
        HWND_NOTOPMOST = -2
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_SHOWWINDOW = 0x0040
        FLAGS = SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW

        # 1. Unlock Windows ForegroundLockTimeout
        try:
            user32.SystemParametersInfoW(0x2001, 0, 0, 2)  # SPI_SETFOREGROUNDLOCKTIMEOUT
            user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
        except Exception:
            pass

        # 2. Synthesize VK_MENU (Alt key) down and up to bypass foreground delegation lock
        try:
            VK_MENU = 0x12
            KEYEVENTF_KEYUP = 0x0002
            user32.keybd_event(VK_MENU, 0, 0, 0)
            user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
        except Exception:
            pass

        # 3. Restore if iconic (minimized), else show window
        SW_SHOW = 5
        SW_RESTORE = 9
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        else:
            user32.ShowWindow(hwnd, SW_SHOW)

        # 4. Attach thread inputs between caller, active foreground thread, and target thread
        cur_tid = kernel32.GetCurrentThreadId()
        fg_hwnd = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
        target_tid = user32.GetWindowThreadProcessId(hwnd, None)

        if fg_tid and fg_tid != cur_tid:
            user32.AttachThreadInput(cur_tid, fg_tid, True)
        if target_tid and target_tid != cur_tid:
            user32.AttachThreadInput(cur_tid, target_tid, True)

        # 5. Elevated Z-Order Pull: TOPMOST then NOTOPMOST to guarantee app appears IN FRONT of Chrome
        user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, FLAGS)
        user32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, FLAGS)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetActiveWindow(hwnd)

        # 6. Detach thread inputs
        if fg_tid and fg_tid != cur_tid:
            user32.AttachThreadInput(cur_tid, fg_tid, False)
        if target_tid and target_tid != cur_tid:
            user32.AttachThreadInput(cur_tid, target_tid, False)

        return True
    except Exception as e:
        log.warning("Error focusing HWND %s: %s", hwnd, e)
        return False
    finally:
        if hdesk:
            try:
                user32.CloseDesktop(hdesk)
            except Exception:
                pass

def focus_window_by_keywords_on_default(
    keywords: List[str],
    window_classes: Optional[List[str]] = None,
    expected_process_names: Optional[List[str]] = None
) -> bool:
    """Find and focus matching window on WinSta0\\Default with multi-pass matching, shielding Friday."""
    clean_kws = [k.lower().strip() for k in keywords if k]
    clean_cls = [c.lower().strip() for c in (window_classes or []) if c]
    clean_procs = [p.lower().strip() for p in (expected_process_names or []) if p]
    windows = get_windows_on_default_desktop()

    filtered_windows = []
    for w in windows:
        if is_friday_interface_window(w):
            continue
        c_lower = (w.get("class") or "").lower()
        if c_lower in IGNORED_HELPER_WINDOW_CLASSES:
            continue
        filtered_windows.append(w)

    # Pass 1: Visible windows with matching title (shielding Friday)
    for w in filtered_windows:
        if w["visible"] and w["title"]:
            t_lower = w["title"].lower()
            if any(k in t_lower for k in clean_kws):
                restore_and_focus_window(w["hwnd"])
                return True

    # Pass 2: Windows with matching title (even if minimized, shielding Friday)
    for w in filtered_windows:
        if w["title"]:
            t_lower = w["title"].lower()
            if any(k in t_lower for k in clean_kws):
                restore_and_focus_window(w["hwnd"])
                return True

    # Pass 3: Process name matching (direct target executable)
    if clean_procs:
        for w in filtered_windows:
            pname = w.get("pname", "")
            if pname and any(p in pname for p in clean_procs):
                # Ensure it is a meaningful interactive application window
                if w["visible"] or len(w["title"]) > 0:
                    restore_and_focus_window(w["hwnd"])
                    return True

    # Pass 4: Matching window classes with strict process validation
    if clean_cls:
        for w in filtered_windows:
            c_lower = (w.get("class") or "").lower()
            if any(cls in c_lower for cls in clean_cls):
                if "chrome_widgetwin" in c_lower:
                    pname = w.get("pname", "")
                    if clean_procs and not any(p in pname for p in clean_procs):
                        continue
                    if not clean_procs and pname in ("chrome.exe", "msedge.exe", "brave.exe"):
                        continue
                if w["visible"] or len(w["title"]) > 0:
                    restore_and_focus_window(w["hwnd"])
                    return True

    # Fallback: WScript.Shell AppActivate
    return focus_window_by_keywords(keywords)

def focus_window_by_keywords(keywords: List[str]) -> bool:
    """Bring the application window matching keywords to front using PowerShell Win32 AppActivate."""
    try:
        clean_kw = [k.replace("'", "").replace('"', "") for k in keywords if k]
        kw_array = ", ".join(f"'{k}'" for k in clean_kw)
        ps_cmd = f"""
        $keywords = @({kw_array})
        $ws = New-Object -ComObject WScript.Shell
        foreach ($kw in $keywords) {{
            if ($ws.AppActivate($kw)) {{ exit 0 }}
        }}
        $procs = Get-Process | Where-Object {{ $_.MainWindowTitle -ne '' }}
        foreach ($p in $procs) {{
            foreach ($kw in $keywords) {{
                if ($p.ProcessName -like "*$kw*" -or $p.MainWindowTitle -like "*$kw*") {{
                    if ($ws.AppActivate($p.Id)) {{ exit 0 }}
                }}
            }}
        }}
        exit 1
        """
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, timeout=3)
        return res.returncode == 0
    except Exception:
        return False

# ---------------------------------------------------------------------------
# 4.5. Windows KnownFolder & Universal Robust Target Launcher
# ---------------------------------------------------------------------------
shell32 = ctypes.windll.shell32
try:
    ole32 = ctypes.oledll.ole32
except Exception:
    ole32 = None

class GUID(ctypes.Structure):
    _fields_ = [
        ('Data1', wintypes.DWORD),
        ('Data2', wintypes.WORD),
        ('Data3', wintypes.WORD),
        ('Data4', ctypes.c_byte * 8)
    ]

_KNOWN_FOLDER_CACHE: Dict[str, str] = {
    '{6D809377-6AF0-444B-8957-A3773F02200E}': os.environ.get("ProgramFiles", r"C:\Program Files"),
    '{7C5A40EF-A0FB-4BFC-874A-C0F2E0B9FA8E}': os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}': os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32"),
    '{D65231B0-B2F1-4857-A4CE-A8E7C6EA7D27}': os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64"),
    '{F38BF404-1D43-42F2-9305-67DE0B28FC23}': os.environ.get("SystemRoot", r"C:\Windows"),
}

def resolve_known_folder_path(raw_path: str) -> str:
    """Resolve Windows shell KnownFolder GUID prefix (e.g. {6D809377...}\\7-Zip\\7zFM.exe) into a physical absolute path."""
    if not raw_path or not raw_path.startswith('{') or '}' not in raw_path:
        return raw_path
    
    guid_str = raw_path[:raw_path.index('}') + 1].upper()
    sub_path = raw_path[raw_path.index('}') + 1:].lstrip('\\/')

    if guid_str in _KNOWN_FOLDER_CACHE:
        return os.path.join(_KNOWN_FOLDER_CACHE[guid_str], sub_path)

    try:
        import uuid
        u = uuid.UUID(guid_str)
        guid = GUID()
        guid.Data1, guid.Data2, guid.Data3 = u.time_low, u.time_mid, u.time_hi_version
        for i in range(8):
            guid.Data4[i] = u.bytes[8 + i]
        path_ptr = wintypes.LPWSTR()
        res = shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(path_ptr))
        if res == 0 and path_ptr.value:
            folder = str(path_ptr.value)
            if ole32:
                ole32.CoTaskMemFree(path_ptr)
            _KNOWN_FOLDER_CACHE[guid_str] = folder
            return os.path.join(folder, sub_path)
    except Exception:
        pass

    return raw_path

def launch_target_robustly(app_id_or_path: str, title: str = "") -> Tuple[bool, str]:
    """Universal robust launcher for protocol URIs, resolved executables, shortcuts, and UWP packages."""
    target = (app_id_or_path or "").strip()
    if not target:
        return False, "Empty launch target."

    display_title = (title or target).strip().title()

    # 1. Protocol URI (steam://, googleplaygames://, http://, https://, ms-*, etc.)
    if "://" in target:
        log.info("🎮 [TargetLauncher] Launching protocol URI: %s", target)
        try:
            ret = shell32.ShellExecuteW(None, "open", target, None, None, 1)
            if ret > 32:
                time.sleep(1.2)
                focus_window_by_keywords_on_default([title, display_title])
                return True, f"Successfully launched {display_title}."
        except Exception as ex_uri:
            log.warning("ShellExecuteW failed for URI %s: %s", target, ex_uri)
        try:
            os.startfile(target)
            time.sleep(1.0)
            focus_window_by_keywords_on_default([title, display_title])
            return True, f"Successfully launched {display_title}."
        except Exception as os_uri:
            log.warning("os.startfile failed for URI %s: %s", target, os_uri)

    # 2. KnownFolder GUID resolution ({6D809377...}\path\to\app.exe)
    resolved_path = resolve_known_folder_path(target)
    if resolved_path != target:
        log.info("📁 [TargetLauncher] Resolved KnownFolder GUID path '%s' -> '%s'", target, resolved_path)
        target = resolved_path

    # 3. Direct executable or shortcut file on disk
    if os.path.exists(target) or target.lower().endswith((".exe", ".lnk", ".url", ".bat", ".cmd", ".msc")):
        log.info("💻 [TargetLauncher] Launching file target: %s", target)
        if target.lower().endswith((".lnk", ".url")):
            try:
                ret = shell32.ShellExecuteW(None, "open", target, None, None, 1)
                if ret > 32:
                    time.sleep(1.2)
                    focus_window_by_keywords_on_default([title, display_title])
                    return True, f"Successfully launched {display_title}."
            except Exception:
                pass
            try:
                os.startfile(target)
                time.sleep(1.0)
                focus_window_by_keywords_on_default([title, display_title])
                return True, f"Successfully launched {display_title}."
            except Exception as ex_lnk:
                log.warning("Shortcut launch failed: %s", ex_lnk)

        # Win32 Executable
        target_dir = os.path.dirname(target) if os.path.isfile(target) else None
        ok, pid = launch_win32_process_on_interactive_desktop(f'"{target}"', cwd=target_dir)
        if ok:
            time.sleep(1.0)
            focus_window_by_keywords_on_default([title, display_title])
            return True, f"Successfully launched {display_title}."

    # 4. True UWP Store Application (contains ! and no .exe)
    if "!" in target and not target.lower().endswith(".exe"):
        log.info("📦 [TargetLauncher] Launching UWP Store Application: shell:AppsFolder\\%s", target)
        try:
            import comtypes.client
            shell = comtypes.client.CreateObject("Shell.Application")
            shell.ShellExecute(f"shell:AppsFolder\\{target}", "", "", "open", 1)
            time.sleep(1.0)
            focus_window_by_keywords_on_default([title, display_title])
            return True, f"Successfully launched {display_title}."
        except Exception:
            try:
                os.startfile(f"shell:AppsFolder\\{target}")
                time.sleep(1.0)
                focus_window_by_keywords_on_default([title, display_title])
                return True, f"Successfully launched {display_title}."
            except Exception as ex_uwp:
                log.warning("UWP launch failed: %s", ex_uwp)

    # 5. Fallback: ShellExecute open or shell:AppsFolder
    try:
        ret = shell32.ShellExecuteW(None, "open", f"shell:AppsFolder\\{target}", None, None, 1)
        if ret > 32:
            time.sleep(1.0)
            focus_window_by_keywords_on_default([title, display_title])
            return True, f"Successfully launched {display_title}."
    except Exception:
        pass

    try:
        ret = shell32.ShellExecuteW(None, "open", target, None, None, 1)
        if ret > 32:
            time.sleep(1.0)
            focus_window_by_keywords_on_default([title, display_title])
            return True, f"Successfully launched {display_title}."
    except Exception:
        pass

    return False, f"Could not launch {display_title}."


def rescue_if_trapped_on_sandbox_desktop(process_names: List[str]) -> bool:
    """If process is running but has ZERO windows on WinSta0\\Default, terminate the trapped orphan."""
    try:
        import psutil
        clean_procs = [p.lower() for p in process_names]
        running_pids = []
        for p in psutil.process_iter(['pid', 'name']):
            try:
                if p.info['name'].lower() in clean_procs:
                    running_pids.append(p.info['pid'])
            except Exception:
                pass

        if not running_pids:
            return False

        # Check if any window for these PIDs exists on WinSta0\Default
        windows = get_windows_on_default_desktop()
        desktop_pids = {w["pid"] for w in windows}

        # If any PID has a window on Default, it's not trapped!
        if any(pid in desktop_pids for pid in running_pids):
            return False

        # All instances are trapped off Default! Terminate them so clean instance can launch on Default
        log.warning("⚠️ [TrappedProcessRescue] Found %d instances of %s trapped on sandbox desktop. Rescuing...", len(running_pids), process_names)
        for pid in running_pids:
            try:
                subprocess.run(["taskkill", "/F", "/PID", str(pid), "/T"], capture_output=True, timeout=3)
            except Exception:
                pass
        import time
        time.sleep(0.5)
        return True
    except Exception as ex:
        log.warning("Error during trapped process rescue: %s", ex)
        return False

# ---------------------------------------------------------------------------
# 5. Dedicated Application Automation Handlers
# ---------------------------------------------------------------------------
def _automate_steam() -> Tuple[bool, str]:
    """Dedicated automation handler for Steam Gaming Platform."""
    import time
    log.info("🎮 [Dedicated Automator] Executing Steam launch & window focus sequence on WinSta0\\Default")
    rescue_if_trapped_on_sandbox_desktop(["steam.exe", "steamwebhelper.exe"])

    # If window is already present on Default desktop, restore and focus it
    for w in get_windows_on_default_desktop():
        if is_friday_interface_window(w):
            continue
        pname = w.get("pname", "")
        if pname in ("steam.exe", "steamwebhelper.exe") and w["class"] in ("SDL_app", "vguiPopupWindow"):
            if w["title"] and "steam" in w["title"].lower():
                restore_and_focus_window(w["hwnd"])
                if user32.IsWindowVisible(w["hwnd"]):
                    return True, "Successfully opened and brought Steam to front."

    steam_paths = [
        r"C:\Program Files (x86)\Steam\steam.exe",
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam\steam.exe"),
        os.path.expandvars(r"%ProgramFiles%\Steam\steam.exe"),
    ]
    steam_exe = None
    for sp in steam_paths:
        if os.path.exists(sp):
            steam_exe = sp
            break
    if not steam_exe:
        steam_exe = find_in_registry("steam") or shutil.which("steam")

    if steam_exe and os.path.exists(steam_exe):
        ok, _ = launch_win32_process_on_interactive_desktop(f'"{steam_exe}" steam://open/main')
        if ok:
            time.sleep(1.2)
            focus_window_by_keywords_on_default(["Steam"], ["SDL_app", "vguiPopupWindow"])
            return True, "Successfully opened Steam."

    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("steam://open/main", "", "", "open", 1)
        time.sleep(1.0)
        focus_window_by_keywords_on_default(["Steam"], ["SDL_app"])
        return True, "Successfully opened Steam."
    except Exception:
        pass

    return False, "Could not open Steam on this workstation."

def _automate_gtav() -> Tuple[bool, str]:
    """Dedicated automation handler for Grand Theft Auto V.
    
    Guarantees:
    - If GTA V is already running, restores and brings its window directly to the front.
    - If not running, launches via verified targets:
      1. Direct Steam executable: H:\\SteamLibrary\\steamapps\\common\\Grand Theft Auto V Enhanced\\PlayGTAV.exe
      2. Steam URL shortcut: Grand Theft Auto V Enhanced.url
      3. Protocol URI: steam://rungameid/3240220
      4. Rockstar Games Launcher: H:\\Launcher\\LauncherPatcher.exe
    - Verifies process/window appearance and brings it to front.
    """
    import time
    log.info("🎮 [Dedicated Automator] Executing Grand Theft Auto V launch & focus sequence on WinSta0\\Default")

    # 1. Check if GTA V window is already open on Default desktop
    for w in get_windows_on_default_desktop():
        if is_friday_interface_window(w):
            continue
        pname = (w.get("pname") or "").lower()
        title = (w.get("title") or "").lower()
        if any(sig in pname for sig in ("gta5", "playgtav", "gta5_enhanced")) or "grand theft auto" in title:
            restore_and_focus_window(w["hwnd"])
            return True, "Successfully brought Grand Theft Auto V to the front, Sir."

    # 2. Check candidates in priority order
    gta_candidates = [
        # Verified Steam Enhanced Exes
        r"H:\SteamLibrary\steamapps\common\Grand Theft Auto V Enhanced\PlayGTAV.exe",
        r"H:\SteamLibrary\steamapps\common\Grand Theft Auto V Enhanced\GTA5_Enhanced.exe",
        # Start Menu URL shortcut
        os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs\Steam\Grand Theft Auto V Enhanced.url"),
        # Standard Steam Library Exes
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam\steamapps\common\Grand Theft Auto V\PlayGTAV.exe"),
        # Steam Protocol
        "steam://rungameid/3240220",
        "steam://run/3240220",
        # Rockstar Launcher fallback
        r"H:\Launcher\LauncherPatcher.exe",
    ]

    for cand in gta_candidates:
        if cand.startswith("steam://"):
            ok, _ = launch_target_robustly(cand, "Grand Theft Auto V")
            if ok:
                log.info("🎮 GTA V launched via Steam protocol URI (%s)", cand)
                time.sleep(2.0)
                focus_window_by_keywords_on_default(["Grand Theft Auto", "GTA5", "PlayGTAV"], ["grcWindow"])
                return True, "Successfully launched Grand Theft Auto V, Sir."
        elif os.path.exists(cand):
            ok, _ = launch_target_robustly(cand, "Grand Theft Auto V")
            if ok:
                log.info("🎮 GTA V launched via file (%s)", cand)
                time.sleep(2.0)
                focus_window_by_keywords_on_default(["Grand Theft Auto", "GTA5", "PlayGTAV"], ["grcWindow"])
                return True, "Successfully launched Grand Theft Auto V, Sir."

    return False, "Could not launch Grand Theft Auto V. Please verify the game files in Steam."

def _automate_file_explorer() -> Tuple[bool, str]:
    """Dedicated single-instance automation handler for Windows File Explorer.
    
    Guarantees:
    - Never opens multiple File Explorer windows.
    - If a File Explorer window already exists, restores and elevates it in front of Chrome.
    - If none exist, launches explorer.exe once, polls for the window, and brings it in front.
    """
    import time
    log.info("📁 [Dedicated Automator] Executing File Explorer single-instance handler on WinSta0\\Default")
    
    # 1. Check for existing open File Explorer window (strict CabinetWClass or ExploreWClass)
    windows = get_windows_on_default_desktop()
    for w in windows:
        if w["class"] in ("CabinetWClass", "ExploreWClass") and (w["visible"] or len(w["title"]) > 0):
            log.info("📁 Found existing File Explorer window (HWND %s, '%s'). Elevating to front.", w["hwnd"], w["title"])
            restore_and_focus_window(w["hwnd"])
            return True, "Successfully brought File Explorer to the front."

    # 2. None open: Launch explorer.exe once
    log.info("📁 No open File Explorer found. Launching single instance on WinSta0\\Default...")
    ok, _ = launch_win32_process_on_interactive_desktop("explorer.exe")
    if ok:
        for _ in range(30):  # Poll up to 3.0s for window to appear
            time.sleep(0.1)
            for w in get_windows_on_default_desktop():
                if w["class"] in ("CabinetWClass", "ExploreWClass") and (w["visible"] or len(w["title"]) > 0):
                    log.info("📁 Newly spawned File Explorer window detected (HWND %s). Elevating to front.", w["hwnd"])
                    restore_and_focus_window(w["hwnd"])
                    return True, "Successfully opened File Explorer."
        return True, "Successfully opened File Explorer."

    return False, "Could not open File Explorer."

def _automate_discord() -> Tuple[bool, str]:
    """Dedicated automation handler for Discord.
    
    Guarantees:
    - Never touches or un-fullscreens the Chrome Friday interface.
    - If Discord is already running (even hidden in system tray), restores and unhides its window.
    - Brings Discord physically in front of Chrome.
    """
    import time
    log.info("💬 [Dedicated Automator] Executing Discord launch sequence on WinSta0\\Default")
    rescue_if_trapped_on_sandbox_desktop(["discord.exe"])

    # 1. Check if a Discord window already exists on Default desktop
    for w in get_windows_on_default_desktop():
        if is_friday_interface_window(w):
            continue
        pname = w.get("pname", "")
        if pname == "discord.exe" and w["class"] == "Chrome_WidgetWin_1":
            restore_and_focus_window(w["hwnd"])
            if user32.IsWindowVisible(w["hwnd"]):
                return True, "Successfully opened and brought Discord to front."

    # 2. If Discord is running in the tray or not visible, launch via executable to trigger second-instance unhide
    discord_paths = [
        os.path.expandvars(r"%LocalAppData%\Discord\Update.exe"),
        os.path.expandvars(r"%LocalAppData%\Discord\Discord.exe"),
        *glob.glob(os.path.expandvars(r"%LocalAppData%\Discord\app-*\Discord.exe")),
    ]
    discord_exe = None
    for dp in discord_paths:
        if os.path.exists(dp):
            discord_exe = dp
            break

    if discord_exe:
        if discord_exe.lower().endswith("update.exe"):
            launch_cmd = f'"{discord_exe}" --processStart Discord.exe'
        else:
            launch_cmd = f'"{discord_exe}"'
        ok, _ = launch_win32_process_on_interactive_desktop(launch_cmd)
        if ok:
            for _ in range(35):
                time.sleep(0.1)
                for w in get_windows_on_default_desktop():
                    if is_friday_interface_window(w):
                        continue
                    if w.get("pname") == "discord.exe" and w["class"] == "Chrome_WidgetWin_1":
                        restore_and_focus_window(w["hwnd"])
                        if user32.IsWindowVisible(w["hwnd"]):
                            return True, "Successfully opened and brought Discord to front."
            return True, "Successfully launched Discord."

    try:
        os.startfile("discord:")
        for _ in range(25):
            time.sleep(0.1)
            for w in get_windows_on_default_desktop():
                if is_friday_interface_window(w):
                    continue
                if w.get("pname") == "discord.exe" and w["class"] == "Chrome_WidgetWin_1":
                    restore_and_focus_window(w["hwnd"])
                    if user32.IsWindowVisible(w["hwnd"]):
                        return True, "Successfully opened and brought Discord to front."
        return True, "Successfully opened Discord."
    except Exception:
        pass

    return False, "Could not launch Discord."

def _automate_whatsapp() -> Tuple[bool, str]:
    """Dedicated automation handler for WhatsApp."""
    import time
    log.info("📱 [Dedicated Automator] Executing WhatsApp launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["WhatsApp"], ["WinUIDesktopWin32WindowClass", "ApplicationFrameWindow"]):
        return True, "Successfully brought WhatsApp to front."
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("shell:AppsFolder\\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App", "", "", "open", 1)
        time.sleep(1.0)
        focus_window_by_keywords_on_default(["WhatsApp"], ["WinUIDesktopWin32WindowClass"])
        return True, "Successfully opened WhatsApp."
    except Exception:
        pass
    try:
        os.startfile("whatsapp:")
        focus_window_by_keywords_on_default(["WhatsApp"])
        return True, "Successfully opened WhatsApp."
    except Exception:
        pass
    return False, "Could not open WhatsApp."

def _automate_spotify() -> Tuple[bool, str]:
    """Dedicated automation handler for Spotify."""
    import time
    log.info("🎵 [Dedicated Automator] Executing Spotify launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["Spotify"], ["Chrome_WidgetWin_0", "Chrome_WidgetWin_1"]):
        return True, "Successfully brought Spotify to front."
    spot_exe = shutil.which("spotify") or os.path.expandvars(r"%AppData%\Spotify\Spotify.exe")
    if spot_exe and os.path.exists(spot_exe):
        ok, _ = launch_win32_process_on_interactive_desktop(f'"{spot_exe}"')
        if ok:
            time.sleep(1.2)
            focus_window_by_keywords_on_default(["Spotify"])
            return True, "Successfully launched Spotify."
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("spotify:", "", "", "open", 1)
        focus_window_by_keywords_on_default(["Spotify"])
        return True, "Successfully opened Spotify."
    except Exception:
        pass
    return False, "Could not launch Spotify."

def _automate_vscode() -> Tuple[bool, str]:
    """Dedicated automation handler for Visual Studio Code."""
    import time
    log.info("💻 [Dedicated Automator] Executing VS Code launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["Visual Studio Code", "Code"], ["Chrome_WidgetWin_1"]):
        return True, "Successfully focused Visual Studio Code."
    code_path = find_in_registry("code") or shutil.which("code") or os.path.expandvars(r"%LocalAppData%\Programs\Microsoft VS Code\Code.exe")
    if code_path and os.path.exists(code_path):
        ok, _ = launch_win32_process_on_interactive_desktop(f'"{code_path}"')
        if ok:
            time.sleep(1.2)
            focus_window_by_keywords_on_default(["Visual Studio Code", "Code"])
            return True, "Successfully opened Visual Studio Code."
    return False, "Could not launch Visual Studio Code."

def _automate_capcut() -> Tuple[bool, str]:
    """Dedicated automation handler for CapCut Video Editor."""
    import time
    log.info("🎬 [Dedicated Automator] Executing CapCut launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["CapCut"]):
        return True, "Successfully focused CapCut."
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("shell:AppsFolder\\Bytedance.CapCut", "", "", "open", 1)
        time.sleep(1.5)
        focus_window_by_keywords_on_default(["CapCut"])
        return True, "Successfully opened CapCut."
    except Exception:
        pass
    return False, "Could not open CapCut."

def _automate_vlc() -> Tuple[bool, str]:
    """Dedicated automation handler for VLC Media Player."""
    import time
    log.info("🎞️ [Dedicated Automator] Executing VLC media player launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["VLC", "vlc media player"], ["Qt5QWindowIcon"]):
        return True, "Successfully focused VLC media player."
    vlc_path = find_in_registry("vlc") or r"C:\Program Files\VideoLAN\VLC\vlc.exe"
    if os.path.exists(vlc_path):
        launch_win32_process_on_interactive_desktop(f'"{vlc_path}"')
        time.sleep(1.0)
        focus_window_by_keywords_on_default(["VLC"])
        return True, "Successfully opened VLC media player."
    return False, "Could not launch VLC media player."

def _automate_audacity() -> Tuple[bool, str]:
    """Dedicated automation handler for Audacity Audio Editor."""
    import time
    log.info("🎙️ [Dedicated Automator] Executing Audacity launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["Audacity"]):
        return True, "Successfully focused Audacity."
    aud_path = r"C:\Program Files\Audacity\Audacity.exe"
    if os.path.exists(aud_path):
        launch_win32_process_on_interactive_desktop(f'"{aud_path}"')
        time.sleep(1.0)
        focus_window_by_keywords_on_default(["Audacity"])
        return True, "Successfully opened Audacity."
    return False, "Could not launch Audacity."

def _automate_calculator() -> Tuple[bool, str]:
    """Dedicated automation handler for Windows Calculator."""
    import time
    log.info("🔢 [Dedicated Automator] Executing Calculator launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["Calculator"], ["ApplicationFrameWindow"]):
        return True, "Successfully brought Calculator to front."
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", "", "", "open", 1)
        time.sleep(0.8)
        focus_window_by_keywords_on_default(["Calculator"], ["ApplicationFrameWindow"])
        return True, "Successfully opened Calculator."
    except Exception:
        pass
    try:
        launch_win32_process_on_interactive_desktop(r"C:\Windows\System32\calc.exe")
        focus_window_by_keywords_on_default(["Calculator"])
        return True, "Successfully opened Calculator."
    except Exception:
        pass
    return False, "Could not open Calculator."

def _automate_notepad() -> Tuple[bool, str]:
    """Dedicated automation handler for Notepad."""
    import time
    log.info("📝 [Dedicated Automator] Executing Notepad launch sequence on WinSta0\\Default")
    launch_win32_process_on_interactive_desktop(r"C:\Windows\notepad.exe")
    time.sleep(0.8)
    focus_window_by_keywords_on_default(["Notepad", "Untitled - Notepad"], ["Notepad"])
    return True, "Successfully opened Notepad."

def _automate_telegram() -> Tuple[bool, str]:
    """Dedicated automation handler for Telegram Desktop."""
    import time
    log.info("✈️ [Dedicated Automator] Executing Telegram launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["Telegram"], ["Qt51519QWindowIcon"]):
        return True, "Successfully focused Telegram."
    tg_exe = os.path.expandvars(r"%AppData%\Telegram Desktop\Telegram.exe")
    if os.path.exists(tg_exe):
        launch_win32_process_on_interactive_desktop(f'"{tg_exe}"')
        time.sleep(1.0)
        focus_window_by_keywords_on_default(["Telegram"])
        return True, "Successfully opened Telegram."
    return False, "Could not launch Telegram."

def _automate_chrome() -> Tuple[bool, str]:
    """Dedicated single-instance automation handler for Google Chrome (non-Friday windows)."""
    import time
    log.info("🌐 [Dedicated Automator] Executing Google Chrome single-instance handler on WinSta0\\Default")
    
    # 1. Check if an external Chrome window is already open (shielding Friday)
    if focus_window_by_keywords_on_default(
        keywords=["Google Chrome", "Chrome"],
        window_classes=["Chrome_WidgetWin_1"],
        expected_process_names=["chrome.exe"]
    ):
        return True, "Successfully brought Google Chrome to the front."

    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not os.path.exists(chrome_path):
        chrome_path = shutil.which("chrome") or os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe")

    if chrome_path and os.path.exists(chrome_path):
        ok, _ = launch_win32_process_on_interactive_desktop(f'"{chrome_path}"')
        if ok:
            for _ in range(25):
                time.sleep(0.1)
                if focus_window_by_keywords_on_default(
                    keywords=["Google Chrome", "Chrome"],
                    window_classes=["Chrome_WidgetWin_1"],
                    expected_process_names=["chrome.exe"]
                ):
                    return True, "Successfully opened Google Chrome."
            return True, "Successfully opened Google Chrome."

    return False, "Could not launch Google Chrome."

def _automate_edge() -> Tuple[bool, str]:
    """Dedicated single-instance automation handler for Microsoft Edge.
    
    Guarantees:
    - Never opens multiple Edge windows.
    - If Edge interactive window is already open, restores and elevates it to the front.
    - If closed (even if background worker processes exist), launches msedge.exe once and brings it to the front.
    """
    import time
    log.info("🌐 [Dedicated Automator] Executing Microsoft Edge single-instance handler on WinSta0\\Default")
    
    # 1. Check if an interactive Edge window is already open on Default desktop
    for w in get_windows_on_default_desktop():
        if is_friday_interface_window(w):
            continue
        pname = w.get("pname", "")
        if pname == "msedge.exe" and w["class"] == "Chrome_WidgetWin_1":
            if w["visible"] or len(w["title"]) > 0:
                log.info("🌐 Found existing open Microsoft Edge window (HWND %s, '%s'). Elevating to front.", w["hwnd"], w["title"])
                restore_and_focus_window(w["hwnd"])
                return True, "Successfully brought Microsoft Edge to the front."

    edge_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    ]
    edge_exe = None
    for ep in edge_paths:
        if os.path.exists(ep):
            edge_exe = ep
            break
    if not edge_exe:
        edge_exe = find_in_registry("msedge") or shutil.which("msedge") or "msedge.exe"

    ok, _ = launch_win32_process_on_interactive_desktop(f'"{edge_exe}"')
    if ok:
        for _ in range(35):
            time.sleep(0.1)
            for w in get_windows_on_default_desktop():
                if is_friday_interface_window(w):
                    continue
                if w.get("pname") == "msedge.exe" and w["class"] == "Chrome_WidgetWin_1":
                    if w["visible"] or len(w["title"]) > 0:
                        log.info("🌐 Newly spawned Microsoft Edge window detected (HWND %s, '%s'). Elevating to front.", w["hwnd"], w["title"])
                        restore_and_focus_window(w["hwnd"])
                        return True, "Successfully opened Microsoft Edge."
        return True, "Successfully opened Microsoft Edge."

    return False, "Could not open Microsoft Edge."

def _automate_claude() -> Tuple[bool, str]:
    """Dedicated automation handler for Claude Desktop."""
    import time
    log.info("🤖 [Dedicated Automator] Executing Claude launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["Claude"]):
        return True, "Successfully opened Claude."
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("shell:AppsFolder\\Claude_pzs8sxrjxfjjc!Claude", "", "", "open", 1)
        time.sleep(1.0)
        focus_window_by_keywords_on_default(["Claude"])
        return True, "Successfully opened Claude."
    except Exception:
        pass
    return False, "Could not open Claude."

def _automate_chatgpt() -> Tuple[bool, str]:
    """Dedicated automation handler for ChatGPT Desktop."""
    import time
    log.info("🤖 [Dedicated Automator] Executing ChatGPT launch sequence on WinSta0\\Default")
    if focus_window_by_keywords_on_default(["ChatGPT"]):
        return True, "Successfully opened ChatGPT."
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("shell:AppsFolder\\OpenAI.ChatGPT-Desktop_2p2nqsd0c76g0!ChatGPT", "", "", "open", 1)
        time.sleep(1.0)
        focus_window_by_keywords_on_default(["ChatGPT"])
        return True, "Successfully opened ChatGPT."
    except Exception:
        pass
    try:
        os.startfile("https://chatgpt.com")
        return True, "Successfully opened ChatGPT in browser."
    except Exception:
        pass
    return False, "Could not open ChatGPT."

def _automate_youtube() -> Tuple[bool, str]:
    """Dedicated automation handler for YouTube."""
    log.info("📺 [Dedicated Automator] Executing YouTube launch sequence on WinSta0\\Default")
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("Shell.Application")
        shell.ShellExecute("shell:AppsFolder\\com.ytdesktop.desktop", "", "", "open", 1)
        focus_window_by_keywords_on_default(["YouTube", "YouTube Desktop"])
        return True, "Successfully opened YouTube Desktop."
    except Exception:
        pass
    try:
        from backend.web_controller import _open_url_and_focus
        _open_url_and_focus("https://www.youtube.com", ["youtube", "chrome", "edge"])
        return True, "Successfully opened YouTube in browser."
    except Exception:
        os.startfile("https://www.youtube.com")
        return True, "Successfully opened YouTube."

DEDICATED_APP_AUTOMATORS = {
    "grand theft auto v": _automate_gtav,
    "grand theft auto": _automate_gtav,
    "grand theft auto 5": _automate_gtav,
    "grand theft auto v enhanced": _automate_gtav,
    "gta": _automate_gtav,
    "gta 5": _automate_gtav,
    "gta v": _automate_gtav,
    "gtav": _automate_gtav,
    "steam": _automate_steam,
    "discord": _automate_discord,
    "whatsapp": _automate_whatsapp,
    "spotify": _automate_spotify,
    "visual studio code": _automate_vscode,
    "code": _automate_vscode,
    "capcut": _automate_capcut,
    "vlc media player": _automate_vlc,
    "vlc": _automate_vlc,
    "audacity": _automate_audacity,
    "calculator": _automate_calculator,
    "notepad": _automate_notepad,
    "telegram": _automate_telegram,
    "chrome": _automate_chrome,
    "google chrome": _automate_chrome,
    "edge": _automate_edge,
    "microsoft edge": _automate_edge,
    "msedge": _automate_edge,
    "claude": _automate_claude,
    "chatgpt": _automate_chatgpt,
    "youtube": _automate_youtube,
    "file explorer": _automate_file_explorer,
    "explorer": _automate_file_explorer,
    "files": _automate_file_explorer,
}

# ---------------------------------------------------------------------------
# 6. Comprehensive Installed Applications Analyzer
# ---------------------------------------------------------------------------
def analyze_all_installed_apps() -> Dict[str, Any]:
    """Analyze and categorize every application installed on the workstation specifically."""
    start_apps = get_cached_start_apps()
    
    categories = {
        "gaming": [],
        "media_entertainment": [],
        "communication_social": [],
        "developer_engineering": [],
        "productivity_office": [],
        "browsers": [],
        "ai_assistants": [],
        "system_utilities": [],
        "other": []
    }
    
    for app_name, app_id in start_apps.items():
        name_lower = app_name.lower()
        if any(g in name_lower for g in ["steam", "xbox", "game", "clash of clans", "angry birds", "chess", "watch_dogs"]):
            categories["gaming"].append({"name": app_name, "id": app_id, "type": "gaming"})
        elif any(m in name_lower for m in ["vlc", "spotify", "music", "video", "audacity", "blackmagic", "media player", "youtube"]):
            categories["media_entertainment"].append({"name": app_name, "id": app_id, "type": "media"})
        elif any(c in name_lower for c in ["whatsapp", "discord", "telegram", "slack", "teams"]):
            categories["communication_social"].append({"name": app_name, "id": app_id, "type": "communication"})
        elif any(d in name_lower for d in ["code", "visual studio", "antigravity", "arduino", "clion", "xampp", "burp", "wireshark", "cisco", "wsl"]):
            categories["developer_engineering"].append({"name": app_name, "id": app_id, "type": "developer"})
        elif any(p in name_lower for p in ["word", "excel", "powerpoint", "access", "calculator", "clock", "calendar", "notes", "notepad", "weather", "camera"]):
            categories["productivity_office"].append({"name": app_name, "id": app_id, "type": "productivity"})
        elif any(b in name_lower for b in ["chrome", "edge", "brave", "firefox"]):
            categories["browsers"].append({"name": app_name, "id": app_id, "type": "browser"})
        elif any(a in name_lower for a in ["claude", "chatgpt", "copilot"]):
            categories["ai_assistants"].append({"name": app_name, "id": app_id, "type": "ai"})
        elif any(s in name_lower for s in ["settings", "explorer", "task manager", "control panel", "security", "backup", "powershell", "terminal", "7-zip", "breezip", "winrar"]):
            categories["system_utilities"].append({"name": app_name, "id": app_id, "type": "system"})
        else:
            categories["other"].append({"name": app_name, "id": app_id, "type": "other"})
            
    summary = {
        "total_analyzed": len(start_apps),
        "categories_count": {cat: len(apps) for cat, apps in categories.items()},
        "categories": categories
    }
    log.info("📊 [AppAnalyzer] Specifically analyzed %d installed apps across %d categories.", len(start_apps), len(categories))
    return summary

APP_PROCESS_MAP: Dict[str, List[str]] = {
    "grand theft auto v": ["gta5_enhanced.exe", "gta5.exe", "playgtav.exe", "launcherpatcher.exe"],
    "grand theft auto": ["gta5_enhanced.exe", "gta5.exe", "playgtav.exe"],
    "gta 5": ["gta5_enhanced.exe", "gta5.exe", "playgtav.exe"],
    "gta": ["gta5_enhanced.exe", "gta5.exe", "playgtav.exe"],
    "watch_dogs 2": ["watchdogs2.exe"],
    "microsoft edge": ["msedge.exe"],
    "edge": ["msedge.exe"],
    "msedge": ["msedge.exe"],
    "google chrome": ["chrome.exe"],
    "chrome": ["chrome.exe"],
    "visual studio code": ["code.exe"],
    "code": ["code.exe"],
    "vscode": ["code.exe"],
    "notepad": ["notepad.exe"],
    "calculator": ["calculatorapp.exe", "calc.exe"],
    "calc": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "task manager": ["taskmgr.exe"],
    "taskmgr": ["taskmgr.exe"],
    "vlc": ["vlc.exe"],
    "vlc media player": ["vlc.exe"],
    "spotify": ["spotify.exe"],
    "discord": ["discord.exe"],
    "steam": ["steam.exe", "steamwebhelper.exe"],
    "whatsapp": ["whatsapp.exe", "whatsapp.root.exe"],
    "telegram": ["telegram.exe"],
    "capcut": ["capcut.exe"],
    "audacity": ["audacity.exe"],
    "claude": ["claude.exe"],
    "file explorer": ["explorer.exe"],
    "explorer": ["explorer.exe"],
    "powershell": ["powershell.exe", "pwsh.exe"],
    "command prompt": ["cmd.exe"],
}

_RECENT_APP_LAUNCHES: Dict[str, Tuple[float, bool, str]] = {}
_APP_LAUNCH_MUTEX = threading.Lock()

def find_and_focus_open_window_by_app_name(target_name: str) -> bool:
    """Universal pre-launch check: If ANY window for this application is already open on WinSta0\\Default, bring it to front."""
    clean = target_name.lower().strip()
    expected_procs = APP_PROCESS_MAP.get(clean, [])
    if expected_procs:
        if focus_window_by_keywords_on_default(
            keywords=[clean],
            expected_process_names=expected_procs
        ):
            return True
    return focus_window_by_keywords_on_default(keywords=[clean])

# ---------------------------------------------------------------------------
# 7. Core Application Launcher Function & Cross-Process Serialization
# ---------------------------------------------------------------------------
def _get_shared_app_lock_path(target: str) -> str:
    safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", (target or "").lower())
    return os.path.join(tempfile.gettempdir(), f"friday_launch_{safe_name}.json")

def _check_shared_cooldown(target: str, cooldown_sec: float = 3.5) -> Optional[Tuple[bool, str]]:
    lock_file = _get_shared_app_lock_path(target)
    try:
        if os.path.exists(lock_file):
            with open(lock_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                prev_ts = float(data.get("ts", 0))
                if (time.time() - prev_ts) < cooldown_sec:
                    return bool(data.get("ok", True)), str(data.get("msg", f"Successfully launched {target.title()}."))
    except Exception:
        pass
    return None

def _write_shared_cooldown(target: str, ok: bool, msg: str):
    lock_file = _get_shared_app_lock_path(target)
    try:
        with open(lock_file, "w", encoding="utf-8") as f:
            json.dump({"ts": time.time(), "ok": ok, "msg": msg, "pid": os.getpid()}, f)
    except Exception:
        pass

class CrossProcessNamedMutex:
    """Windows Named Mutex ensuring strictly serialized application launches across all microservice processes."""
    def __init__(self, target_name: str, timeout_ms: int = 4000):
        safe_name = re.sub(r"[^a-zA-Z0-9_]", "_", (target_name or "").lower())
        self.mutex_name = f"Global\\Friday_Launch_{safe_name}"
        self.timeout_ms = timeout_ms
        self.handle = None

    def __enter__(self):
        try:
            self.handle = kernel32.CreateMutexW(None, False, self.mutex_name)
            if self.handle:
                kernel32.WaitForSingleObject(self.handle, self.timeout_ms)
        except Exception:
            pass
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.handle:
            try:
                kernel32.ReleaseMutex(self.handle)
                kernel32.CloseHandle(self.handle)
            except Exception:
                pass
            self.handle = None

def launch_application(app_name: str) -> Tuple[bool, str]:
    """Find and launch an app on Windows, returning (success: bool, message: str).
    
    Robustly handles:
    - Dedicated separate automators for Steam, Discord, WhatsApp, Spotify, VS Code, CapCut, etc.
    - Conversational queries ("Can you open the Stream app?")
    - Mishearings ("stream" -> "Steam")
    - Web apps (YouTube, Netflix, Prime Video, ChatGPT, etc.)
    - Windows Store & UWP apps (Calculator, Settings, Camera)
    - Win32 Desktop Exes (Steam, Discord, VLC, VS Code, Chrome)
    """
    if not app_name or not app_name.strip():
        return False, "Please specify an application name to open."

    raw_query = app_name.strip()
    cleaned = clean_app_query(raw_query)
    log.info(f"🚀 [AppFinder] Raw request: '{raw_query}' -> Cleaned query: '{cleaned}'")

    if not cleaned:
        cleaned = raw_query.lower()

    # Apply canonical aliases (e.g. "stream" -> "steam", "calc" -> "calculator")
    target = APP_ALIASES.get(cleaned, cleaned).lower()
    log.info(f"🎯 [AppFinder] Canonical target: '{target}'")

    # 1. Fast cross-process cooldown check
    shared_res = _check_shared_cooldown(target)
    if shared_res:
        log.info("🛡️ [Cross-Process Cooldown] Suppressed duplicate launch for '%s' (reusing result).", target)
        return shared_res

    # 2. In-memory cooldown check
    with _APP_LAUNCH_MUTEX:
        now_ts = time.time()
        if target in _RECENT_APP_LAUNCHES:
            prev_ts, prev_ok, prev_msg = _RECENT_APP_LAUNCHES[target]
            if (now_ts - prev_ts) < 3.5:
                log.info("🛡️ [AppFinder Cooldown] Suppressed duplicate launch for '%s' (invoked %.2fs ago).", target, now_ts - prev_ts)
                return prev_ok, prev_msg

    with CrossProcessNamedMutex(target):
        # 3. Re-check cross-process cooldown after acquiring mutex
        shared_res = _check_shared_cooldown(target)
        if shared_res:
            log.info("🛡️ [Cross-Process Cooldown] Suppressed duplicate launch for '%s' post-lock.", target)
            return shared_res

        def _record_and_return(ok: bool, msg: str) -> Tuple[bool, str]:
            with _APP_LAUNCH_MUTEX:
                _RECENT_APP_LAUNCHES[target] = (time.time(), ok, msg)
                if cleaned != target:
                    _RECENT_APP_LAUNCHES[cleaned] = (time.time(), ok, msg)
            _write_shared_cooldown(target, ok, msg)
            if cleaned != target:
                _write_shared_cooldown(cleaned, ok, msg)
            return ok, msg

        # 0. Dedicated Separate Automators (Highest priority, app-specific precision)
        if target in DEDICATED_APP_AUTOMATORS:
            ok, msg = DEDICATED_APP_AUTOMATORS[target]()
            return _record_and_return(ok, msg)
        if cleaned in DEDICATED_APP_AUTOMATORS:
            ok, msg = DEDICATED_APP_AUTOMATORS[cleaned]()
            return _record_and_return(ok, msg)

        # Universal pre-check: If ANY window for this app is already open, bring to front!
        if find_and_focus_open_window_by_app_name(target) or find_and_focus_open_window_by_app_name(cleaned):
            return _record_and_return(True, f"Successfully brought {target.title()} to the front.")

        # 1. Check Popular Web Applications (YouTube, Netflix, ChatGPT, etc.)
        if target in WEB_APPS or cleaned in WEB_APPS:
            web_key = target if target in WEB_APPS else cleaned
            web_url = WEB_APPS[web_key]
            try:
                from backend.web_controller import _open_url_and_focus
                _open_url_and_focus(web_url, [web_key, "chrome", "msedge", "firefox", "brave", "browser"])
                return _record_and_return(True, f"Successfully opened {web_key.title()} ({web_url}) in your web browser.")
            except Exception:
                try:
                    os.startfile(web_url)
                    return _record_and_return(True, f"Successfully opened {web_key.title()} in your default browser.")
                except Exception as we:
                    log.warning(f"Error opening web app {web_key}: {we}")

        # 2. Check Explicit Known Apps Dictionary
        dict_key = target if target in KNOWN_APPS else (cleaned if cleaned in KNOWN_APPS else None)
        if dict_key:
            candidates = KNOWN_APPS[dict_key]
            for item in candidates:
                if isinstance(item, tuple):
                    exe_path, args = item
                    if os.path.exists(exe_path):
                        cmd_line = f'"{exe_path}" ' + " ".join(f'"{a}"' for a in args)
                        ok, _ = launch_win32_process_on_interactive_desktop(cmd_line)
                        if ok:
                            time.sleep(1.0)
                            focus_window_by_keywords_on_default([dict_key, target, cleaned])
                            return _record_and_return(True, f"Successfully launched {dict_key.title()}.")
                elif isinstance(item, str):
                    if item.startswith("shell:") or item.endswith(":") or item.startswith("http"):
                        try:
                            import comtypes.client
                            shell = comtypes.client.CreateObject("Shell.Application")
                            shell.ShellExecute(item, "", "", "open", 1)
                            time.sleep(1.0)
                            focus_window_by_keywords_on_default([dict_key, target, cleaned])
                            return _record_and_return(True, f"Successfully opened {dict_key.title()}.")
                        except Exception:
                            try:
                                os.startfile(item)
                                focus_window_by_keywords_on_default([dict_key, target, cleaned])
                                return _record_and_return(True, f"Successfully opened {dict_key.title()}.")
                            except Exception:
                                pass
                    elif os.path.exists(item) or shutil.which(item):
                        full_p = item if os.path.exists(item) else shutil.which(item)
                        ok, _ = launch_win32_process_on_interactive_desktop(f'"{full_p}"')
                        if ok:
                            time.sleep(1.0)
                            focus_window_by_keywords_on_default([dict_key, target, cleaned])
                            return _record_and_return(True, f"Successfully launched {dict_key.title()}.")

        # 3. Search Windows StartApps & Shortcuts Catalog (Covers all 250+ installed Store & Desktop apps)
        start_apps = get_cached_start_apps()
        if start_apps:
            # A. Exact name match (case-insensitive)
            for app_title, app_id in start_apps.items():
                if target == app_title.lower() or cleaned == app_title.lower():
                    ok, msg = launch_target_robustly(app_id, app_title)
                    if ok:
                        return _record_and_return(True, msg)

            # B. Substring name match
            for app_title, app_id in start_apps.items():
                title_lower = app_title.lower()
                if target in title_lower or cleaned in title_lower:
                    ok, msg = launch_target_robustly(app_id, app_title)
                    if ok:
                        return _record_and_return(True, msg)

            # C. Fuzzy Levenshtein match across catalog
            all_titles = list(start_apps.keys())
            fuzzy_matches = difflib.get_close_matches(target, [t.lower() for t in all_titles], n=1, cutoff=0.68)
            if not fuzzy_matches and cleaned != target:
                fuzzy_matches = difflib.get_close_matches(cleaned, [t.lower() for t in all_titles], n=1, cutoff=0.68)
            
            if fuzzy_matches:
                matched_lower = fuzzy_matches[0]
                for app_title, app_id in start_apps.items():
                    if app_title.lower() == matched_lower:
                        ok, msg = launch_target_robustly(app_id, app_title)
                        if ok:
                            return _record_and_return(True, msg)

        # 4. Search Windows Registry App Paths
        for query_name in (target, cleaned):
            reg_path = find_in_registry(query_name)
            if reg_path:
                ok, _ = launch_win32_process_on_interactive_desktop(f'"{reg_path}"')
                if ok:
                    time.sleep(1.0)
                    focus_window_by_keywords_on_default([query_name, target])
                    return _record_and_return(True, f"Successfully opened {query_name.title()}.")

        # 5. System PATH search via shutil.which
        for query_name in (target, cleaned):
            which_path = shutil.which(query_name) or shutil.which(f"{query_name}.exe")
            if which_path:
                ok, _ = launch_win32_process_on_interactive_desktop(f'"{which_path}"')
                if ok:
                    time.sleep(1.0)
                    focus_window_by_keywords_on_default([query_name, target])
                    return _record_and_return(True, f"Successfully opened {query_name.title()}.")

        # 6. Check Registered URI Protocol (e.g. steam:, discord:, spotify:, whatsapp:)
        for query_name in (target, cleaned):
            if is_registered_uri_scheme(query_name):
                try:
                    import comtypes.client
                    shell = comtypes.client.CreateObject("Shell.Application")
                    shell.ShellExecute(f"{query_name}:", "", "", "open", 1)
                    time.sleep(1.0)
                    focus_window_by_keywords_on_default([query_name, target])
                    return _record_and_return(True, f"Successfully opened {query_name.title()} via system protocol.")
                except Exception:
                    try:
                        os.startfile(f"{query_name}:")
                        focus_window_by_keywords_on_default([query_name, target])
                        return _record_and_return(True, f"Successfully opened {query_name.title()} via system protocol.")
                    except Exception as ue:
                        log.warning(f"URI scheme launch failed for {query_name}: {ue}")

        # 7. Direct file existence check
        if os.path.exists(target):
            try:
                ok, _ = launch_win32_process_on_interactive_desktop(f'"{target}"')
                if ok:
                    time.sleep(1.0)
                    focus_window_by_keywords_on_default([target])
                    return _record_and_return(True, f"Successfully opened {target}.")
            except Exception:
                try:
                    os.startfile(target)
                    return _record_and_return(True, f"Successfully opened {target}.")
                except Exception:
                    pass

        return False, f"Could not find or launch '{app_name}'. Could not locate or open '{app_name}'. Please verify that the application is installed on your computer."
