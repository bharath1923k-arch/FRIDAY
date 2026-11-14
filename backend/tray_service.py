"""Native Windows System Tray Icon & Notification Service for Friday AI Voice Assistant.

Uses zero-dependency Win32 ctypes (Shell_NotifyIconW, TrackPopupMenu, LoadIconW).
Provides System Tray Icon, Balloon Notifications, and Right-Click Context Menu.
"""
import ctypes
from ctypes import wintypes
import threading
import logging
import sys

log = logging.getLogger("tray-service")

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32

NIF_ICON = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

WM_USER = 0x0400
TRAY_MSG = WM_USER + 20
TRAY_ICON_ID = 1

IDM_SHOW_HUD = 1001
IDM_TOGGLE_MIC = 1002
IDM_EXIT = 1003


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeoutOrVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hBalloonIcon", wintypes.HICON),
    ]


class SystemTrayService:
    def __init__(self, on_show_hud=None, on_toggle_mic=None, on_exit=None):
        self.on_show_hud = on_show_hud
        self.on_toggle_mic = on_toggle_mic
        self.on_exit = on_exit
        self.hwnd = None
        self.running = False
        self.nid = None
        self.thread = None

    def _loop(self):
        wnd_class = "STATIC"
        wnd_name = "FridaySystemTray"
        self.hwnd = user32.CreateWindowExW(0, wnd_class, wnd_name, 0, 0, 0, 0, 0, None, None, None, None)

        h_icon = user32.LoadIconW(0, 32512)  # IDI_APPLICATION standard Windows icon

        self.nid = NOTIFYICONDATAW()
        self.nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        self.nid.hWnd = self.hwnd
        self.nid.uID = TRAY_ICON_ID
        self.nid.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP | NIF_INFO
        self.nid.uCallbackMessage = TRAY_MSG
        self.nid.hIcon = h_icon
        self.nid.szTip = "Friday AI Voice Assistant (Active)"
        self.nid.szInfoTitle = "Friday AI Assistant"
        self.nid.szInfo = "Friday is running in your System Tray! Press Win+Shift+F to pop up."
        self.nid.dwInfoFlags = 0x00000001  # NIIF_INFO balloon flag

        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self.nid))
        log.info("System Tray Icon initialized successfully.")

        self.running = True
        msg = wintypes.MSG()
        while self.running:
            b_ret = user32.GetMessageW(ctypes.byref(msg), self.hwnd, 0, 0)
            if b_ret > 0:
                if msg.message == TRAY_MSG:
                    lparam = msg.lParam
                    if lparam in (0x0202, 0x0203):  # WM_LBUTTONUP or WM_LBUTTONDBLCLK
                        if self.on_show_hud:
                            try:
                                self.on_show_hud()
                            except Exception as e:
                                log.error("Tray show HUD callback error: %s", e)
                    elif lparam == 0x0205:  # WM_RBUTTONUP
                        self._show_context_menu()
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
            else:
                break

    def _show_context_menu(self):
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        menu = user32.CreatePopupMenu()
        user32.InsertMenuW(menu, 0, 0x00000000, IDM_SHOW_HUD, "Show Friday HUD")
        user32.InsertMenuW(menu, 1, 0x00000000, IDM_TOGGLE_MIC, "Toggle Microphone")
        user32.InsertMenuW(menu, 2, 0x00000800, 0, "")  # Separator
        user32.InsertMenuW(menu, 3, 0x00000000, IDM_EXIT, "Exit Friday")

        user32.SetForegroundWindow(self.hwnd)
        cmd = user32.TrackPopupMenu(menu, 0x0100, pt.x, pt.y, 0, self.hwnd, None)  # TPM_RETURNCMD
        user32.DestroyMenu(menu)

        if cmd == IDM_SHOW_HUD and self.on_show_hud:
            self.on_show_hud()
        elif cmd == IDM_TOGGLE_MIC and self.on_toggle_mic:
            self.on_toggle_mic()
        elif cmd == IDM_EXIT and self.on_exit:
            self.stop()
            if self.on_exit:
                self.on_exit()

    def show_notification(self, title: str, message: str):
        """Display native Windows notification balloon from tray icon."""
        if self.nid and self.hwnd:
            try:
                self.nid.szInfoTitle = (title or "Friday AI")[:63]
                self.nid.szInfo = (message or "")[:255]
                self.nid.uFlags = NIF_INFO | NIF_ICON | NIF_TIP
                shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self.nid))
            except Exception as e:
                log.warning("Error displaying notification: %s", e)

    def start(self):
        if not self.running:
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()

    def stop(self):
        self.running = False
        if self.nid and self.hwnd:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self.nid))
            user32.DestroyWindow(self.hwnd)
            self.hwnd = None


global_tray_service = None


def init_tray_service(on_show_hud=None, on_toggle_mic=None, on_exit=None):
    global global_tray_service
    if global_tray_service is None:
        global_tray_service = SystemTrayService(on_show_hud=on_show_hud, on_toggle_mic=on_toggle_mic, on_exit=on_exit)
        global_tray_service.start()
    return global_tray_service
