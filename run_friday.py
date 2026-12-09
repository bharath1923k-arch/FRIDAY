"""Master Multi-Agent Cluster Launcher for Friday AI Voice Assistant.

Launches and orchestrates all 12 specialized microservices:
  - Port 8000: Voice Agent Gateway (raw_server.py)
  - Port 8001: Automation Agent (automation_agent.py)
  - Port 8002: Vision & Multimodal Agent (vision_agent.py)
  - Port 8003: Memory & Context Agent (memory_agent.py)
  - Port 8004: Spider-Sense Sentinel Agent (sentinel_agent.py)
  - Port 8005: Code Intelligence Agent (code_agent.py)
  - Port 8006: GitHub DevOps Agent (github_agent.py)
  - Port 8007: LinkedIn Creator Agent (linkedin_agent.py)
  - Port 8008: Self-Healing Agent (self_healing_agent.py)
  - Port 8009: Knowledge Gaining Agent (knowledge_agent.py)
  - Port 8010: Master Orchestrator Agent (orchestrator_agent.py)
  - Port 8011: Encrypted Vault Agent (vault_agent.py)
"""
import os
import sys
import time
import subprocess
import signal
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent
venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
PYTHON_EXE = str(venv_python) if venv_python.exists() else sys.executable

AGENTS = [
    {"name": "Automation Agent", "port": 8001, "module": "backend.automation_agent:app"},
    {"name": "Vision Agent", "port": 8002, "module": "backend.vision_agent:app"},
    {"name": "Memory Agent", "port": 8003, "module": "backend.memory_agent:app"},
    {"name": "Sentinel Agent", "port": 8004, "module": "backend.sentinel_agent:app"},
    {"name": "Code Intelligence Agent", "port": 8005, "module": "backend.code_agent:app"},
    {"name": "GitHub DevOps Agent", "port": 8006, "module": "backend.github_agent:app"},
    {"name": "LinkedIn Agent", "port": 8007, "module": "backend.linkedin_agent:app"},
    {"name": "Self-Healing Agent", "port": 8008, "module": "backend.self_healing_agent:app"},
    {"name": "Knowledge Gaining Agent", "port": 8009, "module": "backend.knowledge_agent:app"},
    {"name": "Master Orchestrator Agent", "port": 8010, "module": "backend.orchestrator_agent:app"},
    {"name": "Vault & File Intelligence Agent", "port": 8011, "module": "backend.vault_agent:app"},
    {"name": "Mail Monitoring Agent", "port": 8012, "module": "backend.mail_agent:app"},
    {"name": "Career Hunter Agent", "port": 8013, "module": "backend.career_agent:app"},
    {"name": "Voice Gateway", "port": 8000, "module": "backend.raw_server:app"},
]

from backend.tunnel_service import start_tunnel, stop_tunnel

processes = []
enable_remote_tunnel = False

import socket

def is_port_in_use(port: int) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.3)
            return s.connect_ex(("127.0.0.1", port)) == 0
    except Exception:
        return False

def start_agent(agent):
    if is_port_in_use(agent["port"]):
        print(f"ℹ️ Port {agent['port']} is already bound/active for {agent['name']}. Skipping duplicate spawn.")
        return None

    host_to_use = "0.0.0.0" if agent["port"] == 8000 else "127.0.0.1"
    cmd = [
        PYTHON_EXE, "-m", "uvicorn",
        agent["module"],
        "--host", host_to_use,
        "--port", str(agent["port"]),
        "--log-level", "info"
    ]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(PROJECT_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    print(f"🚀 Launching {agent['name']} on http://127.0.0.1:{agent['port']}...")
    try:
        return subprocess.Popen(cmd, cwd=str(PROJECT_ROOT), env=env)
    except OSError as error:
        print(f"Unable to start {agent['name']}: {error}")
        return None

def shutdown(signum=None, frame=None):
    print("\n🛑 Shutting down Friday Multi-Agent Cluster...")
    if enable_remote_tunnel:
        stop_tunnel()
    for proc, agent in processes:
        if proc is not None:
            try:
                print(f"  Stopping {agent['name']} (PID {proc.pid})...")
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
    print("✨ All agents safely terminated.")
    sys.exit(0)

def main():
    global enable_remote_tunnel
    if "--remote" in sys.argv or "--tunnel" in sys.argv:
        enable_remote_tunnel = True
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print("==================================================")
    print("🛡️ FRIDAY MULTI-AGENT CLUSTER ORCHESTRATOR STARTUP")
    print("==================================================")

    for agent in AGENTS:
        proc = start_agent(agent)
        processes.append((proc, agent))
        time.sleep(0.35)  # staggered startup to prevent port collisions

    print("\n✅ Friday service startup attempted.")
    print("  👉 Open http://127.0.0.1:8000 in your browser to interact with Friday.\n")

    if enable_remote_tunnel and not any(
        agent["port"] == 8000 and proc is not None and proc.poll() is None
        for proc, agent in processes
    ):
        print("Remote tunnel skipped because this launcher did not start the voice gateway.")
        enable_remote_tunnel = False
    if enable_remote_tunnel:
        print("🌐 Initializing Cloudflare Remote Mobile Tunnel...")
        start_tunnel(8000)
    else:
        print("💡 Pro-Tip: Run with 'python run_friday.py --remote' or 'python start_mobile_access.py' to access Spidy from mobile from anywhere!\n")

    restart_tracker = {}

    try:
        while True:
            now = time.time()
            for idx, item in enumerate(processes):
                proc, agent = item
                port = agent["port"]
                
                # If process was skipped because port was already active
                if proc is None:
                    if not is_port_in_use(port):
                        print(f"⚠️ Port {port} for {agent['name']} went dark. Launching...")
                        new_proc = start_agent(agent)
                        processes[idx] = (new_proc, agent)
                    continue

                retcode = proc.poll()
                if retcode is not None:
                    # Exponential backoff check
                    tracker = restart_tracker.setdefault(port, {"count": 0, "last": 0.0})
                    if is_port_in_use(port):
                        # Another worker or instance is servicing the port
                        processes[idx] = (None, agent)
                        continue

                    # Rate limit: max 4 restarts with backoff (5s, 15s, 45s)
                    backoff = min(60, 5 * (2 ** min(tracker["count"], 3)))
                    if now - tracker["last"] < backoff:
                        continue

                    tracker["count"] += 1
                    tracker["last"] = now
                    print(f"⚠️ Warning: {agent['name']} exited with code {retcode}. Restarting (attempt {tracker['count']}, backoff {backoff}s)...")
                    new_proc = start_agent(agent)
                    processes[idx] = (new_proc, agent)
            time.sleep(4.0)
    except KeyboardInterrupt:
        shutdown()

if __name__ == "__main__":
    main()
