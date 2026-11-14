"""Locate Chrome and Edge executables on Windows and test standalone App mode."""
import os
import subprocess
from pathlib import Path

possible_paths = [
    Path(os.environ.get("ProgramFiles", "")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("ProgramFiles(x86)", "")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("LocalAppData", "")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
    Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe",
]

found_browser = None
for p in possible_paths:
    if p.exists():
        found_browser = str(p)
        print(f"FOUND BROWSER: {found_browser}")
        break

if found_browser:
    print(f"Launching Friday Standalone App Window via: {found_browser}")
    subprocess.Popen([found_browser, "--app=http://127.0.0.1:8000"])
else:
    print("No direct Chrome/Edge executable path found, using default start command.")
    os.system("start http://127.0.0.1:8000")
