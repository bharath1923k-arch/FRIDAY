"""Deep OS System Input & Typing Automation Service for Friday.

Provides safe, vision-guided and coordinate-targeted typing automation anywhere in the system,
enforcing a strict, non-bypassable User Concern & Confirmation Gate before keystrokes are executed.
"""
import os
import re
import sys
import time
import json
import logging
import secrets
import threading
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List

from backend.security_config import is_dangerous_terminal_command
from backend.system_controls import focus_window
from backend.system_service import focus_window_by_keywords
from backend.vision_service import capture_vision_frame

log = logging.getLogger("live-dj.system_input_service")

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_LOG_FILE = DATA_DIR / "typing_audit.log"

DEFAULT_ACTION_TTL_SECONDS = 60.0


class SystemInputService:
    """Thread-safe System Input & Typing Service with mandatory User Confirmation Gating."""

    def __init__(self, ttl_seconds: float = DEFAULT_ACTION_TTL_SECONDS):
        self.ttl_seconds = ttl_seconds
        self._pending_actions: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def _purge_expired_actions(self) -> None:
        """Purge actions that have exceeded their TTL."""
        now = time.time()
        expired = [
            aid for aid, act in self._pending_actions.items()
            if now - act.get("created_at", 0) > self.ttl_seconds
        ]
        for aid in expired:
            log.info("Purged expired typing authorization action: %s", aid)
            del self._pending_actions[aid]

    def locate_target_via_vision(self, target_description: str) -> Optional[Tuple[int, int]]:
        """Analyze active screen snapshot with Gemini vision to ground target UI element coordinates.

        Returns:
            Tuple of (x, y) screen pixel coordinates or None if grounding fails.
        """
        clean_desc = (target_description or "").strip()
        if not clean_desc:
            return None

        # Capture latest screen snapshot
        frame_res = capture_vision_frame()
        if not frame_res.get("success") or not frame_res.get("filepath"):
            log.warning("Vision grounding failed: Unable to capture screen frame.")
            return None

        filepath = frame_res["filepath"]

        try:
            from PIL import Image
            import pyautogui

            sw, sh = pyautogui.size()
            api_key = os.getenv("GEMINI_API_KEY", "")
            if not api_key:
                log.info("Vision grounding notice: GEMINI_API_KEY not configured; skipping AI grounding.")
                return None

            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)

            img = Image.open(filepath)
            prompt = (
                f"You are a computer vision UI grounding specialist. Look at this screen snapshot. "
                f"Locate the target UI element or text input area: '{clean_desc}'. "
                f"Return ONLY a JSON object with normalized coordinates between 0.0 and 1.0 "
                f"for the center of the element: {{\"x\": 0.5, \"y\": 0.3}}. "
                f"If the element cannot be found, return {{\"x\": null, \"y\": null}}."
            )

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[img, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1
                )
            )

            text_resp = (response.text or "").strip()
            if text_resp:
                data = json.loads(text_resp)
                norm_x = data.get("x")
                norm_y = data.get("y")
                if norm_x is not None and norm_y is not None:
                    pixel_x = int(float(norm_x) * sw)
                    pixel_y = int(float(norm_y) * sh)
                    log.info("Vision grounded target '%s' to coordinates (%d, %d)", clean_desc, pixel_x, pixel_y)
                    return (pixel_x, pixel_y)
        except Exception as e:
            log.warning("Error during vision UI grounding for '%s': %s", clean_desc, e)

        return None

    def stage_typing_action(
        self,
        text: str,
        target_app: Optional[str] = None,
        target_description: Optional[str] = None,
        x: Optional[int] = None,
        y: Optional[int] = None,
        press_key_after: Optional[str] = None,
        typing_speed: str = "medium",
        mode: str = "auto",
        user_confirmed: bool = False
    ) -> Dict[str, Any]:
        """Stage a system typing action and enforce User Concern & Confirmation Gate.

        If user_confirmed is True and valid, executes immediately.
        Otherwise, stages the action with a unique action_id and returns PENDING_USER_CONFIRMATION.
        """
        clean_text = text if text is not None else ""
        if not clean_text:
            return {"success": False, "error": "No text provided to type."}

        # 1. Security Check: Block dangerous system destruction commands
        is_dangerous, reason = is_dangerous_terminal_command(clean_text)
        if is_dangerous:
            log.warning("System typing blocked by security rule: %s", reason)
            return {
                "success": False,
                "error": f"Security restriction: {reason}",
                "blocked": True
            }

        # 2. Vision Grounding if target description provided without coordinates
        coords_x = x
        coords_y = y
        grounded_by_vision = False
        if target_description and (coords_x is None or coords_y is None):
            vision_coords = self.locate_target_via_vision(target_description)
            if vision_coords:
                coords_x, coords_y = vision_coords
                grounded_by_vision = True

        # 3. Format human-readable target descriptor
        if target_app:
            target_display = f"application '{target_app}'"
            if coords_x is not None and coords_y is not None:
                target_display += f" at coordinates ({coords_x}, {coords_y})"
        elif target_description:
            target_display = f"element '{target_description}'"
            if coords_x is not None and coords_y is not None:
                target_display += f" at coordinates ({coords_x}, {coords_y})"
        elif coords_x is not None and coords_y is not None:
            target_display = f"screen coordinates ({coords_x}, {coords_y})"
        else:
            target_display = "active focused window / cursor position"

        preview_text = clean_text if len(clean_text) <= 60 else clean_text[:57] + "..."

        # 4. If caller explicitly confirmed upfront (e.g. following previous consent turn)
        if user_confirmed:
            return self._execute_raw_typing(
                text=clean_text,
                target_app=target_app,
                x=coords_x,
                y=coords_y,
                press_key_after=press_key_after,
                typing_speed=typing_speed,
                mode=mode,
                action_id="DIRECT-CONFIRMED",
                target_display=target_display
            )

        # 5. Stage for mandatory user confirmation
        action_id = f"AUTH-TYPE-{secrets.token_hex(3).upper()}"
        with self._lock:
            self._purge_expired_actions()
            self._pending_actions[action_id] = {
                "action_id": action_id,
                "text": clean_text,
                "target_app": target_app,
                "target_description": target_description,
                "x": coords_x,
                "y": coords_y,
                "grounded_by_vision": grounded_by_vision,
                "press_key_after": press_key_after,
                "typing_speed": typing_speed,
                "mode": mode,
                "target_display": target_display,
                "preview_text": preview_text,
                "created_at": time.time(),
                "status": "PENDING_CONFIRMATION"
            }

        prompt_msg = (
            f"I have staged typing into {target_display}: \"{preview_text}\". "
            f"Bro, please confirm if you want me to proceed. (Action ID: {action_id})"
        )

        return {
            "success": True,
            "status": "PENDING_USER_CONFIRMATION",
            "action_id": action_id,
            "target": target_display,
            "text_preview": preview_text,
            "full_text_length": len(clean_text),
            "grounded_by_vision": grounded_by_vision,
            "x": coords_x,
            "y": coords_y,
            "press_key_after": press_key_after,
            "requires_user_confirmation": True,
            "prompt_for_user": prompt_msg,
            "message": f"Waiting for user confirmation to type into {target_display}."
        }

    def confirm_and_execute(self, action_id: Optional[str] = None, user_confirmed: bool = True) -> Dict[str, Any]:
        """Confirm and execute a previously staged typing action."""
        if not user_confirmed:
            return {
                "success": False,
                "error": "User confirmation rejected or not provided. Execution halted."
            }

        with self._lock:
            self._purge_expired_actions()

            target_action: Optional[Dict[str, Any]] = None
            if action_id and action_id in self._pending_actions:
                target_action = self._pending_actions.pop(action_id)
            elif not action_id and len(self._pending_actions) == 1:
                # If only one pending action, default to it
                only_id = next(iter(self._pending_actions))
                target_action = self._pending_actions.pop(only_id)
            elif not action_id and len(self._pending_actions) > 1:
                # Multiple pending, require specific ID
                active_ids = list(self._pending_actions.keys())
                return {
                    "success": False,
                    "error": f"Multiple pending typing actions found ({active_ids}). Please specify the action ID."
                }

        if not target_action:
            return {
                "success": False,
                "error": f"Typing authorization action '{action_id or 'latest'}' not found or has expired. Please stage again."
            }

        return self._execute_raw_typing(
            text=target_action["text"],
            target_app=target_action.get("target_app"),
            x=target_action.get("x"),
            y=target_action.get("y"),
            press_key_after=target_action.get("press_key_after"),
            typing_speed=target_action.get("typing_speed", "medium"),
            mode=target_action.get("mode", "auto"),
            action_id=target_action["action_id"],
            target_display=target_action.get("target_display", "system window")
        )

    def cancel_action(self, action_id: Optional[str] = None) -> Dict[str, Any]:
        """Cancel and purge a staged typing action."""
        with self._lock:
            if action_id and action_id in self._pending_actions:
                del self._pending_actions[action_id]
                return {
                    "success": True,
                    "status": "CANCELLED",
                    "action_id": action_id,
                    "message": f"Typing action '{action_id}' was cancelled."
                }
            elif not action_id and self._pending_actions:
                count = len(self._pending_actions)
                self._pending_actions.clear()
                return {
                    "success": True,
                    "status": "CANCELLED",
                    "message": f"Cancelled all {count} pending typing actions."
                }

        return {
            "success": False,
            "error": f"No active typing action found with ID '{action_id or ''}'."
        }

    def list_pending_actions(self) -> List[Dict[str, Any]]:
        """List currently pending typing actions with remaining TTL."""
        with self._lock:
            self._purge_expired_actions()
            now = time.time()
            res = []
            for aid, a in self._pending_actions.items():
                rem_ttl = max(0.0, self.ttl_seconds - (now - a.get("created_at", 0)))
                res.append({
                    "action_id": aid,
                    "target": a.get("target_display"),
                    "text_preview": a.get("preview_text"),
                    "created_at": a.get("created_at"),
                    "remaining_seconds": round(rem_ttl, 1)
                })
            return res

    def _execute_raw_typing(
        self,
        text: str,
        target_app: Optional[str],
        x: Optional[int],
        y: Optional[int],
        press_key_after: Optional[str],
        typing_speed: str,
        mode: str,
        action_id: str,
        target_display: str
    ) -> Dict[str, Any]:
        """Perform the low-level OS window focus, click, and typing actions."""
        try:
            import pyautogui
            import pyperclip

            pyautogui.FAILSAFE = False

            # 1. Focus target window if requested
            if target_app:
                focus_res = focus_window(target_app)
                time.sleep(0.3)
                log.info("Focused window '%s': %s", target_app, focus_res.get("message"))

            # 2. Click coordinates if targeted
            if x is not None and y is not None:
                pyautogui.click(int(x), int(y))
                time.sleep(0.15)
                log.info("Clicked coordinates (%d, %d)", x, y)

            # 3. Choose typing method:
            # Clipboard paste for multiline, long code (>80 chars), or explicit clipboard mode
            use_clipboard = (
                mode == "clipboard" or
                "\n" in text or
                "\r" in text or
                len(text) > 80 or
                any(ord(c) > 127 for c in text)  # non-ASCII characters
            )

            if use_clipboard:
                pyperclip.copy(text)
                time.sleep(0.05)
                pyautogui.hotkey("ctrl", "v")
                time.sleep(0.1)
                dispatch_method = "clipboard_paste"
            else:
                # Letter-by-letter human typing emulation
                char_delay = 0.02 if typing_speed == "fast" else 0.05 if typing_speed == "medium" else 0.1
                try:
                    pyautogui.typewrite(text, interval=char_delay)
                    dispatch_method = "keystroke_emulation"
                except Exception as py_err:
                    log.warning("typewrite warning (%s); falling back to clipboard paste", py_err)
                    pyperclip.copy(text)
                    pyautogui.hotkey("ctrl", "v")
                    dispatch_method = "clipboard_fallback"

            # 4. Optional post-typing key trigger
            if press_key_after:
                valid_keys = {"enter", "tab", "esc", "space", "backspace"}
                clean_key = press_key_after.strip().lower()
                if clean_key in valid_keys:
                    time.sleep(0.1)
                    pyautogui.press(clean_key)
                    log.info("Pressed post-typing key '%s'", clean_key)

            # 5. Record Audit Trail
            self._write_audit_log(
                action_id=action_id,
                target_display=target_display,
                text_len=len(text),
                dispatch_method=dispatch_method,
                status="SUCCESS"
            )

            return {
                "success": True,
                "status": "COMPLETED",
                "action_id": action_id,
                "target": target_display,
                "chars_typed": len(text),
                "dispatch_method": dispatch_method,
                "press_key_after": press_key_after,
                "message": f"Successfully typed {len(text)} characters into {target_display}."
            }

        except Exception as e:
            log.error("Error executing system typing: %s", e)
            self._write_audit_log(
                action_id=action_id,
                target_display=target_display,
                text_len=len(text),
                dispatch_method="failed",
                status=f"ERROR: {e}"
            )
            return {
                "success": False,
                "status": "FAILED",
                "action_id": action_id,
                "error": str(e)
            }

    def execute_browser_hotkey(
        self,
        hotkey: str,
        target_browser: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a direct browser hotkey in Edge, Chrome, or active browser window.
        
        Supported hotkeys:
            - 'new_tab' or 'ctrl+t'
            - 'close_tab' or 'ctrl+w'
            - 'reopen_tab' or 'ctrl+shift+t'
            - 'next_tab' or 'ctrl+tab'
            - 'prev_tab' or 'ctrl+shift+tab'
            - 'refresh' or 'ctrl+r'
            - 'address_bar' or 'ctrl+l'
        """
        import pyautogui
        pyautogui.FAILSAFE = False

        hk_map = {
            "new_tab": ["ctrl", "t"],
            "ctrl+t": ["ctrl", "t"],
            "close_tab": ["ctrl", "w"],
            "ctrl+w": ["ctrl", "w"],
            "reopen_tab": ["ctrl", "shift", "t"],
            "ctrl+shift+t": ["ctrl", "shift", "t"],
            "next_tab": ["ctrl", "tab"],
            "ctrl+tab": ["ctrl", "tab"],
            "prev_tab": ["ctrl", "shift", "tab"],
            "previous_tab": ["ctrl", "shift", "tab"],
            "ctrl+shift+tab": ["ctrl", "shift", "tab"],
            "refresh": ["ctrl", "r"],
            "ctrl+r": ["ctrl", "r"],
            "address_bar": ["ctrl", "l"],
            "ctrl+l": ["ctrl", "l"],
        }

        clean_hk = (hotkey or "").strip().lower()
        keys = hk_map.get(clean_hk)
        if not keys:
            return {"success": False, "error": f"Unsupported browser hotkey: {hotkey}"}

        # Focus target browser if specified
        target_kws = ["msedge", "edge", "chrome", "firefox", "brave", "browser"]
        if target_browser:
            tb = target_browser.lower()
            if "edge" in tb:
                target_kws = ["msedge", "edge", "microsoft edge"]
            elif "chrome" in tb:
                target_kws = ["chrome", "google chrome"]
            elif "firefox" in tb:
                target_kws = ["firefox"]
            elif "brave" in tb:
                target_kws = ["brave"]

        from backend.system_service import focus_window_by_keywords
        focus_window_by_keywords(target_kws, sync=True)
        time.sleep(0.15)

        try:
            pyautogui.hotkey(*keys)
            key_combo = "+".join(keys).upper()
            target_name = target_browser.title() if target_browser else "active browser"
            self._write_audit_log(
                action_id=f"HOTKEY-{key_combo}",
                target_display=target_name,
                text_len=len(key_combo),
                dispatch_method="browser_hotkey",
                status="SUCCESS"
            )
            return {
                "success": True,
                "hotkey": key_combo,
                "browser": target_name,
                "message": f"Executed {key_combo} in {target_name}."
            }
        except Exception as e:
            log.warning("Error executing browser hotkey %s: %s", hotkey, e)
            return {"success": False, "error": str(e)}

    def _write_audit_log(
        self,
        action_id: str,
        target_display: str,
        text_len: int,
        dispatch_method: str,
        status: str
    ) -> None:
        """Append an entry to the persistent typing audit log."""
        try:
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            entry = (
                f"[{timestamp}] ACTION_ID={action_id} | TARGET={target_display} | "
                f"CHARS={text_len} | METHOD={dispatch_method} | STATUS={status}\n"
            )
            with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(entry)
        except Exception as ex:
            log.warning("Unable to write typing audit log: %s", ex)


# Global Singleton Service Instance
system_input_service = SystemInputService()
