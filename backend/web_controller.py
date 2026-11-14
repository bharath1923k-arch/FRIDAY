"""Automated Web Actions Controller for Friday."""
import webbrowser
import urllib.parse
import os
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


def _open_url_and_focus(url: str, app_keywords: list = None):
    """Open URL in default or specified browser and force foreground focus."""
    kws = app_keywords or ["msedge", "edge", "chrome", "firefox", "brave", "google", "browser"]
    try:
        if hasattr(os, "startfile"):
            os.startfile(url)
        else:
            webbrowser.open_new_tab(url)
    except Exception as e:
        log.warning(f"Error launching URL {url} with os.startfile: {e}")
        webbrowser.open_new_tab(url)

    focus_window_by_keywords(kws)


def close_tab(browser: str = None) -> str:
    """Close the active tab in Microsoft Edge, Google Chrome, or active browser via Ctrl+W."""
    kws = _resolve_browser_keywords(browser)
    target_name = browser.title() if browser else "Browser"
    try:
        # 1. Bring browser window to front synchronously
        focus_window_by_keywords(kws, sync=True)
        import time
        time.sleep(0.15)
        # 2. Emulate Ctrl+W hotkey
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.hotkey("ctrl", "w")
        log.info("Closed active tab via Ctrl+W in %s", target_name)
        return f"Closed active tab in {target_name}."
    except Exception as e:
        log.warning("Error closing tab in %s: %s", target_name, e)
        return f"Attempted to close active tab in {target_name}: {e}"


def reopen_closed_tab(browser: str = None) -> str:
    """Reopen the last closed tab in Edge or Chrome via Ctrl+Shift+T."""
    kws = _resolve_browser_keywords(browser)
    target_name = browser.title() if browser else "Browser"
    try:
        focus_window_by_keywords(kws, sync=True)
        import time
        time.sleep(0.15)
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.hotkey("ctrl", "shift", "t")
        log.info("Reopened closed tab via Ctrl+Shift+T in %s", target_name)
        return f"Reopened last closed tab in {target_name}."
    except Exception as e:
        log.warning("Error reopening tab in %s: %s", target_name, e)
        return f"Attempted to reopen closed tab in {target_name}: {e}"


def switch_tab(direction: str = "next", browser: str = None) -> str:
    """Switch to next or previous tab in Edge or Chrome."""
    kws = _resolve_browser_keywords(browser)
    target_name = browser.title() if browser else "Browser"
    is_prev = (direction or "").strip().lower() in ("prev", "previous", "back")
    try:
        focus_window_by_keywords(kws, sync=True)
        import time
        time.sleep(0.15)
        import pyautogui
        pyautogui.FAILSAFE = False
        if is_prev:
            pyautogui.hotkey("ctrl", "shift", "tab")
            action_desc = "previous tab"
        else:
            pyautogui.hotkey("ctrl", "tab")
            action_desc = "next tab"
        log.info("Switched to %s in %s", action_desc, target_name)
        return f"Switched to {action_desc} in {target_name}."
    except Exception as e:
        log.warning("Error switching tab: %s", e)
        return f"Attempted to switch tab: {e}"


def open_new_tab(url: str = "https://www.google.com", browser: str = None, use_hotkey: bool = True) -> str:
    """Open a new tab in Edge, Chrome, or active browser with direct Ctrl+T hotkey emulation."""
    target = (url or "https://www.google.com").strip()
    kws = _resolve_browser_keywords(browser)
    target_name = browser.title() if browser else "browser"

    # If the user requested a default/blank/google tab and browser is active, hotkey Ctrl+T is fastest
    is_default_target = target in ("https://www.google.com", "http://www.google.com", "about:blank", "")
    
    if use_hotkey and is_default_target:
        try:
            focus_window_by_keywords(kws, sync=True)
            import time
            time.sleep(0.15)
            import pyautogui
            pyautogui.FAILSAFE = False
            pyautogui.hotkey("ctrl", "t")
            log.info("Opened new tab via Ctrl+T in %s", target_name)
            return f"Opened new tab in {target_name}."
        except Exception as e:
            log.warning("Hotkey Ctrl+T failed (%s); falling back to URL launch", e)

    # Standard URL navigation
    if not (target.startswith("http://") or target.startswith("https://")):
        target = "https://" + target
    _open_url_and_focus(target, kws)
    return f"Opened new tab ({target}) in {target_name}."


def open_google_search(query: str = "", browser: str = None) -> str:
    """Open Google Search or new tab in default or specified browser."""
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
    _open_url_and_focus(url, kws)
    return msg


def open_youtube_search(query: str = "") -> str:
    """Open YouTube search results or YouTube home in default browser."""
    clean_q = (query or "").strip()
    if clean_q:
        encoded = urllib.parse.quote(clean_q)
        url = f"https://www.youtube.com/results?search_query={encoded}"
        msg = f"Opened YouTube search for '{clean_q}'"
    else:
        url = "https://www.youtube.com"
        msg = "Opened YouTube in browser."
    _open_url_and_focus(url, ["youtube", "chrome", "msedge", "firefox", "brave", "browser"])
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
