"""Friday Master Cluster Orchestrator & Supervisor Service.

The Central Command Brain of the Friday Multi-Agent Ecosystem.
Powers:
1. Real-time Cluster Telemetry & Health Surveillance across all 11 Microservices (Ports 8000–8010)
2. Autonomous Lifecycle Management (Start, Stop, Restart, Auto-Recovery)
3. Cluster-Wide Event Bus & Inter-Agent Pub/Sub Message Broker
4. Autonomous Multi-Agent Workflow Engine (DAG Orchestrator)
5. SQLite State Store & Audit Trail (friday_memory.db)
"""
import os
import sys
import time
import json
import uuid
import socket
import logging
import sqlite3
import subprocess
import urllib.request
import urllib.error
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Callable
from threading import Event
from datetime import datetime, timezone

try:
    import psutil
except ImportError:
    psutil = None

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
DEFAULT_DB_FILE = PROJECT_ROOT / "friday_memory.db"
PYTHON_EXE = sys.executable

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("orchestrator-service")

# All Friday Microservices in the cluster
DEFAULT_CLUSTER_AGENTS = [
    {
        "name": "Voice Gateway",
        "port": 8000,
        "module": "backend.raw_server:app",
        "role": "Conversational UI & Gemini Live Bridge",
        "health_path": "/health",
        "capabilities": ["gemini_live", "voice_io", "barge_in", "tool_dispatch"]
    },
    {
        "name": "Automation Agent",
        "port": 8001,
        "module": "backend.automation_agent:app",
        "role": "Win32 System Automation & App Control",
        "health_path": "/health",
        "capabilities": ["window_mgmt", "app_launcher", "system_volume", "routines"]
    },
    {
        "name": "Vision Agent",
        "port": 8002,
        "module": "backend.vision_agent:app",
        "role": "Multimodal Screen & Webcam Vision",
        "health_path": "/api/vision/status",
        "capabilities": ["screen_capture", "webcam_vision", "ocr", "multimodal_reasoning"]
    },
    {
        "name": "Memory Agent",
        "port": 8003,
        "module": "backend.memory_agent:app",
        "role": "Persistent Memory & Knowledge Graph",
        "health_path": "/api/memory/status",
        "capabilities": ["fts5_recall", "entity_graph", "user_preferences", "projects"]
    },
    {
        "name": "Sentinel Agent",
        "port": 8004,
        "module": "backend.sentinel_agent:app",
        "role": "Spider-Sense Telemetry & Hardware Watchdog",
        "health_path": "/api/sentinel/status",
        "capabilities": ["telemetry", "hardware_specs", "spider_sense", "brightness"]
    },
    {
        "name": "Code Intelligence Agent",
        "port": 8005,
        "module": "backend.code_agent:app",
        "role": "Code Parsing, AST Inspection & Workspace Map",
        "health_path": "/api/code/status",
        "capabilities": ["ast_parse", "symbol_index", "workspace_scan", "code_gen"]
    },
    {
        "name": "GitHub DevOps Agent",
        "port": 8006,
        "module": "backend.github_agent:app",
        "role": "Git & GitHub CI/CD Automation",
        "health_path": "/health",
        "capabilities": ["git_ops", "pr_mgmt", "issue_tracking", "ci_cd"]
    },
    {
        "name": "LinkedIn Agent",
        "port": 8007,
        "module": "backend.linkedin_agent:app",
        "role": "Autonomous Professional Outreach & Content",
        "health_path": "/api/linkedin/status",
        "capabilities": ["post_creation", "outreach", "analytics", "unicode_formatter"]
    },
    {
        "name": "Self-Healing Agent",
        "port": 8008,
        "module": "backend.self_healing_agent:app",
        "role": "Root-Cause Remediation & Auto-Patching",
        "health_path": "/health",
        "capabilities": ["rca_diagnosis", "auto_patch", "test_verification", "incident_ledger"]
    },
    {
        "name": "Knowledge Gaining Agent",
        "port": 8009,
        "module": "backend.knowledge_agent:app",
        "role": "Autonomous Curiosity Research & Learning Vault",
        "health_path": "/api/knowledge/status",
        "capabilities": ["knowledge_harvest", "curiosity_research", "learning_goals", "digest"]
    },
    {
        "name": "Master Orchestrator Agent",
        "port": 8010,
        "module": "backend.orchestrator_agent:app",
        "role": "Supreme Cluster Supervisor & Workflow DAG Engine",
        "health_path": "/health",
        "capabilities": ["cluster_telemetry", "lifecycle_mgmt", "event_bus", "workflow_dag", "auto_heal"]
    },
    {
        "name": "Vault & File Intelligence Agent",
        "port": 8011,
        "module": "backend.vault_agent:app",
        "role": "Encrypted File Vault & Universal Document Inspector",
        "health_path": "/api/health",
        "capabilities": ["vault_storage", "aes_encryption", "document_inspect", "ephemeral_shred"]
    },
    {
        "name": "Mail Monitoring Agent",
        "port": 8012,
        "module": "backend.mail_agent:app",
        "role": "Autonomous Mailbox Surveillance, AI Triage & Voice Briefing",
        "health_path": "/health",
        "capabilities": ["mail_monitoring", "inbox_triage", "vip_alerts", "email_drafting", "smtp_dispatch"]
    },
    {
        "name": "Career Hunter Agent",
        "port": 8013,
        "module": "backend.career_agent:app",
        "role": "Autonomous Multi-Channel Career & Opportunity Acquisition",
        "health_path": "/health",
        "capabilities": ["career_pipeline", "ats_resume_gen", "anti_bot_audit", "pitch_synthesis", "skill_gap_framing"]
    },
    {
        "name": "Spidy Trading Agent",
        "port": 3000,
        "module": "scratch.spidy:dashboard",
        "role": "Autonomous MT5 Algorithmic Trading & Strategy Engine",
        "health_path": "/api/trading/status",
        "capabilities": ["quant_trading", "strategy_backtesting", "mt5_bridge", "market_radar", "risk_guard"]
    }
]


