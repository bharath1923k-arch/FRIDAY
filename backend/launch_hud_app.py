"""Friday AI — 8K Quality Native Standalone Desktop HUD Launcher.

Launches a dedicated hardware-accelerated 8K desktop HUD window powered by
Chrome/Edge WebApp runtime with Win32 window activation & topmost positioning.
"""
import os
import sys
import time
import ctypes
import subprocess
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def launch_8k_hud():
    user32 = ctypes.windll.user32
    sw = user32.GetSystemMetrics(0)
    sh = user32.GetSystemMetrics(1)
    
    w, h = 450, 160
    x = max(20, sw - w - 30)
    y = max(20, sh - h - 70)

    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]

    exe_path = None
    for p in chrome_paths:
        if os.path.exists(p):
            exe_path = p
            break

    if not exe_path:
        print("Browser binary not found.")
        return

    cmd = [
        exe_path,
        f"--app=http://127.0.0.1:8000/overlay.html",
        f"--window-size={w},{h}",
        f"--window-position={x},{y}",
        "--user-data-dir=" + os.path.expanduser(r"~\AppData\Local\Friday_HUD_Profile")
    ]
    
    print(f"🚀 Launching 8K Standalone Desktop HUD App at ({x}, {y}) via {exe_path}...")
    subprocess.Popen(cmd)
    time.sleep(1.2)

    # Force Win32 Window Focus to Front
    ps_cmd = """
    $ws = New-Object -ComObject WScript.Shell
    $ws.AppActivate('Friday 8K Desktop Overlay')
    $ws.AppActivate('Friday 8K')
    $ws.AppActivate('Friday')
    """
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-Command", ps_cmd])
    except Exception:
        pass

if __name__ == "__main__":
    launch_8k_hud()
