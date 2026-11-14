"""Friday Self-Healing Sentinel & Root-Cause Remediation Agent Microservice.

Runs as a dedicated local daemon on http://127.0.0.1:8008 handling:
- Real-time exception diagnosis & RCA parsing
- Autonomous multi-playbook remediation (Syntax, Dependencies, Port Conflicts, SQLite Locks, Git)
- Self-test audits & automated verification
- Incident ledger tracking & rollback management
- REST IPC routing for the Friday Multi-Agent Cluster
"""
import sys
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.self_healing_service import self_healing_service
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("self-healing-agent")

app = FastAPI(title="Friday Self-Healing Sentinel Agent", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Request Models
class DiagnoseRequest(BaseModel):
    error_text: str
    context: Optional[Dict[str, Any]] = None


class HealRequest(BaseModel):
    error_text: str
    auto_apply: Optional[bool] = True
    context: Optional[Dict[str, Any]] = None


class PatchRequest(BaseModel):
    file_path: str
    error_line: Optional[int] = None
    error_msg: Optional[str] = ""
    proposed_patch: Optional[str] = None


class DependencyRequest(BaseModel):
    package_name: str
    ecosystem: Optional[str] = "python"


class PortRequest(BaseModel):
    port: Optional[int] = None


class RollbackRequest(BaseModel):
    incident_id: str


class ResurrectRequest(BaseModel):
    port_or_name: Union[int, str]


class GitMedicRequest(BaseModel):
    action: Optional[str] = "heal_locks"


class ChaosTestRequest(BaseModel):
    scenario: Optional[str] = "all"


class PreflightLintRequest(BaseModel):
    file_path: Optional[str] = None


class VoiceAlertRequest(BaseModel):
    category: str
    details: Optional[Dict[str, Any]] = None


class ToolExecutionRequest(BaseModel):
    name: str
    args: Optional[Dict[str, Any]] = {}


# REST Endpoints
@app.get("/")
async def root():
    return {
        "status": "online",
        "agent": "Friday Self-Healing Sentinel Agent",
        "port": 8008,
        "capabilities": [
            "diagnose_error",
            "heal_error",
            "heal_syntax_or_code_bug",
            "heal_missing_dependency",
            "heal_port_conflict",
            "heal_database",
            "run_system_health_audit",
            "rollback_incident",
            "get_incident_history",
            "resurrect_dead_microservice",
            "auto_heal_git_conflicts",
            "run_chaos_resilience_test",
            "get_healing_analytics",
            "run_preflight_ast_lint",
            "generate_voice_alert"
        ]
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "self-healing-agent", "port": 8008}


@app.get("/api/heal/status")
async def get_status():
    audit = await asyncio.to_thread(self_healing_service.run_system_health_audit)
    history = await asyncio.to_thread(self_healing_service.get_incident_history, 5)
    return {
        "success": True,
        "agent": "Self-Healing Agent",
        "port": 8008,
        "health_audit": audit,
        "recent_incidents": history
    }


@app.post("/api/heal/diagnose", dependencies=[Depends(require_agent_ipc_auth)])
async def diagnose(req: DiagnoseRequest):
    log.info("Diagnosing error input...")
    res = await asyncio.to_thread(self_healing_service.diagnose_error, req.error_text, req.context)
    return {"success": True, "diagnosis": res}


@app.post("/api/heal/apply", dependencies=[Depends(require_agent_ipc_auth)])
async def apply_healing(req: HealRequest):
    log.info("Applying self-healing for error: %s (auto_apply=%s)", req.error_text[:80], req.auto_apply)
    res = await asyncio.to_thread(self_healing_service.heal_error, req.error_text, req.auto_apply, req.context)
    return res


@app.post("/api/heal/patch-code", dependencies=[Depends(require_agent_ipc_auth)])
async def patch_code(req: PatchRequest):
    res = await asyncio.to_thread(
        self_healing_service.heal_syntax_or_code_bug,
        req.file_path,
        req.error_line,
        req.error_msg or "",
        req.proposed_patch
    )
    return res


@app.post("/api/heal/install-dependency", dependencies=[Depends(require_agent_ipc_auth)])
async def install_dependency(req: DependencyRequest):
    res = await asyncio.to_thread(
        self_healing_service.heal_missing_dependency,
        req.package_name,
        req.ecosystem or "python"
    )
    return res


@app.post("/api/heal/reclaim-port", dependencies=[Depends(require_agent_ipc_auth)])
async def reclaim_port(req: PortRequest):
    res = await asyncio.to_thread(self_healing_service.heal_port_conflict, req.port)
    return res


@app.post("/api/heal/verify", dependencies=[Depends(require_agent_ipc_auth)])
async def verify_system():
    res = await asyncio.to_thread(self_healing_service.run_system_health_audit)
    return res


@app.get("/api/heal/history")
async def get_history(limit: int = 20, category: Optional[str] = None):
    res = await asyncio.to_thread(self_healing_service.get_incident_history, limit, category)
    return {"success": True, "history": res}


@app.get("/api/heal/realtime")
async def get_healing_realtime(force: bool = False):
    res = await asyncio.to_thread(self_healing_service.get_realtime_overview, force)
    return res


@app.get("/api/heal/watchdog")
async def get_watchdog():
    res = await asyncio.to_thread(self_healing_service.get_watchdog_telemetry)
    return {"success": True, "telemetry": res, "watchdog": res}


@app.get("/api/heal/solutions")
async def get_solutions():
    try:
        with self_healing_service._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT solution_id, error_fingerprint, error_category, root_cause, proven_strategy, success_count, last_applied_at
                FROM self_healing_solutions
                ORDER BY last_applied_at DESC LIMIT 20
            """)
            rows = cursor.fetchall()
            solutions = [{
                "solution_id": r[0],
                "error_fingerprint": r[1],
                "error_category": r[2],
                "root_cause": r[3],
                "proven_strategy": r[4],
                "success_count": r[5],
                "last_applied_at": r[6]
            } for r in rows]
            return {"success": True, "count": len(solutions), "solutions": solutions}
    except Exception as e:
        return {"success": False, "error": str(e), "solutions": []}


class MultiAgentHealRequest(BaseModel):
    file_path: str
    error_text: str
    target_line: Optional[int] = None
    max_attempts: Optional[int] = 3


@app.post("/api/heal/multi-agent", dependencies=[Depends(require_agent_ipc_auth)])
async def multi_agent_heal(req: MultiAgentHealRequest):
    res = await asyncio.to_thread(
        self_healing_service.run_multi_agent_consensus_healing,
        req.file_path,
        req.error_text,
        req.target_line,
        req.max_attempts or 3
    )
    return res


@app.post("/api/heal/resurrect", dependencies=[Depends(require_agent_ipc_auth)])
async def resurrect_service(req: ResurrectRequest):
    res = await asyncio.to_thread(self_healing_service.resurrect_dead_microservice, req.port_or_name)
    return res


@app.post("/api/heal/git-medic", dependencies=[Depends(require_agent_ipc_auth)])
async def git_medic(req: Optional[GitMedicRequest] = None):
    action = req.action if req else "heal_locks"
    res = await asyncio.to_thread(self_healing_service.heal_git_repository, action)
    return res


@app.post("/api/heal/chaos-test", dependencies=[Depends(require_agent_ipc_auth)])
async def run_chaos_test(req: Optional[ChaosTestRequest] = None):
    scenario = req.scenario if req else "all"
    res = await asyncio.to_thread(self_healing_service.run_chaos_resilience_test, scenario)
    return res


@app.get("/api/heal/analytics")
async def get_healing_analytics():
    res = await asyncio.to_thread(self_healing_service.get_healing_analytics)
    return {"success": True, "analytics": res}


@app.get("/api/heal/lint")
async def get_preflight_lint(file_path: Optional[str] = None):
    res = await asyncio.to_thread(self_healing_service.run_preflight_ast_lint, file_path)
    return res


@app.post("/api/heal/voice-alert")
async def create_voice_alert(req: VoiceAlertRequest):
    res = await asyncio.to_thread(self_healing_service.generate_voice_alert, req.category, req.details)
    return {"success": True, "voice_alerts": res}


@app.post("/api/heal/rollback", dependencies=[Depends(require_agent_ipc_auth)])
async def rollback(req: RollbackRequest):
    res = await asyncio.to_thread(self_healing_service.rollback_incident, req.incident_id)
    return res


@app.post("/api/heal/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecutionRequest):
    """Cluster IPC tool execution handler."""
    t_name = req.name
    t_args = req.args or {}
    log.info("Self-Healing Agent executing IPC tool '%s' with args: %s", t_name, t_args)

    try:
        if t_name == "diagnose_and_heal_error":
            err_txt = t_args.get("error_text", "")
            auto_ap = bool(t_args.get("auto_apply", True))
            src_comp = t_args.get("source_component")
            ctx = {"source_component": src_comp} if src_comp else None
            res = await asyncio.to_thread(self_healing_service.heal_error, err_txt, auto_ap, ctx)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "auto_heal_cluster_health":
            audit = await asyncio.to_thread(self_healing_service.run_system_health_audit)
            return {"success": True, "tool_name": t_name, "execution_result": audit}

        elif t_name == "auto_heal_codebase_bug":
            fp = t_args.get("file_path", "")
            desc = t_args.get("error_description", "")
            patch = t_args.get("proposed_patch")
            res = await asyncio.to_thread(self_healing_service.heal_syntax_or_code_bug, fp, None, desc, patch)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "multi_agent_heal_code_bug":
            fp = t_args.get("file_path", "")
            err_txt = t_args.get("error_text", "")
            line = t_args.get("line")
            res = await asyncio.to_thread(self_healing_service.run_multi_agent_consensus_healing, fp, err_txt, line)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "get_predictive_watchdog_telemetry":
            watchdog = await asyncio.to_thread(self_healing_service.get_watchdog_telemetry)
            return {"success": True, "tool_name": t_name, "execution_result": watchdog}

        elif t_name == "get_self_healing_history":
            lim = int(t_args.get("limit", 15))
            cat = t_args.get("category")
            hist = await asyncio.to_thread(self_healing_service.get_incident_history, lim, cat)
            return {"success": True, "tool_name": t_name, "execution_result": hist}

        elif t_name == "rollback_healing_action":
            inc_id = t_args.get("incident_id", "")
            res = await asyncio.to_thread(self_healing_service.rollback_incident, inc_id)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "resurrect_microservice":
            port_or_name = t_args.get("port_or_name", 8008)
            res = await asyncio.to_thread(self_healing_service.resurrect_dead_microservice, port_or_name)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "auto_heal_git_conflicts":
            action = t_args.get("action", "heal_locks")
            res = await asyncio.to_thread(self_healing_service.heal_git_repository, action)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "run_chaos_resilience_test":
            scen = t_args.get("scenario", "all")
            res = await asyncio.to_thread(self_healing_service.run_chaos_resilience_test, scen)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "get_healing_analytics":
            res = await asyncio.to_thread(self_healing_service.get_healing_analytics)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        elif t_name == "run_preflight_ast_lint":
            fp = t_args.get("file_path")
            res = await asyncio.to_thread(self_healing_service.run_preflight_ast_lint, fp)
            return {"success": True, "tool_name": t_name, "execution_result": res}

        else:
            return {"success": False, "tool_name": t_name, "error": f"Unknown self-healing tool: {t_name}"}

    except Exception as e:
        log.error("Error executing self-healing tool '%s': %s", t_name, e)
        return {"success": False, "tool_name": t_name, "error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8008)