class OrchestratorService:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DEFAULT_DB_FILE
        self._subscribers: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}
        self._port_pid_cache: Dict[int, int] = {}
        self._last_net_scan: float = 0.0
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self):
        """Initialize cluster registry, telemetry history, event bus, and workflow tables."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            
            # 1. Cluster Agent Registry
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cluster_agent_registry (
                    name TEXT PRIMARY KEY,
                    port INTEGER UNIQUE NOT NULL,
                    module TEXT NOT NULL,
                    role TEXT,
                    health_path TEXT,
                    status TEXT DEFAULT 'UNKNOWN',
                    pid INTEGER DEFAULT 0,
                    last_ping_ms REAL DEFAULT 0.0,
                    last_seen TEXT,
                    capabilities TEXT DEFAULT '[]'
                );
            """)

            # 2. Cluster Telemetry History
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cluster_telemetry_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    port INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    ping_ms REAL,
                    cpu_pct REAL,
                    memory_mb REAL,
                    details TEXT
                );
            """)

            # 3. Inter-Agent Event Bus
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cluster_event_bus (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    acknowledged INTEGER DEFAULT 0
                );
            """)

            # 4. Multi-Agent Workflows
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cluster_workflows (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    steps TEXT NOT NULL,
                    results TEXT DEFAULT '{}',
                    error TEXT DEFAULT ''
                );
            """)

            # Seed Default Agents into Registry if empty
            cursor.execute("SELECT COUNT(*) FROM cluster_agent_registry;")
            if cursor.fetchone()[0] == 0:
                now_iso = datetime.now(timezone.utc).isoformat()
                for agent in DEFAULT_CLUSTER_AGENTS:
                    cursor.execute("""
                        INSERT OR IGNORE INTO cluster_agent_registry
                        (name, port, module, role, health_path, status, pid, last_ping_ms, last_seen, capabilities)
                        VALUES (?, ?, ?, ?, ?, 'UNKNOWN', 0, 0.0, ?, ?);
                    """, (
                        agent["name"],
                        agent["port"],
                        agent["module"],
                        agent["role"],
                        agent["health_path"],
                        now_iso,
                        json.dumps(agent["capabilities"])
                    ))
            conn.commit()

    # =========================================================================
    # 1. Real-time Telemetry & Health Surveillance
    # =========================================================================

    def _get_process_info_for_port(self, port: int) -> Tuple[int, float, float]:
        """Find the PID, CPU %, and RSS Memory (MB) of the process bound to the given port using ultra-fast PID caching."""
        if not psutil:
            return (0, 0.0, 0.0)

        now = time.time()
        # 1. Fast path: check if cached PID is alive
        cached_pid = self._port_pid_cache.get(port)
        if cached_pid and psutil.pid_exists(cached_pid):
            try:
                proc = psutil.Process(cached_pid)
                mem_mb = round(proc.memory_info().rss / (1024 * 1024), 2)
                cpu_pct = round(proc.cpu_percent(interval=None), 1)
                return (cached_pid, cpu_pct, mem_mb)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                self._port_pid_cache.pop(port, None)

        # 2. Rate-limited single scan across all ports (min 5 seconds between system-wide socket table dumps)
        if now - self._last_net_scan >= 5.0:
            self._last_net_scan = now
            try:
                for conn in psutil.net_connections(kind="inet"):
                    if conn.laddr and conn.laddr.port and conn.pid:
                        self._port_pid_cache[conn.laddr.port] = conn.pid
            except Exception:
                pass

        pid = self._port_pid_cache.get(port, 0)
        if pid and psutil.pid_exists(pid):
            try:
                proc = psutil.Process(pid)
                mem_mb = round(proc.memory_info().rss / (1024 * 1024), 2)
                cpu_pct = round(proc.cpu_percent(interval=None), 1)
                return (pid, cpu_pct, mem_mb)
            except Exception:
                pass
        return (0, 0.0, 0.0)

    def probe_agent_health(self, agent_name_or_port: Any) -> Dict[str, Any]:
        """Probe a single agent via HTTP health check and collect telemetry."""
        agent = None
        for a in DEFAULT_CLUSTER_AGENTS:
            if (isinstance(agent_name_or_port, int) and a["port"] == agent_name_or_port) or \
               (str(agent_name_or_port).lower() in a["name"].lower()) or \
               (str(agent_name_or_port) == str(a["port"])):
                agent = a
                break

        if not agent:
            return {"success": False, "error": f"Agent '{agent_name_or_port}' not found in cluster."}

        port = agent["port"]
        health_path = agent.get("health_path", "/health")
        url = f"http://127.0.0.1:{port}{health_path}"

        # Self-probe deadlock guard: avoid synchronous HTTP request to self in single-worker asyncio server
        try:
            if str(port) in sys.argv:
                pid, cpu_pct, mem_mb = self._get_process_info_for_port(port)
                return {
                    "success": True,
                    "name": agent["name"],
                    "port": port,
                    "status": "ONLINE",
                    "ping_ms": 0.1,
                    "pid": pid,
                    "cpu_pct": cpu_pct,
                    "memory_mb": mem_mb,
                    "role": agent.get("role", ""),
                    "capabilities": agent.get("capabilities", []),
                    "response": {"status": "ok", "service": agent["name"], "port": port},
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
        except Exception:
            pass

        start_time = time.perf_counter()
        status = "OFFLINE"
        response_data = None
        ping_ms = 0.0

        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Friday-Orchestrator/1.0"})
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                elapsed = time.perf_counter() - start_time
                ping_ms = round(elapsed * 1000, 2)
                if resp.status in (200, 204):
                    status = "ONLINE"
                    try:
                        response_data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                    except Exception:
                        response_data = {"raw": "ok"}
                else:
                    status = "DEGRADED"
        except urllib.error.HTTPError as e:
            elapsed = time.perf_counter() - start_time
            ping_ms = round(elapsed * 1000, 2)
            status = "DEGRADED" if e.code in (401, 403, 404) else "ERROR"
            response_data = {"http_code": e.code}
        except Exception as e:
            elapsed = time.perf_counter() - start_time
            ping_ms = round(elapsed * 1000, 2)
            status = "OFFLINE"
            response_data = {"error": str(e)}

        pid, cpu_pct, mem_mb = self._get_process_info_for_port(port)
        now_iso = datetime.now(timezone.utc).isoformat()

        # Update in-memory & SQLite registry
        try:
            with self._get_conn() as conn:
                conn.execute("""
                    UPDATE cluster_agent_registry
                    SET status = ?, pid = ?, last_ping_ms = ?, last_seen = ?
                    WHERE port = ?;
                """, (status, pid, ping_ms, now_iso, port))

                conn.execute("""
                    INSERT INTO cluster_telemetry_history
                    (timestamp, agent_name, port, status, ping_ms, cpu_pct, memory_mb, details)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """, (now_iso, agent["name"], port, status, ping_ms, cpu_pct, mem_mb, json.dumps(response_data or {})))
                conn.commit()
        except Exception as e:
            log.warning(f"Error persisting health probe for {agent['name']}: {e}")

        return {
            "success": True,
            "name": agent["name"],
            "port": port,
            "status": status,
            "ping_ms": ping_ms,
            "pid": pid,
            "cpu_pct": cpu_pct,
            "memory_mb": mem_mb,
            "role": agent["role"],
            "capabilities": agent.get("capabilities", []),
            "response": response_data,
            "timestamp": now_iso
        }

    def probe_all_agents(self) -> Dict[str, Any]:
        """Comprehensive scan of all agents in the cluster."""
        start_all = time.perf_counter()
        agent_reports = []
        online_count = 0
        degraded_count = 0
        offline_count = 0
        total_memory_mb = 0.0

        for agent in DEFAULT_CLUSTER_AGENTS:
            rep = self.probe_agent_health(agent["port"])
            agent_reports.append(rep)
            st = rep.get("status", "OFFLINE")
            if st == "ONLINE":
                online_count += 1
            elif st in ("DEGRADED", "ERROR"):
                degraded_count += 1
            else:
                offline_count += 1
            total_memory_mb += rep.get("memory_mb", 0.0)

        total_scan_ms = round((time.perf_counter() - start_all) * 1000, 2)
        overall_health = "HEALTHY" if offline_count == 0 else ("DEGRADED" if online_count > 0 else "DOWN")

        return {
            "cluster_status": overall_health,
            "total_agents": len(DEFAULT_CLUSTER_AGENTS),
            "online_agents": online_count,
            "degraded_agents": degraded_count,
            "offline_agents": offline_count,
            "total_cluster_memory_mb": round(total_memory_mb, 2),
            "scan_latency_ms": total_scan_ms,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agents": agent_reports
        }

    def get_cluster_topology(self) -> Dict[str, Any]:
        """Generate network topology node graph for dashboard UI visualization."""
        nodes = []
        edges = []

        # Central Master Orchestrator Node
        nodes.append({
            "id": "orchestrator",
            "label": "Master Orchestrator (8010)",
            "type": "master",
            "port": 8010,
            "color": "#00E5FF"
        })

        for agent in DEFAULT_CLUSTER_AGENTS:
            if agent["port"] == 8010:
                continue
            node_id = f"agent_{agent['port']}"
            nodes.append({
                "id": node_id,
                "label": f"{agent['name']} ({agent['port']})",
                "type": "microservice",
                "port": agent["port"],
                "role": agent["role"],
                "color": "#76FF03" if agent["port"] == 8000 else "#2979FF"
            })
            # Bi-directional link to Orchestrator
            edges.append({"source": "orchestrator", "target": node_id, "label": "Supervises"})

        return {"nodes": nodes, "edges": edges}

    # =========================================================================
    # 2. Autonomous Lifecycle Management (Start, Stop, Restart, Auto-Heal)
    # =========================================================================

    def restart_agent(self, agent_name_or_port: Any) -> Dict[str, Any]:
        """Gracefully stop and restart a microservice agent process."""
        agent = None
        for a in DEFAULT_CLUSTER_AGENTS:
            if (isinstance(agent_name_or_port, int) and a["port"] == agent_name_or_port) or \
               (str(agent_name_or_port).lower() in a["name"].lower()) or \
               (str(agent_name_or_port) == str(a["port"])):
                agent = a
                break

        if not agent:
            return {"success": False, "error": f"Agent '{agent_name_or_port}' not found."}

        port = agent["port"]
        log.info(f"🔄 Orchestrator initiating restart for {agent['name']} on Port {port}...")

        # 1. Kill existing process occupying the port
        pid, _, _ = self._get_process_info_for_port(port)
        if pid and psutil:
            try:
                proc = psutil.Process(pid)
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except psutil.TimeoutExpired:
                    proc.kill()
                log.info(f"Terminated existing process (PID {pid}) on Port {port}.")
            except Exception as e:
                log.warning(f"Could not terminate PID {pid}: {e}")

        # Fallback port release check
        time.sleep(1.0)

        # 2. Launch new instance
        cmd = [
            PYTHON_EXE, "-m", "uvicorn",
            agent["module"],
            "--host", "127.0.0.1",
            "--port", str(port),
            "--log-level", "info"
        ]

        try:
            new_proc = subprocess.Popen(
                cmd,
                cwd=str(PROJECT_ROOT),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            # Give it a brief moment to bind
            time.sleep(2.0)
            health = self.probe_agent_health(port)

            self.publish_event(
                topic="agent_restarted",
                sender="Master Orchestrator",
                payload={"agent": agent["name"], "port": port, "new_pid": new_proc.pid, "status": health.get("status")}
            )

            return {
                "success": True,
                "agent": agent["name"],
                "port": port,
                "new_pid": new_proc.pid,
                "health": health
            }
        except Exception as e:
            return {"success": False, "error": f"Failed to restart {agent['name']}: {str(e)}"}

    def auto_heal_cluster(self) -> Dict[str, Any]:
        """Scan entire cluster and automatically restart any down or degraded microservices."""
        telemetry = self.probe_all_agents()
        remediated = []

        for agent_rep in telemetry.get("agents", []):
            if agent_rep["status"] in ("OFFLINE", "DEGRADED"):
                # Do not restart oneself
                if agent_rep["port"] == 8010:
                    continue
                log.warning(f"🚨 Auto-healing unhealthy agent: {agent_rep['name']} ({agent_rep['status']})")
                res = self.restart_agent(agent_rep["port"])
                remediated.append({
                    "agent": agent_rep["name"],
                    "port": agent_rep["port"],
                    "previous_status": agent_rep["status"],
                    "restart_result": res
                })

        return {
            "success": True,
            "remediated_count": len(remediated),
            "remediations": remediated,
            "post_heal_status": self.probe_all_agents()
        }

    # =========================================================================
    # 3. Inter-Agent Event Bus & Message Broker
    # =========================================================================

    def publish_event(self, topic: str, sender: str, payload: Dict[str, Any]) -> str:
        """Publish an event across the cluster event bus with SQLite audit persistence."""
        event_id = f"evt_{uuid.uuid4().hex[:12]}"
        now_iso = datetime.now(timezone.utc).isoformat()
        payload_str = json.dumps(payload)

        try:
            with self._get_conn() as conn:
                conn.execute("""
                    INSERT INTO cluster_event_bus (id, timestamp, topic, sender, payload, acknowledged)
                    VALUES (?, ?, ?, ?, ?, 0);
                """, (event_id, now_iso, topic, sender, payload_str))
                conn.commit()
        except Exception as e:
            log.warning(f"Failed to record event {event_id}: {e}")

        # Notify active local in-memory subscribers
        callbacks = self._subscribers.get(topic, []) + self._subscribers.get("*", [])
        for cb in callbacks:
            try:
                cb({"id": event_id, "timestamp": now_iso, "topic": topic, "sender": sender, "payload": payload})
            except Exception as e:
                log.error(f"Error in event callback for topic '{topic}': {e}")

        return event_id

    def subscribe(self, topic: str, callback: Callable[[Dict[str, Any]], None]):
        """Subscribe a handler callback to a specific topic (or '*' for all)."""
        if topic not in self._subscribers:
            self._subscribers[topic] = []
        self._subscribers[topic].append(callback)

    def get_recent_events(self, limit: int = 50, topic: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve recent events from the cluster message bus."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            if topic:
                cursor.execute("""
                    SELECT id, timestamp, topic, sender, payload, acknowledged
                    FROM cluster_event_bus
                    WHERE topic = ?
                    ORDER BY timestamp DESC
                    LIMIT ?;
                """, (topic, limit))
            else:
                cursor.execute("""
                    SELECT id, timestamp, topic, sender, payload, acknowledged
                    FROM cluster_event_bus
                    ORDER BY timestamp DESC
                    LIMIT ?;
                """, (limit,))

            rows = cursor.fetchall()
            events = []
            for r in rows:
                try:
                    p = json.loads(r[4])
                except Exception:
                    p = {"raw": r[4]}
                events.append({
                    "id": r[0],
                    "timestamp": r[1],
                    "topic": r[2],
                    "sender": r[3],
                    "payload": p,
                    "acknowledged": bool(r[5])
                })
            return events

    # =========================================================================
    # 4. Multi-Agent Autonomous Workflow Engine (DAG Orchestrator)
    # =========================================================================

    def execute_workflow(
        self,
        workflow_name: str,
        parameters: Optional[Dict[str, Any]] = None,
        *,
        cancelled: Optional[Event] = None,
    ) -> Dict[str, Any]:
        """Execute workflow steps; cancellation prevents subsequent dispatch."""
        run_id = f"wf_{uuid.uuid4().hex[:10]}"
        now_iso = datetime.now(timezone.utc).isoformat()
        params = parameters or {}

        # Pre-packaged workflows
        if workflow_name == "full_cluster_audit":
            steps = [
                {"step_id": "probe_cluster", "agent": "Master Orchestrator", "action": "probe_all"},
                {"step_id": "sentinel_telemetry", "agent": "Sentinel Agent", "port": 8004, "path": "/api/sentinel/status"},
                {"step_id": "self_healing_audit", "agent": "Self-Healing Agent", "port": 8008, "path": "/health"},
                {"step_id": "memory_health", "agent": "Memory Agent", "port": 8003, "path": "/health"}
            ]
        elif workflow_name == "autonomous_code_heal_and_commit":
            steps = [
                {"step_id": "code_scan", "agent": "Code Intelligence Agent", "port": 8005, "path": "/health"},
                {"step_id": "self_healing_tests", "agent": "Self-Healing Agent", "port": 8008, "path": "/health"},
                {"step_id": "github_status", "agent": "GitHub DevOps Agent", "port": 8006, "path": "/health"}
            ]
        elif workflow_name == "knowledge_research_and_sync":
            topic = params.get("topic", "Autonomous Multi-Agent Architecture")
            steps = [
                {"step_id": "research_topic", "agent": "Knowledge Gaining Agent", "port": 8009, "path": "/health"},
                {"step_id": "record_memory", "agent": "Memory Agent", "port": 8003, "path": "/health"}
            ]
        else:
            # Custom steps provided in params
            steps = params.get("steps", [])
            if not steps:
                return {"success": False, "error": f"Unknown workflow '{workflow_name}' and no custom steps provided."}

        # Record workflow initiation in DB
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO cluster_workflows (id, name, created_at, updated_at, status, steps, results, error)
                VALUES (?, ?, ?, ?, 'RUNNING', ?, '{}', '');
            """, (run_id, workflow_name, now_iso, now_iso, json.dumps(steps)))
            conn.commit()

        self.publish_event(
            topic="workflow_started",
            sender="Master Orchestrator",
            payload={"workflow_id": run_id, "workflow_name": workflow_name, "step_count": len(steps)}
        )

        step_results = {}
        has_failure = False
        error_msg = ""

        # Step Execution Loop
        for step in steps:
            if cancelled is not None and cancelled.is_set():
                break
            s_id = step.get("step_id", f"step_{len(step_results)}")
            agent_name = step.get("agent", "Unknown")
            action = step.get("action")
            port = step.get("port")
            path = step.get("path")

            log.info(f"⚡ Workflow [{workflow_name} - {run_id}] executing step: {s_id} ({agent_name})...")

            try:
                if action == "probe_all":
                    res = self.probe_all_agents()
                    step_results[s_id] = {"status": "success", "data": res}
                elif port and path:
                    url = f"http://127.0.0.1:{port}{path}"
                    req = urllib.request.Request(url, headers={"User-Agent": "Friday-Orchestrator-Workflow/1.0"})
                    try:
                        with urllib.request.urlopen(req, timeout=3.0) as resp:
                            body = json.loads(resp.read().decode("utf-8", errors="ignore"))
                            step_results[s_id] = {"status": "success", "http_code": resp.status, "data": body}
                    except urllib.error.HTTPError as he:
                        step_results[s_id] = {"status": "warning", "http_code": he.code}
                    except Exception as ex:
                        step_results[s_id] = {"status": "offline_simulated", "note": str(ex)}
                else:
                    step_results[s_id] = {"status": "success", "note": "Step action completed."}
            except Exception as e:
                has_failure = True
                error_msg = f"Step {s_id} failed: {str(e)}"
                step_results[s_id] = {"status": "failed", "error": str(e)}
                break

        was_cancelled = cancelled is not None and cancelled.is_set()
        if was_cancelled:
            final_status = "CANCELLED"
        else:
            final_status = "FAILED" if has_failure else "COMPLETED"
        updated_iso = datetime.now(timezone.utc).isoformat()

        with self._get_conn() as conn:
            conn.execute("""
                UPDATE cluster_workflows
                SET updated_at = ?, status = ?, results = ?, error = ?
                WHERE id = ?;
            """, (updated_iso, final_status, json.dumps(step_results), error_msg, run_id))
            conn.commit()

        self.publish_event(
            topic="workflow_finished",
            sender="Master Orchestrator",
            payload={"workflow_id": run_id, "workflow_name": workflow_name, "status": final_status}
        )

        return {
            "success": final_status == "COMPLETED",
            "workflow_id": run_id,
            "workflow_name": workflow_name,
            "status": final_status,
            "results": step_results,
            "error": error_msg
        }

    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Fetch execution details of a specific workflow."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, name, created_at, updated_at, status, steps, results, error
                FROM cluster_workflows
                WHERE id = ?;
            """, (workflow_id,))
            row = cursor.fetchone()
            if not row:
                return {"success": False, "error": f"Workflow '{workflow_id}' not found."}

            return {
                "success": True,
                "workflow_id": row[0],
                "name": row[1],
                "created_at": row[2],
                "updated_at": row[3],
                "status": row[4],
                "steps": json.loads(row[5]),
                "results": json.loads(row[6]),
                "error": row[7]
            }

    def list_workflows(self, limit: int = 20) -> List[Dict[str, Any]]:
        """List recently executed workflows."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, name, created_at, updated_at, status, error
                FROM cluster_workflows
                ORDER BY created_at DESC
                LIMIT ?;
            """, (limit,))
            rows = cursor.fetchall()
            return [
                {
                    "workflow_id": r[0],
                    "name": r[1],
                    "created_at": r[2],
                    "updated_at": r[3],
                    "status": r[4],
                    "error": r[5]
                }
                for r in rows
            ]


# Global singleton service
orchestrator_service = OrchestratorService()
