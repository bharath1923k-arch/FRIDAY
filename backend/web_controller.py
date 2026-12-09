"""Automated Web Actions Controller for Friday."""
import webbrowser
import urllib.parse
import os
import time
import logging
from backend.system_service import focus_window_by_keywords

log = logging.getLogger("web-controller")


def _resolve_browser_keywords(browser: str = None) -> list:
    """Map user browser preference to window title / process keywords."""
    b = (browser or "").strip().lower()
    if any(k in b for k in ["edge", "msedge", "microsoft edge"]):
        return ["msedge", "edge", "microsoft edge"]
    elif any(k in b for k in ["chrome", "google chrome"]):
        return ["chrome", "google chrome"]
    elif "firefox" in b:
        return ["firefox", "mozilla firefox"]
    elif "brave" in b:
        return ["brave"]
    return ["msedge", "edge", "chrome", "firefox", "brave", "browser"]


def _get_browser_executable(browser: str = None):
    """Find the absolute path to the requested or default browser executable."""
    b = (browser or "").strip().lower()

    # 1. Chrome paths
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]

    # 2. Edge paths
    edge_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
    ]

    # 3. Brave paths
    brave_paths = [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"),
    ]

    # 4. Firefox paths
    firefox_paths = [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
    ]

    if any(k in b for k in ["edge", "msedge"]):
        candidates = edge_paths + chrome_paths
    elif any(k in b for k in ["chrome", "google"]):
        candidates = chrome_paths + edge_paths
    elif "brave" in b:
        candidates = brave_paths + chrome_paths
    elif "firefox" in b:
        candidates = firefox_paths + chrome_paths
    else:
        # Default: Chrome first (primary Windows default), then Edge
        candidates = chrome_paths + edge_paths + brave_paths + firefox_paths

    for p in candidates:
        if p and os.path.exists(p):
            return p
    return None


def _launch_url_in_browser(url: str, browser: str = None) -> bool:
    """Launch URL directly via the native browser executable or Windows Shell.
    When a browser like Chrome is already running, invoking chrome.exe <url> natively
    opens a new tab in the active window without keystroke emulation or clipboard mutation.
    """
    exe = _get_browser_executable(browser)
    if exe and os.path.exists(exe):
        try:
            import subprocess
            subprocess.Popen([exe, url], shell=False)
            log.info("Launched URL via native browser exe (%s): %s", exe, url)
            return True
        except Exception as e:
            log.warning("Failed launching %s with %s: %s", url, exe, e)

    try:
        if hasattr(os, "startfile"):
            os.startfile(url)
            log.info("Launched URL via os.startfile: %s", url)
            return True
        else:
            return webbrowser.open_new_tab(url)
    except Exception as e:
        log.warning("Failed launching %s with os.startfile: %s", url, e)
        try:
            return webbrowser.open_new_tab(url)
        except Exception:
            return False


def _attach_desktop():
    """Ensure background thread attaches to active input desktop."""
    if os.name == "nt":
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hDesk = user32.OpenInputDesktop(0, False, 0x01FF)
            if hDesk:
                user32.SetThreadDesktop(hDesk)
                user32.CloseDesktop(hDesk)
        except Exception:
            pass


