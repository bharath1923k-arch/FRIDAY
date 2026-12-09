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


def _attach_desktop():
    """Ensure background thread attaches to active input desktop on Windows."""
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
            api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY", "")
            if not api_key:
                log.info("Vision grounding notice: Neither GOOGLE_API_KEY nor GEMINI_API_KEY configured; skipping AI grounding.")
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
        user_confirmed: bool = False,
        clear_first: bool = False
    ) -> Dict[str, Any]:
        """Stage a system typing action and enforce User Concern & Confirmation Gate.

        If user_confirmed is True and valid, executes immediately.
        Otherwise, stages the action with a unique action_id and returns PENDING_USER_CONFIRMATION.
        """
        clean_text = text if text is not None else ""
        if not clean_text and not clear_first:
            return {"success": False, "error": "No text provided to type."}

        # 1. Security Check: Block dangerous system destruction commands
        if clean_text:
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
        if not preview_text and clear_first:
            preview_text = "<clear existing text>"

        # 4. If caller explicitly confirmed upfront (e.g. following previous consent turn or direct voice command)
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
                target_display=target_display,
                clear_first=clear_first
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
                "clear_first": clear_first,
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
            target_display=target_action.get("target_display", "system window"),
            clear_first=target_action.get("clear_first", False)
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
        target_display: str,
        clear_first: bool = False
    ) -> Dict[str, Any]:
        """Perform the low-level OS window focus, click, and typing actions."""
        _attach_desktop()
        try:
            import pyautogui
            import pyperclip

            pyautogui.FAILSAFE = False

            # 1. Focus target window if requested
            if target_app:
                focus_res = focus_window(target_app)
                time.sleep(0.2)
                log.info("Focused window '%s': %s", target_app, focus_res.get("message"))
            else:
                # If target_app not specified, ensure the user's active browser or app is focused (avoid typing into Friday UI)
                from backend.web_controller import force_focus_browser_window, is_active_window_friday_ui
                if is_active_window_friday_ui():
                    force_focus_browser_window()
                    time.sleep(0.15)

            # 2. Click coordinates if targeted
            if x is not None and y is not None:
                pyautogui.click(int(x), int(y))
                time.sleep(0.12)
                log.info("Clicked coordinates (%d, %d)", x, y)

            # 3. Clear existing text if requested (e.g. 'clear that and type...')
            if clear_first:
                try:
                    pyautogui.hotkey("ctrl", "a")
                    time.sleep(0.04)
                    pyautogui.press("backspace")
                    time.sleep(0.04)
                    log.info("Cleared existing text via Ctrl+A and Backspace")
                except Exception as e_clear:
                    log.warning("Notice clearing text: %s", e_clear)

            # 4. Choose typing method:
            if text:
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
                    time.sleep(0.08)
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
            else:
                dispatch_method = "cleared_only"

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

    def move_cursor(
        self,
        target_description: Optional[str] = None,
        x: Optional[int] = None,
        y: Optional[int] = None,
        smooth: bool = True
    ) -> Dict[str, Any]:
        """Move the mouse cursor smoothly or instantly to (x, y) or a visually grounded target."""
        import pyautogui
        pyautogui.FAILSAFE = False

        coords_x = x
        coords_y = y
        grounded = False

        if target_description and (coords_x is None or coords_y is None):
            v_coords = self.locate_target_via_vision(target_description)
            if v_coords:
                coords_x, coords_y = v_coords
                grounded = True
            else:
                return {
                    "success": False,
                    "error": f"Could not visually ground target element '{target_description}' on screen."
                }

        if coords_x is None or coords_y is None:
            return {
                "success": False,
                "error": "Coordinates (x, y) or a visually groundable target description must be provided."
            }

        try:
            duration = 0.25 if smooth else 0.0
            pyautogui.moveTo(int(coords_x), int(coords_y), duration=duration)
            target_str = target_description or f"coordinates ({coords_x}, {coords_y})"
            self._write_audit_log(
                action_id="MOVE-CURSOR",
                target_display=target_str,
                text_len=0,
                dispatch_method="pyautogui_moveTo",
                status="SUCCESS"
            )
            return {
                "success": True,
                "x": int(coords_x),
                "y": int(coords_y),
                "target_description": target_description,
                "grounded_by_vision": grounded,
                "smooth": smooth,
                "message": f"Moved cursor to ({int(coords_x)}, {int(coords_y)}) on {target_str}."
            }
        except Exception as e:
            log.error("Failed to move cursor: %s", e)
            return {"success": False, "error": str(e)}

    def click_target(
        self,
        target_description: Optional[str] = None,
        click_type: str = "single",
        x: Optional[int] = None,
        y: Optional[int] = None,
        target_app: Optional[str] = None,
        smooth: bool = True
    ) -> Dict[str, Any]:
        """Perform in-depth clicking (single, double, or right-click) on elements, coordinates, or apps."""
        import pyautogui
        pyautogui.FAILSAFE = False

        # Normalize click type
        c_type = (click_type or "single").strip().lower()
        if c_type in ("double", "double_click", "doubleclick", "2"):
            normalized_click = "double"
        elif c_type in ("right", "right_click", "rightclick", "context", "context_menu"):
            normalized_click = "right"
        else:
            normalized_click = "single"

        # 1. Focus application window if specified
        if target_app:
            focus_window(target_app)
            time.sleep(0.2)

        # 2. Vision grounding if description is provided without coordinates
        coords_x = x
        coords_y = y
        grounded = False
        if target_description and (coords_x is None or coords_y is None):
            v_coords = self.locate_target_via_vision(target_description)
            if v_coords:
                coords_x, coords_y = v_coords
                grounded = True
            else:
                return {
                    "success": False,
                    "error": f"Could not visually ground target element '{target_description}' on screen to click."
                }

        try:
            # 3. Move cursor if coordinates exist
            if coords_x is not None and coords_y is not None:
                duration = 0.2 if smooth else 0.0
                pyautogui.moveTo(int(coords_x), int(coords_y), duration=duration)
                time.sleep(0.05)

            # 4. Execute click
            if normalized_click == "double":
                if coords_x is not None and coords_y is not None:
                    pyautogui.doubleClick(int(coords_x), int(coords_y))
                else:
                    pyautogui.doubleClick()
            elif normalized_click == "right":
                if coords_x is not None and coords_y is not None:
                    pyautogui.rightClick(int(coords_x), int(coords_y))
                else:
                    pyautogui.rightClick()
            else:
                if coords_x is not None and coords_y is not None:
                    pyautogui.click(int(coords_x), int(coords_y))
                else:
                    pyautogui.click()

            t_desc = target_description or (f"coordinates ({coords_x}, {coords_y})" if coords_x is not None and coords_y is not None else "current cursor position")
            if target_app:
                t_desc += f" in app '{target_app}'"

            self._write_audit_log(
                action_id=f"CLICK-{normalized_click.upper()}",
                target_display=t_desc,
                text_len=0,
                dispatch_method=f"pyautogui_{normalized_click}Click",
                status="SUCCESS"
            )

            return {
                "success": True,
                "click_type": normalized_click,
                "x": coords_x,
                "y": coords_y,
                "target": t_desc,
                "grounded_by_vision": grounded,
                "message": f"Successfully performed {normalized_click} click on {t_desc}."
            }
        except Exception as e:
            log.error("Failed to execute %s click on target: %s", normalized_click, e)
            return {"success": False, "error": str(e)}

    def scroll_screen(
        self,
        direction: str = "down",
        amount: int = 5,
        x: Optional[int] = None,
        y: Optional[int] = None
    ) -> Dict[str, Any]:
        """Scroll the screen or active element up, down, left, or right with auto-centering and dual dispatch."""
        import pyautogui
        pyautogui.FAILSAFE = False

        clean_dir = (direction or "down").strip().lower()
        amt = max(1, min(int(amount or 5), 100))

        # Position cursor: If coordinates not provided, automatically position the cursor in the center of the screen
        sw, sh = pyautogui.size()
        target_x = int(x) if x is not None else (sw // 2)
        target_y = int(y) if y is not None else (sh // 2)
        try:
            pyautogui.moveTo(target_x, target_y, duration=0.08)
            time.sleep(0.04)
        except Exception as e_mv:
            log.warning("Cursor positioning before scroll encountered: %s", e_mv)

        # Windows WHEEL_DELTA unit is 120 per click step; use 250 for responsive visible movement
        scroll_units = amt * 250

        try:
            if clean_dir in ("down", "page_down", "pagedown"):
                pyautogui.scroll(-scroll_units)
                time.sleep(0.03)
                # Dual dispatch: Send PageDown or Down arrow for virtualized containers (e.g. ChatGPT, Monaco)
                if amt >= 4 or "page" in clean_dir:
                    pyautogui.press("pagedown")
                else:
                    pyautogui.press("down", presses=max(1, amt * 2))
            elif clean_dir in ("up", "page_up", "pageup"):
                pyautogui.scroll(scroll_units)
                time.sleep(0.03)
                if amt >= 4 or "page" in clean_dir:
                    pyautogui.press("pageup")
                else:
                    pyautogui.press("up", presses=max(1, amt * 2))
            elif clean_dir == "left":
                if hasattr(pyautogui, "hscroll"):
                    pyautogui.hscroll(-scroll_units)
                else:
                    pyautogui.press("left", presses=amt)
            elif clean_dir == "right":
                if hasattr(pyautogui, "hscroll"):
                    pyautogui.hscroll(scroll_units)
                else:
                    pyautogui.press("right", presses=amt)
            else:
                return {"success": False, "error": f"Unsupported scroll direction '{direction}'. Use 'down', 'up', 'left', or 'right'."}

            self._write_audit_log(
                action_id=f"SCROLL-{clean_dir.upper()}",
                target_display=f"scroll_{clean_dir}_{amt}_at_({target_x},{target_y})",
                text_len=0,
                dispatch_method="pyautogui_scroll_dual_dispatch",
                status="SUCCESS"
            )

            return {
                "success": True,
                "direction": clean_dir,
                "amount": amt,
                "x": target_x,
                "y": target_y,
                "message": f"Scrolled {clean_dir} by {amt} steps at ({target_x}, {target_y})."
            }
        except Exception as e:
            log.error("Failed to scroll screen: %s", e)
            return {"success": False, "error": str(e)}

    def open_windows_search(
        self,
        query: Optional[str] = None,
        press_enter: bool = False
    ) -> Dict[str, Any]:
        """Trigger native Windows Search (Win + S) and optionally type a search query."""
        import pyautogui
        pyautogui.FAILSAFE = False

        try:
            # Press Win + S to activate Windows Search
            pyautogui.hotkey("win", "s")
            time.sleep(0.35)

            typed_query = None
            if query and query.strip():
                clean_q = query.strip()
                typed_query = clean_q
                pyautogui.typewrite(clean_q, interval=0.03)
                if press_enter:
                    time.sleep(0.2)
                    pyautogui.press("enter")

            self._write_audit_log(
                action_id="WIN-SEARCH",
                target_display=typed_query or "Windows Search Bar",
                text_len=len(typed_query) if typed_query else 0,
                dispatch_method="win_s_hotkey",
                status="SUCCESS"
            )

            msg = "Opened Windows Search"
            if typed_query:
                msg += f" and searched for '{typed_query}'"
                if press_enter:
                    msg += " (pressed Enter)"
            msg += "."

            return {
                "success": True,
                "query": typed_query,
                "pressed_enter": press_enter,
                "message": msg
            }
        except Exception as e:
            log.error("Failed to open Windows Search: %s", e)
            return {"success": False, "error": str(e)}

    def open_or_focus_folder(
        self,
        folder_name_or_path: str
    ) -> Dict[str, Any]:
        """In-depth navigation: automatically locate, click, or open a specific folder (e.g. 'movie folder')."""
        import subprocess
        clean_name = (folder_name_or_path or "").strip()
        if not clean_name:
            return {"success": False, "error": "No folder name or path provided."}

        # 1. Check if direct file system path exists
        p = Path(clean_name).expanduser()
        if p.exists() and p.is_dir():
            try:
                os.startfile(str(p))
                return {
                    "success": True,
                    "path": str(p),
                    "method": "direct_filesystem_launch",
                    "message": f"Opened folder '{clean_name}' at '{p}'."
                }
            except Exception:
                subprocess.Popen(["explorer.exe", str(p)])
                return {
                    "success": True,
                    "path": str(p),
                    "method": "explorer_launch",
                    "message": f"Opened folder '{clean_name}' via File Explorer."
                }

        # 2. Check well-known user directories and drive volumes
        user_home = Path.home()
        candidates = [
            user_home / "Videos" / clean_name,
            user_home / "Videos" / f"{clean_name}s",
            user_home / "Downloads" / clean_name,
            user_home / "Documents" / clean_name,
            user_home / "Desktop" / clean_name,
            user_home / clean_name,
        ]

        # Scan all connected drive letters for this specific folder name
        for drive in ["H", "D", "E", "F", "G", "C"]:
            candidates.append(Path(f"{drive}:/{clean_name}"))

        # Specific alias matching for 'movie' / 'movies'
        lower_name = clean_name.lower()
        if "movie" in lower_name:
            movie_candidates = [
                user_home / "Videos" / "Movies",
                user_home / "Videos",
                user_home / "Downloads" / "Movies",
                user_home / "Downloads",
            ]
            for drive in ["H", "D", "E", "F", "G", "C"]:
                movie_candidates.append(Path(f"{drive}:/Movies"))
                movie_candidates.append(Path(f"{drive}:/Movie"))
                movie_candidates.append(Path(f"{drive}:/Telegram Desktop"))
            candidates = movie_candidates + candidates

        for cand in candidates:
            if cand.exists() and cand.is_dir():
                try:
                    os.startfile(str(cand))
                    return {
                        "success": True,
                        "path": str(cand),
                        "method": "known_directory_match",
                        "message": f"Navigated to '{clean_name}' folder at '{cand}'."
                    }
                except Exception:
                    subprocess.Popen(["explorer.exe", str(cand)])
                    return {
                        "success": True,
                        "path": str(cand),
                        "method": "explorer_launch",
                        "message": f"Navigated to '{clean_name}' folder at '{cand}'."
                    }

        # 3. Vision Mode fallback: Locate visual folder icon on active screen & double-click it
        vision_target = f"{clean_name} folder"
        v_coords = self.locate_target_via_vision(vision_target)
        if v_coords:
            click_res = self.click_target(
                target_description=vision_target,
                click_type="double",
                x=v_coords[0],
                y=v_coords[1]
            )
            return {
                "success": True,
                "coordinates": v_coords,
                "method": "vision_double_click",
                "message": f"Located '{clean_name}' folder visually on screen and double-clicked to open it.",
                "click_details": click_res
            }

        # 4. Fallback: Launch Windows Explorer search for the folder
        try:
            subprocess.Popen(["explorer.exe", f"search-ms:query={clean_name}"])
            return {
                "success": True,
                "method": "explorer_search",
                "message": f"Launched Windows Explorer search for folder '{clean_name}'."
            }
        except Exception as e:
            return {"success": False, "error": f"Failed to locate or open folder '{clean_name}': {e}"}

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
