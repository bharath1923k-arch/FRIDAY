"""Autonomous Browser Automation & Web Action Agent for Friday Voice Assistant.

Uses Playwright headless Chromium for real-time web navigation, text extraction,
structured search parsing, and page screenshots.
"""
import os
import re
import time
import logging
import urllib.parse
from pathlib import Path
from typing import Dict, Any, List, Optional
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

log = logging.getLogger("live-dj.browser_agent")


def browser_navigate_and_read(url: str, extract_mode: str = "text") -> Dict[str, Any]:
    """Navigate to a URL using Playwright Chromium and extract clean page content.
    
    extract_mode: 'text', 'headings', or 'links'
    """
    clean_url = (url or "").strip()
    if not clean_url:
        return {"success": False, "error": "No URL provided."}
    if not (clean_url.startswith("http://") or clean_url.startswith("https://")):
        clean_url = "https://" + clean_url

    from backend.security_config import is_ssrf_dangerous_url
    is_ssrf, reason = is_ssrf_dangerous_url(clean_url)
    if is_ssrf:
        return {"success": False, "error": f"Navigation blocked: {reason}"}

    if not sync_playwright:
        return {"success": False, "error": "Playwright is not installed. Run 'pip install playwright' to use browser features."}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 FridayAssistant/3.0"
            )
            page.set_default_timeout(18000)
            page.goto(clean_url, wait_until="domcontentloaded")
            title = page.title()

            if extract_mode == "headings":
                headings = []
                for h in page.query_selector_all("h1, h2, h3"):
                    txt = (h.text_content() or "").strip()
                    if txt and len(txt) > 3:
                        headings.append(txt)
                browser.close()
                return {
                    "success": True,
                    "url": clean_url,
                    "title": title,
                    "headings": headings[:15],
                    "summary": f"Found {len(headings)} major headings on '{title}'."
                }

            elif extract_mode == "links":
                links = []
                for a in page.query_selector_all("a[href]"):
                    txt = (a.text_content() or "").strip()
                    href = a.get_attribute("href")
                    if txt and href and not href.startswith("#"):
                        links.append({"text": txt[:60], "href": href})
                browser.close()
                return {
                    "success": True,
                    "url": clean_url,
                    "title": title,
                    "links": links[:12],
                    "summary": f"Extracted {len(links)} primary navigation links."
                }

            else:
                # Default clean text extraction
                body_elem = page.query_selector("main") or page.query_selector("article") or page.query_selector("body")
                raw_text = (body_elem.inner_text() if body_elem else page.content()) or ""
                # Clean whitespace
                cleaned_lines = [l.strip() for l in raw_text.splitlines() if l.strip() and len(l.strip()) > 2]
                content_preview = " ".join(cleaned_lines)[:2000]

                browser.close()
                return {
                    "success": True,
                    "url": clean_url,
                    "title": title,
                    "content_preview": content_preview or "No text content found.",
                    "summary": f"Retrieved '{title}' ({len(content_preview)} chars extracted)."
                }

    except Exception as e:
        log.error(f"Browser navigation error for {clean_url}: {e}")
        return {"success": False, "url": clean_url, "error": str(e)}


def browser_search_and_extract(query: str, platform: str = "duckduckgo") -> Dict[str, Any]:
    """Execute a web search on target platform and extract top results."""
    clean_q = (query or "").strip()
    if not clean_q:
        return {"success": False, "error": "Search query is required."}
    if not sync_playwright:
        return {"success": False, "error": "Playwright is not installed. Run 'pip install playwright' to use browser features."}

    encoded = urllib.parse.quote(clean_q)
    plat = platform.lower().strip()

    if plat in ["github", "gh"]:
        target_url = f"https://github.com/search?q={encoded}&type=repositories"
    elif plat in ["hackernews", "hn"]:
        target_url = f"https://hn.algolia.com/?q={encoded}"
    else:
        target_url = f"https://html.duckduckgo.com/html/?q={encoded}"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page.set_default_timeout(18000)
            page.goto(target_url, wait_until="domcontentloaded")

            results = []
            if "duckduckgo" in target_url:
                # Parse DuckDuckGo html results
                for link in page.query_selector_all(".result__snippet"):
                    parent = link.evaluate_handle("el => el.closest('.result')")
                    title_elem = parent.as_element().query_selector(".result__title") if parent.as_element() else None
                    t_text = title_elem.inner_text().strip() if title_elem else "Result"
                    s_text = link.inner_text().strip()
                    if s_text:
                        results.append({"title": t_text, "snippet": s_text[:160]})
            else:
                for a in page.query_selector_all("a"):
                    txt = (a.text_content() or "").strip()
                    href = a.get_attribute("href")
                    if txt and len(txt) > 10 and href and not href.startswith("#"):
                        results.append({"title": txt[:80], "url": href})

            browser.close()
            extracted = results[:5]
            summary_msg = f"Found {len(extracted)} results for '{clean_q}' on {plat.title()}."
            return {
                "success": True,
                "query": clean_q,
                "platform": plat,
                "results": extracted,
                "summary": summary_msg
            }
    except Exception as e:
        log.error(f"Browser search error for '{clean_q}': {e}")
        return {"success": False, "query": clean_q, "error": str(e)}


def browser_take_screenshot(url: str, filename: Optional[str] = None) -> Dict[str, Any]:
    """Navigate to a URL and capture a screenshot."""
    clean_url = (url or "").strip()
    if not sync_playwright:
        return {"success": False, "error": "Playwright is not installed. Run 'pip install playwright' to use browser features."}
    if not (clean_url.startswith("http://") or clean_url.startswith("https://")):
        clean_url = "https://" + clean_url

    pictures_dir = Path.home() / "Pictures"
    if not pictures_dir.exists():
        pictures_dir = Path("screenshots")
        pictures_dir.mkdir(exist_ok=True)

    fname = filename or f"web_screenshot_{int(time.time())}.png"
    out_path = pictures_dir / fname

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.set_default_timeout(20000)
            page.goto(clean_url, wait_until="domcontentloaded")
            time.sleep(1.0)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()

        return {
            "success": True,
            "url": clean_url,
            "saved_path": str(out_path),
            "filename": fname,
            "message": f"Captured screenshot of '{clean_url}' and saved to Pictures."
        }
    except Exception as e:
        log.error(f"Screenshot error for {clean_url}: {e}")
        return {"success": False, "url": clean_url, "error": str(e)}
