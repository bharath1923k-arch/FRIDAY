"""Update native Windows desktop shortcut to launch Friday in Chrome App Mode."""
import os
import subprocess
from pathlib import Path

desktop = Path(os.path.expanduser("~")) / "Desktop"
shortcut_path = desktop / "Friday AI Voice Assistant.lnk"

chrome_paths = [
    Path(os.environ.get("ProgramFiles", "")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("ProgramFiles(x86)", "")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("LocalAppData", "")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
]

target_bin = None
for p in chrome_paths:
    if p.exists():
        target_bin = str(p)
        break

if not target_bin:
    target_bin = "http://127.0.0.1:8000"
    args = ""
else:
    args = "--app=http://127.0.0.1:8000"

ps_script = f"""
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut('{shortcut_path}')
$Shortcut.TargetPath = '{target_bin}'
$Shortcut.Arguments = '{args}'
$Shortcut.Hotkey = 'CTRL+ALT+F'
$Shortcut.Description = 'Launch Friday AI Voice Assistant'
$Shortcut.Save()
"""

try:
    res = subprocess.run(["powershell", "-Command", ps_script], capture_output=True, text=True)
    if res.returncode == 0:
        print(f"Successfully updated Desktop Shortcut with CTRL+ALT+F hotkey: {target_bin} {args}")
    else:
        print(f"PowerShell error: {res.stderr}")
except Exception as e:
    print(f"Error creating shortcut: {e}")