def navigate_active_tab(url: str, browser: str = None) -> str:
    """Navigate the currently active tab in Chrome, Edge, or default browser via Ctrl+L without creating a new tab.
    Guards against navigating away from the Friday AI UI tab.
    """
    _attach_desktop()
    target = (url or "https://www.google.com").strip()
    if target and not (target.startswith("http://") or target.startswith("https://") or target.startswith("about:")):
        target = "https://" + target

    # Critical Guard: NEVER navigate away from Friday UI!
    if is_active_window_friday_ui():
        log.info("Friday UI is active tab; opening new tab instead of navigating active tab.")
        return open_new_tab(url=target, browser=browser)

    kws = _resolve_browser_keywords(browser)
    target_name = browser.title() if browser else "Browser"

    focused = focus_window_by_keywords(kws, sync=True)
    if focused and not is_active_window_friday_ui():
        import time
        import ctypes
        import pyperclip
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        VK_CONTROL = 0x11
        VK_L = 0x4C
        VK_V = 0x56
        VK_RETURN = 0x0D
        KEYEVENTF_KEYUP = 0x0002

        fore_hwnd = user32.GetForegroundWindow()
        target_thread = user32.GetWindowThreadProcessId(fore_hwnd, None)
        curr_thread = kernel32.GetCurrentThreadId()
        attached = False
        if target_thread and curr_thread and target_thread != curr_thread:
            attached = bool(user32.AttachThreadInput(curr_thread, target_thread, True))

        try:
            time.sleep(0.12)
            # Select address bar in current tab via Ctrl+L
            user32.keybd_event(VK_CONTROL, 0, 0, 0)
            user32.keybd_event(VK_L, 0, 0, 0)
            time.sleep(0.04)
            user32.keybd_event(VK_L, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)

            time.sleep(0.10)
            try:
                pyperclip.copy(target)
                user32.keybd_event(VK_CONTROL, 0, 0, 0)
                user32.keybd_event(VK_V, 0, 0, 0)
                time.sleep(0.04)
                user32.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
                user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
                time.sleep(0.04)
                user32.keybd_event(VK_RETURN, 0, 0, 0)
                time.sleep(0.04)
                user32.keybd_event(VK_RETURN, 0, KEYEVENTF_KEYUP, 0)
            except Exception as e_clip:
                log.warning("Clipboard navigation fallback: %s", e_clip)
                import pyautogui
                pyautogui.write(target, interval=0.005)
                pyautogui.press("enter")

            log.info("Navigated active tab to %s in %s via Ctrl+L", target, target_name)
            return f"Navigated active tab to {target} in {target_name}."
        finally:
            if attached:
                user32.AttachThreadInput(curr_thread, target_thread, False)

    # Fallback to direct launch
    return open_new_tab(url=target, browser=browser)


def _resolve_browser_process_names(browser: str = None) -> list:
    """Map browser name to process executable names."""
    b = (browser or "").strip().lower()
    if any(k in b for k in ["edge", "msedge"]):
        return ["msedge.exe"]
    elif any(k in b for k in ["chrome", "google"]):
        return ["chrome.exe"]
    elif "firefox" in b:
        return ["firefox.exe"]
    elif "brave" in b:
        return ["brave.exe"]
    return ["chrome.exe", "msedge.exe", "brave.exe", "firefox.exe"]


