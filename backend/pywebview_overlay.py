"""Friday AI — 8K Quality Native Desktop Overlay Widget.

Features:
- Dynamic Win32 Screen Resolution Auto-Calculation (Always visible)
- Frameless, Always-On-Top, HiDPI WebKit HUD Window
- Live IPC API to Friday Microservice Cluster
"""
import sys
import ctypes
import webbrowser
import webview

class OverlayAPI:
    def open_dashboard(self):
        webbrowser.open("http://127.0.0.1:8000")

    def close(self):
        sys.exit(0)

def launch_overlay():
    api = OverlayAPI()
    
    # Calculate exact screen boundaries dynamically using Win32 API
    try:
        user32 = ctypes.windll.user32
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)
    except Exception:
        sw, sh = 1920, 1080

    w, h = 440, 150
    x = max(20, sw - w - 35)
    y = max(20, sh - h - 75)

    window = webview.create_window(
        title="Friday 8K Desktop HUD",
        url="http://127.0.0.1:8000/overlay.html",
        width=w,
        height=h,
        x=x,
        y=y,
        frameless=True,
        on_top=True,
        background_color="#0a0f1d",
        js_api=api
    )
    webview.start(debug=False)

if __name__ == "__main__":
    launch_overlay()
