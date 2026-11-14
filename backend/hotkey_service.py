"""Global Windows Hotkey Listener service using pynput and native Win32 API.

Listens for:
  - Ctrl + Shift + F
  - Ctrl + Alt + F
  - Alt + Space
  - Win + Space

Brings Friday HUD to front and toggles active voice comms.
"""
import time
import threading
import logging
from typing import Callable, Optional

log = logging.getLogger("hotkey-service")

class HotkeyService:
    def __init__(self, callback: Callable[[], None]):
        self.callback = callback
        self.running = False
        self._listener = None
        self._last_trigger_time = 0.0

    def _debounced_callback(self):
        now = time.time()
        # Debounce within 0.8s
        if now - self._last_trigger_time < 0.8:
            return
        self._last_trigger_time = now
        log.info("🎯 Global Hotkey Triggered! Executing Friday activation callback.")
        if self.callback:
            try:
                self.callback()
            except Exception as e:
                log.error("Error in hotkey callback execution: %s", e)

    def start(self):
        if self.running:
            return
        self.running = True

        try:
            from pynput import keyboard

            hotkeys_map = {
                "<ctrl>+<shift>+f": self._debounced_callback,
                "<ctrl>+<alt>+f": self._debounced_callback,
                "<alt>+<space>": self._debounced_callback,
                "<cmd>+<space>": self._debounced_callback,
            }

            self._listener = keyboard.GlobalHotKeys(hotkeys_map)
            self._listener.daemon = True
            self._listener.start()
            log.info("✅ Friday Global Hotkeys Active: [Ctrl+Shift+F], [Ctrl+Alt+F], [Alt+Space], [Win+Space]")
        except Exception as e:
            log.warning("pynput GlobalHotKeys initialization warning (%s). Falling back to Win32 RegisterHotKey.", e)
            self._start_win32_fallback()

    def _start_win32_fallback(self):
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        MOD_ALT = 0x0001
        MOD_CONTROL = 0x0002
        MOD_SHIFT = 0x0004
        VK_SPACE = 0x20
        VK_F = 0x46

        def _win32_thread():
            wnd_class = "STATIC"
            wnd_name = "FridayHotkeyWin32"
            hwnd = user32.CreateWindowExW(0, wnd_class, wnd_name, 0, 0, 0, 0, 0, None, None, None, None)
            user32.RegisterHotKey(hwnd, 201, MOD_CONTROL | MOD_SHIFT, VK_F)
            user32.RegisterHotKey(hwnd, 202, MOD_CONTROL | MOD_ALT, VK_F)
            user32.RegisterHotKey(hwnd, 203, MOD_ALT, VK_SPACE)

            msg = wintypes.MSG()
            while self.running:
                b_ret = user32.GetMessageW(ctypes.byref(msg), hwnd, 0, 0)
                if b_ret > 0:
                    if msg.message == 0x0312:  # WM_HOTKEY
                        self._debounced_callback()
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
                else:
                    break

        th = threading.Thread(target=_win32_thread, daemon=True)
        th.start()

    def stop(self):
        self.running = False
        if self._listener:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None


global_hotkey_service: Optional[HotkeyService] = None

def init_hotkey_listener(on_hotkey_callback: Callable[[], None]) -> HotkeyService:
    global global_hotkey_service
    if global_hotkey_service is None:
        global_hotkey_service = HotkeyService(on_hotkey_callback)
        global_hotkey_service.start()
    return global_hotkey_service