def force_focus_browser_window(browser: str = None, allow_friday_tab: bool = True) -> bool:
    """Bring the user's browser window to the absolute foreground using Win32 API.
    Handles multiple browser windows / profiles (e.g. bharathg1927 vs secondary profile)
    intelligently:
      - If foreground window is already an active browser window, keeps it unless caller
        explicitly requested another browser.
      - If user provided a profile/title hint (e.g. 'bharathg1927'), prioritizes that window.
      - Never excludes the primary browser window just because Friday UI is open in one tab.
    """
    _attach_desktop()
    if os.name != "nt":
        return False
    import ctypes
    import psutil
    user32 = ctypes.windll.user32
    target_procs = _resolve_browser_process_names(browser)
    b_hint = (browser or "").strip().lower()

    fore_hwnd = user32.GetForegroundWindow()
    fore_pname = ""
    fore_title = ""
    if fore_hwnd and user32.IsWindowVisible(fore_hwnd):
        try:
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(fore_hwnd, ctypes.byref(pid))
            fore_pname = psutil.Process(pid.value).name().lower()
            l = user32.GetWindowTextLengthW(fore_hwnd)
            b = ctypes.create_unicode_buffer(l + 1)
            user32.GetWindowTextW(fore_hwnd, b, l + 1)
            fore_title = b.value.lower()
        except Exception:
            pass

    want_other = any(k in b_hint for k in ["another", "other", "second", "different"])

    # If the user is ALREADY inside a browser window and did NOT ask for 'another' browser:
    if fore_pname in target_procs and not want_other:
        hint_conflict = False
        if b_hint and not any(k in b_hint for k in ["chrome", "edge", "firefox", "brave", "browser"]):
            if b_hint not in fore_title:
                hint_conflict = True
        if not hint_conflict:
            return True

    candidates = []

    def enum_cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                pname = psutil.Process(pid.value).name().lower()
                if pname in target_procs:
                    length = user32.GetWindowTextLengthW(hwnd)
                    buff = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buff, length + 1)
                    title = buff.value.lower()

                    score = 10
                    # Foreground window bonus
                    if hwnd == fore_hwnd:
                        if want_other:
                            score -= 50
                        else:
                            score += 40

                    # User hint matching (e.g. 'bharath', 'bharathg1927', 'chatgpt')
                    if b_hint and b_hint in title:
                        score += 60
                    elif "bharath" in title or "bharathg1927" in title:
                        score += 30

                    # Active content bonus vs empty new tab
                    if "new tab" not in title:
                        score += 15
                    else:
                        score -= 10

                    # Friday tab handling
                    is_friday = any(f in title for f in ["spider-suit", "127.0.0.1:8000", "localhost:8000"])
                    if is_friday:
                        if allow_friday_tab:
                            score += 10
                        else:
                            score -= 20

                    candidates.append((score, hwnd, buff.value))
            except Exception:
                pass
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(enum_cb), 0)

    # Fallback to iconic/minimized windows if no visible candidate matched
    if not candidates:
        def enum_iconic_cb(hwnd, lparam):
            if user32.IsWindowVisible(hwnd):
                pid = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                try:
                    pname = psutil.Process(pid.value).name().lower()
                    if pname in target_procs:
                        length = user32.GetWindowTextLengthW(hwnd)
                        buff = ctypes.create_unicode_buffer(length + 1)
                        user32.GetWindowTextW(hwnd, buff, length + 1)
                        candidates.append((5, hwnd, buff.value))
                except Exception:
                    pass
            return True
        user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(enum_iconic_cb), 0)

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        target_hwnd = candidates[0][1]
        try:
            user32.AllowSetForegroundWindow(-1)
            user32.SystemParametersInfoW(0x2001, 0, 0, 0x0002)
        except Exception:
            pass
        SW_RESTORE = 9
        SW_SHOW = 5
        if user32.IsIconic(target_hwnd):
            user32.ShowWindow(target_hwnd, SW_RESTORE)
        else:
            user32.ShowWindow(target_hwnd, SW_SHOW)

        fore_hwnd = user32.GetForegroundWindow()
        if fore_hwnd != target_hwnd:
            fore_thread = user32.GetWindowThreadProcessId(fore_hwnd, None)
            target_thread = user32.GetWindowThreadProcessId(target_hwnd, None)
            VK_MENU = 0x12
            user32.keybd_event(VK_MENU, 0, 0, 0)
            user32.keybd_event(VK_MENU, 0, 2, 0)
            user32.AttachThreadInput(fore_thread, target_thread, True)
            user32.BringWindowToTop(target_hwnd)
            user32.SetForegroundWindow(target_hwnd)
            user32.AttachThreadInput(fore_thread, target_thread, False)
        return True
    return False


def is_active_window_friday_ui() -> bool:
    """Check if the foreground window or focused tab is currently the Friday AI UI."""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        fore = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(fore)
        buff = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(fore, buff, length + 1)
        title = buff.value.lower()
        return any(f in title for f in ["spider-suit", "127.0.0.1:8000", "localhost:8000", "friday ai"])
    except Exception:
        return False


