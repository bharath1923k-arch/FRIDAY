"""Windows Clipboard Reader service using native Win32 API."""
import ctypes
from ctypes import wintypes
import logging

log = logging.getLogger("clipboard-service")

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

CF_UNICODETEXT = 13

def get_clipboard_text() -> str:
    """Retrieve text currently stored in the Windows clipboard."""
    if not user32.OpenClipboard(None):
        return "Unable to open Windows clipboard."
    try:
        h_cd = user32.GetClipboardData(CF_UNICODETEXT)
        if not h_cd:
            return "Clipboard is empty or contains non-text data (e.g. image or file)."
        p_cd = kernel32.GlobalLock(h_cd)
        if not p_cd:
            return "Failed to lock clipboard data memory."
        try:
            text = ctypes.wstring_at(p_cd)
            if not text or not text.strip():
                return "Clipboard text is empty."
            return text
        finally:
            kernel32.GlobalUnlock(h_cd)
    except Exception as e:
        log.error("Error reading clipboard: %s", e)
        return f"Error reading clipboard: {e}"
    finally:
        user32.CloseClipboard()
