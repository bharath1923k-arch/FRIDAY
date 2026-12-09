"""Global Windows Hotkey Listener service using native Win32 RegisterHotKey and pynput fallback.

Listens for:
  - Ctrl + Shift + F
  - Ctrl + Alt + F
  - Alt + Space

Uses native Win32 RegisterHotKey on Windows to avoid invasive low-level keyboard hooks (WH_KEYBOARD_LL)
which can cause modifier keys (Ctrl, Alt, Win) to get logically stuck down in the OS.
"""
import os
import time
import threading
import logging
from typing import Callable, Optional

log = logging.getLogger("hotkey-service")

def release_stuck_modifiers():
    """Unconditionally release any logically stuck modifier keys (Ctrl, Alt, Shift, Win) in Windows."""
    if os.name != "nt":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        KEYEVENTF_KEYUP = 0x0002
        # Virtual Key Codes: VK_CONTROL (0x11), VK_MENU/Alt (0x12), VK_SHIFT (0x10), VK_LWIN (0x5B), VK_RWIN (0x5C)
        for vk in (0x11, 0x12, 0x10, 0x5B, 0x5C):
            user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
    except Exception as e:
        log.debug("release_stuck_modifiers warning: %s", e)

class HotkeyService:
    def __init__(self, callback: Callable[[], None]):
        self.callback = callback
        self.running = False
        self._listener = None
        self._last_trigger_time = 0.0
        self._hwnd = None
        self._thread = None

    def _debounced_callback(self):
        now = time.time()
        # Debounce within 0.8s
        if now - self._last_trigger_time < 0.8:
            return
        self._last_trigger_time = now
        log.info("🎯 Global Hotkey Triggered! Executing Friday activation callback.")
        
        # Ensure any held modifier keys are cleanly un-stuck in the OS
        release_stuck_modifiers()

        if self.callback:
            try:
                self.callback()
            except Exception as e:
                log.error("Error in hotkey callback execution: %s", e)

    def start(self):
        if self.running:
            return
        self.running = True

        if os.name == "nt":
            # On Windows, native RegisterHotKey is the official, safe, hook-free mechanism.
            # It never intercepts or suppresses raw keystrokes and cannot cause stuck modifier keys.
            try:
                self._start_win32_hotkeys()
                log.info("✅ Friday Global Hotkeys Active via native Win32: [Ctrl+Shift+F], [Ctrl+Alt+F], [Alt+Space]")
                return
            except Exception as e:
                log.warning("Win32 RegisterHotKey failed (%s). Falling back to pynput.", e)

        # Fallback for non-Windows or if Win32 registration fails
        self._start_pynput_fallback()

    def _start_win32_hotkeys(self):
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        MOD_ALT = 0x0001
        MOD_CONTROL = 0x0002
        MOD_SHIFT = 0x0004
        MOD_NOREPEAT = 0x4000  # Prevents multiple WM_HOTKEY messages on hold
        VK_SPACE = 0x20
        VK_F = 0x46

        def _win32_thread():
            wnd_class = "STATIC"
            wnd_name = "FridayHotkeyWin32"
            self._hwnd = user32.CreateWindowExW(0, wnd_class, wnd_name, 0, 0, 0, 0, 0, None, None, None, None)
            
            # Register cleanly without touching Win+Space (which Windows reserves for input language/layout switching)
            user32.RegisterHotKey(self._hwnd, 201, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, VK_F)
            user32.RegisterHotKey(self._hwnd, 202, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_F)
            user32.RegisterHotKey(self._hwnd, 203, MOD_ALT | MOD_NOREPEAT, VK_SPACE)

            msg = wintypes.MSG()
            while self.running:
                b_ret = user32.GetMessageW(ctypes.byref(msg), 0, 0, 0)
                if b_ret > 0:
                    if msg.message == 0x0312:  # WM_HOTKEY
                        self._debounced_callback()
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
                else:
                    break

            # Clean unregistration
            try:
                if self._hwnd:
                    user32.UnregisterHotKey(self._hwnd, 201)
                    user32.UnregisterHotKey(self._hwnd, 202)
                    user32.UnregisterHotKey(self._hwnd, 203)
                    user32.DestroyWindow(self._hwnd)
                    self._hwnd = None
            except Exception:
                pass

        self._thread = threading.Thread(target=_win32_thread, daemon=True, name="FridayWin32Hotkey")
        self._thread.start()

    def _start_pynput_fallback(self):
        try:
            from pynput import keyboard

            hotkeys_map = {
                "<ctrl>+<shift>+f": self._debounced_callback,
                "<ctrl>+<alt>+f": self._debounced_callback,
                "<alt>+<space>": self._debounced_callback,
            }

            self._listener = keyboard.GlobalHotKeys(hotkeys_map)
            self._listener.daemon = True
            self._listener.start()
            log.info("✅ Friday Global Hotkeys Active via pynput fallback: [Ctrl+Shift+F], [Ctrl+Alt+F], [Alt+Space]")
        except Exception as e:
            log.error("Failed to start pynput fallback hotkeys: %s", e)

    def stop(self):
        self.running = False
        if self._hwnd:
            try:
                import ctypes
                user32 = ctypes.windll.user32
                user32.PostMessageW(self._hwnd, 0x0012, 0, 0)  # WM_QUIT
            except Exception:
                pass
        if self._listener:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None
        release_stuck_modifiers()

global_hotkey_service: Optional[HotkeyService] = None

def init_hotkey_listener(on_hotkey_callback: Callable[[], None]) -> HotkeyService:
    global global_hotkey_service
    if global_hotkey_service is None:
        global_hotkey_service = HotkeyService(on_hotkey_callback)
        global_hotkey_service.start()
    return global_hotkey_service
