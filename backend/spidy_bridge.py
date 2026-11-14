"""Spidy AI Quant Trading Agent Bridge for Friday Voice Assistant.

Interfaces with the Spidy AI Ecosystem located at:
C:\\Users\\bhara\\.gemini\\antigravity\\scratch\\spidy

Manages:
- Subprocess lifecycle (detached background services)
- Health and port monitoring (3000 Next.js, 5000 Node relay, 5001 AI brain, 8000/8888 MT5 bridge)
- Desktop App / Browser launching with Chrome/Edge standalone app flags
- Safe targeted process termination (protects Friday's core server)
- Strategy and risk configuration synchronization
"""
import os
import sys
import json
import time
import socket
import logging
import subprocess
import webbrowser
from pathlib import Path
from typing import Dict, Any, Optional

log = logging.getLogger("spidy-bridge")

SPIDY_DIR = Path(r"C:\Users\bhara\.gemini\antigravity\scratch\spidy")
SETTINGS_FILE = SPIDY_DIR / "server_settings.json"
DETACHED_LAUNCHER = SPIDY_DIR / "run_spidy_detached.ps1"
FRONTEND_OUT_DIR = SPIDY_DIR / "Frontend_Dashboard" / "dashboard_app" / "out"
DASHBOARD_URL = "http://localhost:3000/?v=2"

# Port mapping for Spidy ecosystem
SPIDY_PORTS = {
    "dashboard": 3000,
    "relay": 5000,
    "brain": 5001,
    "bridge": 8000,
    "bridge_alt": 8888,
}