def _open_url_and_focus(url: str, app_keywords: list = None, force_new_tab: bool = False):
    """Open URL in default or specified browser and force foreground focus.
    If Friday UI is active or force_new_tab is True, creates a new tab so Friday UI remains intact.
    If the active tab is already a normal webpage/YouTube and force_new_tab is False, reuses active tab via Ctrl+L.
    """
    if force_new_tab or is_active_window_friday_ui():
        return open_new_tab(url=url, browser=None)

    kws = app_keywords or ["msedge", "edge", "chrome", "firefox", "brave", "google", "browser"]
    has_browser = focus_window_by_keywords(kws, sync=True)
    if has_browser and not is_active_window_friday_ui():
        return navigate_active_tab(url=url, browser=None)

    return open_new_tab(url=url, browser=None)


def close_tab(browser: str = None) -> str:
    """Close the active tab in Microsoft Edge, Google Chrome, or active browser via Ctrl+W.
    Guards against closing the Friday AI UI tab.
    """
    if is_active_window_friday_ui():
        log.warning("Blocked attempt to close tab while Friday AI UI is active tab.")
        return "Protected Friday AI UI tab from being closed."

    _attach_desktop()
    target_name = browser.title() if browser else "Browser"
    kws = _resolve_browser_keywords(browser)
    focus_window_by_keywords(kws, sync=True)
    try:
        force_focus_browser_window(browser=browser, allow_friday_tab=False)
        import time
        time.sleep(0.12)
        import pyautogui
        pyautogui.hotkey("ctrl", "w")
    except Exception:
        pass
    try:
        import ctypes
        user32 = ctypes.windll.user32
        VK_CONTROL = 0x11
        VK_W = 0x57
        KEYEVENTF_KEYUP = 0x0002
        user32.keybd_event(VK_CONTROL, 0, 0, 0)
        user32.keybd_event(VK_W, 0, 0, 0)
        time.sleep(0.04)
        user32.keybd_event(VK_W, 0, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
    except Exception:
        pass
    log.info("Closed active tab via Ctrl+W in %s", target_name)
    return f"Closed active tab in {target_name}."


def reopen_closed_tab(browser: str = None) -> str:
    """Reopen the last closed tab in Edge or Chrome via Ctrl+Shift+T."""
    _attach_desktop()
    target_name = browser.title() if browser else "Browser"
    kws = _resolve_browser_keywords(browser)
    focus_window_by_keywords(kws, sync=True)
    try:
        force_focus_browser_window(browser=browser, allow_friday_tab=True)
        import time
        time.sleep(0.12)
        import pyautogui
        pyautogui.hotkey("ctrl", "shift", "t")
    except Exception:
        pass
    try:
        import ctypes
        user32 = ctypes.windll.user32
        VK_CONTROL = 0x11
        VK_SHIFT = 0x10
        VK_T = 0x54
        KEYEVENTF_KEYUP = 0x0002
        user32.keybd_event(VK_CONTROL, 0, 0, 0)
        user32.keybd_event(VK_SHIFT, 0, 0, 0)
        user32.keybd_event(VK_T, 0, 0, 0)
        time.sleep(0.04)
        user32.keybd_event(VK_T, 0, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(VK_SHIFT, 0, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
    except Exception:
        pass
    log.info("Reopened closed tab via Ctrl+Shift+T in %s", target_name)
    return f"Reopened last closed tab in {target_name}."


def switch_tab(direction: str = "next", browser: str = None) -> str:
    """Switch to next, previous, or specific tab (1-9) in Edge or Chrome."""
    _attach_desktop()
    target_name = browser.title() if browser else "Browser"
    clean_dir = (direction or "").strip().lower()
    is_prev = clean_dir in ("prev", "previous", "back")
    kws = _resolve_browser_keywords(browser)
    focus_window_by_keywords(kws, sync=True)
    try:
        force_focus_browser_window(browser=browser, allow_friday_tab=True)
        import time
        time.sleep(0.12)
        import pyautogui
        if is_prev:
            pyautogui.hotkey("ctrl", "shift", "tab")
        else:
            pyautogui.hotkey("ctrl", "tab")
    except Exception:
        pass
    tab_digits = {
        "1": 1, "first": 1, "first tab": 1,
        "2": 2, "second": 2, "second tab": 2,
        "3": 3, "third": 3, "third tab": 3,
        "4": 4, "fourth": 4, "fourth tab": 4,
        "5": 5, "fifth": 5, "fifth tab": 5,
        "6": 6, "sixth": 6, "sixth tab": 6,
        "7": 7, "seventh": 7, "seventh tab": 7,
        "8": 8, "eighth": 8, "eighth tab": 8,
        "9": 9, "ninth": 9, "last": 9, "last tab": 9
    }
    tab_idx = tab_digits.get(clean_dir)
    try:
        import ctypes
        user32 = ctypes.windll.user32
        VK_CONTROL = 0x11
        VK_SHIFT = 0x10
        VK_TAB = 0x09
        KEYEVENTF_KEYUP = 0x0002
        if tab_idx is not None:
            user32.keybd_event(VK_CONTROL, 0, 0, 0)
            vk_key = 0x30 + tab_idx
            user32.keybd_event(vk_key, 0, 0, 0)
            time.sleep(0.04)
            user32.keybd_event(vk_key, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
            action_desc = f"tab {tab_idx}"
        elif is_prev:
            user32.keybd_event(VK_CONTROL, 0, 0, 0)
            user32.keybd_event(VK_SHIFT, 0, 0, 0)
            user32.keybd_event(VK_TAB, 0, 0, 0)
            time.sleep(0.04)
            user32.keybd_event(VK_TAB, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_SHIFT, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
            action_desc = "previous tab"
        else:
            user32.keybd_event(VK_CONTROL, 0, 0, 0)
            user32.keybd_event(VK_TAB, 0, 0, 0)
            time.sleep(0.04)
            user32.keybd_event(VK_TAB, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
            action_desc = "next tab"
        log.info("Switched to %s in %s", action_desc, target_name)
        return f"Switched to {action_desc} in {target_name}."
    except Exception as e:
        log.warning("Error switching tab: %s", e)
        return f"Attempted to switch tab: {e}"


def open_new_tab(url: str = "https://www.google.com", browser: str = None, use_hotkey: bool = True, **kwargs) -> str:
    """Open a new tab in Edge, Chrome, or active browser directly and reliably via native browser launcher."""
    _attach_desktop()
    target = (url or "https://www.google.com").strip()
    kws = _resolve_browser_keywords(browser)
    target_name = browser.title() if browser else "Browser"

    # Normalize protocol
    if target and not (target.startswith("http://") or target.startswith("https://") or target.startswith("about:")):
        target = "https://" + target

    is_default_target = target in ("https://www.google.com", "http://www.google.com", "about:blank", "")

    # 1. Bring active browser window to front
    focus_window_by_keywords(kws, sync=True)

    # If the user specifically wanted an empty / default new tab and browser is active
    if use_hotkey and is_default_target:
        try:
            import pyautogui
            pyautogui.hotkey("ctrl", "t")
        except Exception:
            pass
        try:
            import ctypes
            user32 = ctypes.windll.user32
            VK_CONTROL = 0x11
            VK_T = 0x54
            KEYEVENTF_KEYUP = 0x0002
            user32.keybd_event(VK_CONTROL, 0, 0, 0)
            user32.keybd_event(VK_T, 0, 0, 0)
            time.sleep(0.04)
            user32.keybd_event(VK_T, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
        except Exception:
            pass
        log.info("Opened blank new tab in %s via Ctrl+T", target_name)
        return f"Opened new tab in {target_name}."

    # Launch URL directly into browser process (opens new tab natively in running browser, 100% reliable)
    _launch_url_in_browser(target, browser=browser)
    time.sleep(0.25)
    log.info("Opened new tab (%s) in %s", target, target_name)
    return f"Opened new tab ({target}) in {target_name}."


def open_google_search(query: str = "", browser: str = None, force_new_tab: bool = False, new_tab: bool = False, **kwargs) -> str:
    """Open Google Search or navigate active tab in default or specified browser."""
    is_new = bool(force_new_tab or new_tab or kwargs.get("force_new", False))
    clean_q = (query or "").strip()
    kws = _resolve_browser_keywords(browser)
    target_name = browser.title() if browser else "browser"
    if clean_q:
        encoded = urllib.parse.quote(clean_q)
        url = f"https://www.google.com/search?q={encoded}"
        msg = f"Opened Google search for '{clean_q}' in {target_name}"
    else:
        url = "https://www.google.com"
        msg = f"Opened Google in {target_name}."

    if is_active_window_friday_ui():
        is_new = True

    _open_url_and_focus(url, kws, force_new_tab=is_new)
    return msg


def open_youtube_search(query: str = "", force_new_tab: bool = False, new_tab: bool = False, **kwargs) -> str:
    """Open YouTube search results or YouTube home in default browser.
    Reuses and navigates the active browser tab via Ctrl+L if already open on YouTube,
    or opens a new tab if Friday UI is active or new_tab is requested.
    """
    is_new = bool(force_new_tab or new_tab or kwargs.get("force_new", False))
    clean_q = (query or "").strip()
    if clean_q:
        encoded = urllib.parse.quote(clean_q)
        url = f"https://www.youtube.com/results?search_query={encoded}"
        msg = f"Opened YouTube search for '{clean_q}'"
    else:
        url = "https://www.youtube.com"
        msg = "Opened YouTube in browser."

    # If Friday UI is currently in the active foreground tab, ALWAYS open a new tab so Friday UI remains online
    if is_active_window_friday_ui():
        is_new = True

    _open_url_and_focus(url, ["youtube", "chrome", "msedge", "firefox", "brave", "browser"], force_new_tab=is_new)
    return msg


def open_github_repo(repo_name: str) -> str:
    """Open a GitHub repository or search on GitHub."""
    clean_repo = (repo_name or "").strip()
    if "/" in clean_repo:
        url = f"https://github.com/{clean_repo}"
    else:
        encoded = urllib.parse.quote(clean_repo)
        url = f"https://github.com/search?q={encoded}"
    _open_url_and_focus(url)
    return f"Opened GitHub for '{clean_repo}'"


def search_stack_overflow(query: str) -> str:
    """Search Stack Overflow for programming bugs and errors."""
    encoded = urllib.parse.quote((query or "").strip())
    url = f"https://stackoverflow.com/search?q={encoded}"
    _open_url_and_focus(url)
    return f"Opened Stack Overflow search for '{query}'"


def open_developer_docs(tech: str) -> str:
    """Open official developer documentation for python, fastapi, react, gemini, etc."""
    clean = (tech or "").strip().lower()
    docs = {
        "python": "https://docs.python.org/3/",
        "fastapi": "https://fastapi.tiangolo.com/",
        "react": "https://react.dev/",
        "gemini": "https://ai.google.dev/docs",
        "opencv": "https://docs.opencv.org/",
        "sqlite": "https://www.sqlite.org/docs.html"
    }
    target_url = docs.get(clean, f"https://devdocs.io/#q={urllib.parse.quote(clean)}")
    _open_url_and_focus(target_url)
    return f"Opened developer documentation for '{clean}'"


def read_web_page_summary(url: str) -> dict:
    """Fetch HTML page text via HTTP request and extract clean text summary."""
    clean_url = (url or "").strip()
    if not (clean_url.startswith("http://") or clean_url.startswith("https://")):
        clean_url = "https://" + clean_url
    try:
        import urllib.request
        import re
        req = urllib.request.Request(
            clean_url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FridayVoiceAssistant/3.0"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
            cleaned_text = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
            cleaned_text = re.sub(r'<[^>]+>', ' ', cleaned_text)
            lines = [line.strip() for line in cleaned_text.splitlines() if line.strip()]
            summary_text = " ".join(lines)[:1500]
            return {
                "success": True,
                "url": clean_url,
                "summary": summary_text or "No text content found on page."
            }
    except Exception as e:
        log.warning("Error fetching web page %s: %s", clean_url, e)
        return {"success": False, "url": clean_url, "error": str(e)}
