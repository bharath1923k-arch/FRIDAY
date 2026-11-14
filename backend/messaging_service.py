"""WhatsApp & Gmail Voice Messaging and Communications Service for Friday.

Supports hands-free WhatsApp messaging (contact lookup, phone formatting, automated draft & send)
and Gmail composition / search workflows.
"""
import os
import re
import time
import urllib.parse
import webbrowser
import logging
from typing import Dict, Any, Optional

from backend.system_service import focus_window_by_keywords
from backend.memory_service import memory

log = logging.getLogger("messaging-service")


def save_contact(name: str, phone: Optional[str] = None, email: Optional[str] = None) -> Dict[str, Any]:
    """Save or update a contact name, phone number, and/or email in Friday's memory."""
    clean_name = (name or "").strip().lower()
    if not clean_name:
        return {"success": False, "error": "Contact name is required."}

    clean_phone = re.sub(r"[^\d+]", "", (phone or "").strip()) if phone else ""
    clean_email = (email or "").strip().lower()

    if not clean_phone and not clean_email:
        return {"success": False, "error": "At least one of phone number or email is required."}

    saved_fields = []
    if clean_phone:
        memory.set_preference(f"contact_{clean_name}", clean_phone)
        saved_fields.append(f"phone: {clean_phone}")
    if clean_email:
        memory.set_preference(f"contact_email_{clean_name}", clean_email)
        saved_fields.append(f"email: {clean_email}")

    return {
        "success": True,
        "saved": True,
        "contact_name": name,
        "phone": clean_phone or None,
        "email": clean_email or None,
        "message": f"Saved contact '{name}' ({', '.join(saved_fields)})."
    }


def _resolve_phone(contact_or_phone: str) -> Optional[str]:
    """Resolve a raw phone number or lookup contact name in SQLite memory."""
    val = (contact_or_phone or "").strip()
    digits_only = re.sub(r"[^\d+]", "", val)
    # If string already has 10+ digits, treat as direct phone number
    if len(digits_only) >= 10:
        return digits_only

    # Try lookup in memory
    clean_name = val.lower()
    prefs = memory.get_all_preferences()
    if f"contact_{clean_name}" in prefs:
        return prefs[f"contact_{clean_name}"]

    # Fuzzy match in preferences
    for k, v in prefs.items():
        if k.startswith("contact_") and clean_name in k.lower():
            return v

    return None


def send_whatsapp_message(contact_or_phone: str, message: str, auto_send: bool = False) -> Dict[str, Any]:
    """Open WhatsApp with target recipient and prefilled message."""
    clean_msg = (message or "").strip()
    if not clean_msg:
        return {"success": False, "error": "Message text cannot be empty."}

    phone = _resolve_phone(contact_or_phone)
    encoded_text = urllib.parse.quote(clean_msg)

    if phone:
        # Standard international format (strip leading + for WhatsApp web URL)
        clean_phone = phone.lstrip("+")
        target_url = f"https://web.whatsapp.com/send?phone={clean_phone}&text={encoded_text}"
        app_url = f"whatsapp://send?phone={clean_phone}&text={encoded_text}"
    else:
        # Generic send text URL scheme
        target_url = f"https://web.whatsapp.com/send?text={encoded_text}"
        app_url = f"whatsapp://send?text={encoded_text}"

    # Try native Windows app first, fallback to browser
    try:
        if hasattr(os, "startfile"):
            os.startfile(app_url)
        else:
            webbrowser.open_new_tab(target_url)
    except Exception:
        webbrowser.open_new_tab(target_url)

    focus_window_by_keywords(["whatsapp", "chrome", "edge", "browser"])

    if auto_send:
        # Allow WhatsApp window to load before sending Enter key
        try:
            import threading
            def _delayed_enter():
                time.sleep(3.5)
                import pyautogui
                pyautogui.press("enter")
            threading.Thread(target=_delayed_enter, daemon=True).start()
        except Exception:
            pass

    target_desc = f"{contact_or_phone} ({phone})" if phone else contact_or_phone
    return {
        "success": True,
        "recipient": target_desc,
        "message": clean_msg,
        "voice_summary": f"WhatsApp opened with message for {contact_or_phone}."
    }


def open_gmail_compose(to: str = "", subject: str = "", body: str = "") -> Dict[str, Any]:
    """Open a new Gmail compose tab with prefilled recipient, subject, and body."""
    params = ["view=cm", "fs=1"]
    if to:
        params.append(f"to={urllib.parse.quote(to.strip())}")
    if subject:
        params.append(f"su={urllib.parse.quote(subject.strip())}")
    if body:
        params.append(f"body={urllib.parse.quote(body.strip())}")

    url = f"https://mail.google.com/mail/?{'&'.join(params)}"
    webbrowser.open_new_tab(url)
    focus_window_by_keywords(["gmail", "mail", "chrome", "edge"])

    summary = "Opened Gmail compose window"
    if to:
        summary += f" for '{to}'"
    if subject:
        summary += f" with subject '{subject}'"

    return {
        "success": True,
        "to": to,
        "subject": subject,
        "url": url,
        "message": summary + "."
    }


def search_gmail(query: str = "is:unread") -> Dict[str, Any]:
    """Open Gmail search view to inspect unread or specific emails."""
    clean_q = (query or "is:unread").strip()
    encoded = urllib.parse.quote(clean_q)
    url = f"https://mail.google.com/mail/u/0/#search/{encoded}"
    webbrowser.open_new_tab(url)
    focus_window_by_keywords(["gmail", "mail", "chrome", "edge"])

    return {
        "success": True,
        "query": clean_q,
        "url": url,
        "message": f"Opened Gmail searching for '{clean_q}'."
    }