def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
    """Check if a network port is actively accepting connections."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.3)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False


def get_spidy_settings() -> Dict[str, Any]:
    """Load configuration settings from server_settings.json."""
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log.warning(f"Failed to read Spidy server_settings.json: {e}")
    return {
        "active_strategy_type": "SCALPING",
        "mode": "CONSERVATIVE",
        "auto_trade_enabled": True,
        "max_daily_loss": 50.0,
        "auto_secure": {"enabled": True, "threshold": 1.0}
    }


def update_spidy_strategy(strategy_type: str) -> Dict[str, Any]:
    """Update active strategy type (SCALPING, SWING, POSITION)."""
    settings = get_spidy_settings()
    st = strategy_type.upper().strip()
    if st in ("SCALPING", "SWING", "POSITION"):
        settings["active_strategy_type"] = st
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=4)
            return {"success": True, "active_strategy": st, "settings": settings}
        except Exception as e:
            return {"success": False, "error": str(e)}
    return {"success": False, "error": f"Invalid strategy type: {strategy_type}"}


def get_spidy_status() -> Dict[str, Any]:
    """Return status of all Spidy microservices and ports."""
    dashboard_live = is_port_open(SPIDY_PORTS["dashboard"])
    relay_live = is_port_open(SPIDY_PORTS["relay"])
    brain_live = is_port_open(SPIDY_PORTS["brain"])
    bridge_live = is_port_open(SPIDY_PORTS["bridge"]) or is_port_open(SPIDY_PORTS["bridge_alt"])

    any_active = dashboard_live or relay_live or brain_live or bridge_live
    all_active = dashboard_live and relay_live and brain_live and bridge_live

    return {
        "installed": SPIDY_DIR.exists(),
        "spidy_dir": str(SPIDY_DIR),
        "online": any_active,
        "fully_operational": all_active,
        "ports": {
            "dashboard_3000": dashboard_live,
            "relay_5000": relay_live,
            "brain_5001": brain_live,
            "bridge_8000": bridge_live,
        },
        "url": DASHBOARD_URL,
        "static_available": FRONTEND_OUT_DIR.exists(),
        "settings": get_spidy_settings()
    }


def open_spidy_window(url: str = DASHBOARD_URL) -> bool:
    """Launch the Spidy UI in a standalone desktop browser window."""
    try:
        # 1. Try Google Chrome in App Mode
        chrome_dirs = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe",
            Path(os.environ.get("LocalAppData", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        ]
        for c in chrome_dirs:
            if c.exists():
                subprocess.Popen([str(c), f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                log.info(f"Launched Spidy window in Chrome app mode: {c}")
                return True

        # 2. Try Microsoft Edge in App Mode
        edge_dirs = [
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        ]
        for e in edge_dirs:
            if e.exists():
                subprocess.Popen([str(e), f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                log.info(f"Launched Spidy window in Edge app mode: {e}")
                return True

        # 3. Fallback to default system browser
        webbrowser.open(url)
        log.info(f"Launched Spidy in default browser: {url}")
        return True
    except Exception as ex:
        log.warning(f"Error opening Spidy window: {ex}")
        try:
            webbrowser.open(url)
            return True
        except Exception:
            return False


def launch_spidy(open_window: bool = True) -> Dict[str, Any]:
    """Start Spidy detached background services if not running and open the UI window."""
    if not SPIDY_DIR.exists():
        return {"success": False, "error": f"Spidy directory not found at {SPIDY_DIR}"}

    dashboard_running = is_port_open(SPIDY_PORTS["dashboard"])

    if not dashboard_running:
        log.info("Spidy dashboard is not yet running on port 3000. Launching detached services...")
        if DETACHED_LAUNCHER.exists():
            try:
                cmd = [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy", "Bypass",
                    "-File", str(DETACHED_LAUNCHER)
                ]
                subprocess.Popen(
                    cmd,
                    cwd=str(SPIDY_DIR),
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                log.info(f"Executed {DETACHED_LAUNCHER} successfully.")
            except Exception as e:
                log.error(f"Failed to execute run_spidy_detached.ps1: {e}")
                # Fallback to direct npm run dev
                try:
                    frontend_dir = SPIDY_DIR / "Frontend_Dashboard" / "dashboard_app"
                    subprocess.Popen(
                        ["cmd.exe", "/c", "npm run dev"],
                        cwd=str(frontend_dir),
                        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                    )
                except Exception as fe:
                    log.error(f"Fallback launch failed: {fe}")
        else:
            # Fallback direct script
            frontend_dir = SPIDY_DIR / "Frontend_Dashboard" / "dashboard_app"
            subprocess.Popen(
                ["cmd.exe", "/c", "npm run dev"],
                cwd=str(frontend_dir),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )

    # Launch desktop application window
    window_opened = False
    if open_window:
        window_opened = open_spidy_window(DASHBOARD_URL)

    return {
        "success": True,
        "message": "Spidy AI Trading Agent launched successfully.",
        "was_already_running": dashboard_running,
        "window_opened": window_opened,
        "url": DASHBOARD_URL,
        "static_url": "/trading-static/index.html",
        "settings": get_spidy_settings()
    }


def stop_spidy() -> Dict[str, Any]:
    """Safely terminate Spidy processes while leaving Friday's core server untouched."""
    stopped = []
    # Stop processes on ports 3000, 5000, 5001 safely via PowerShell
    ps_cmd = """
    $ports = @(3000, 5000, 5001)
    foreach ($p in $ports) {
        $conns = Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue
        foreach ($c in $conns) {
            $pidToKill = $c.OwningProcess
            if ($pidToKill -and $pidToKill -ne $PID) {
                Stop-Process -Id $pidToKill -Force -ErrorAction SilentlyContinue
                Write-Output "Killed PID $pidToKill on Port $p"
            }
        }
    }
    # Stop background node processes in spidy directory
    Get-WmiObject Win32_Process -Filter "Name='node.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like '*dashboard_app*' -or $_.CommandLine -like '*backend_api*' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    """
    try:
        res = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=10
        )
        return {"success": True, "message": "Spidy services safely stopped.", "output": res.stdout.strip()}
    except Exception as e:
        return {"success": False, "error": str(e)}


spidy_bridge = {
    "get_status": get_spidy_status,
    "launch": launch_spidy,
    "stop": stop_spidy,
    "update_strategy": update_spidy_strategy,
    "open_window": open_spidy_window,
    "is_port_open": is_port_open,
    "SPIDY_DIR": SPIDY_DIR,
    "FRONTEND_OUT_DIR": FRONTEND_OUT_DIR,
}
