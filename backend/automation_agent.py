"""Friday Windows System Automation Agent Microservice.

Runs as a dedicated local daemon on http://127.0.0.1:8001 handling all Win32 system
controls, app launching, window focus, terminal execution, routine engine, threat monitoring,
web scraping, and long-term memory operations via fast REST IPC.
"""
from pathlib import Path
import os
import sys
import logging
import asyncio
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional

from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.tools import dispatch_tool
from backend.system_controls import get_system_telemetry
from backend.spider_sense import get_spider_sense_status
from backend.protocol_service import get_current_protocol

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("automation-agent")

app = FastAPI(title="Friday Automation Agent", version="3.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class ToolExecutionRequest(BaseModel):
    name: str
    args: Optional[Dict[str, Any]] = {}


@app.get("/")
async def root():
    return {
        "status": "online",
        "agent": "Friday Local System Automation Agent Microservice",
        "port": 8001,
        "protocol": get_current_protocol()
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "automation-agent"}


@app.post("/api/automation/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecutionRequest):
    t_name = (req.name or "").strip()
    t_args = req.args or {}
    log.info(f"Automation Agent executing tool: '{t_name}' with args: {t_args}")
    try:
        cmd, result = dispatch_tool(t_name, t_args)
        return {
            "success": True,
            "tool_name": t_name,
            "play_command": cmd,
            "execution_result": result
        }
    except Exception as e:
        log.error(f"Error executing tool '{t_name}': {e}")
        raise HTTPException(status_code=500, detail=str(e))


from backend.leetcode_service import leetcode_service

class LeetCodeSolveRequest(BaseModel):
    problem: str
    language: Optional[str] = "Python 3"
    ast_mutation: Optional[str] = "light"

class LeetCodeTypeRequest(BaseModel):
    code: str
    speed: Optional[str] = "medium"

@app.post("/api/leetcode/solve", dependencies=[Depends(require_agent_ipc_auth)])
async def solve_leetcode(req: LeetCodeSolveRequest):
    res = await asyncio.to_thread(leetcode_service.solve_problem, req.problem, req.language, req.ast_mutation)
    return res

@app.post("/api/leetcode/type-human", dependencies=[Depends(require_agent_ipc_auth)])
async def type_human_leetcode(req: LeetCodeTypeRequest):
    res = await asyncio.to_thread(leetcode_service.emulate_human_typing, req.code, req.speed)
    return res

@app.get("/api/automation/status")
async def get_automation_status():

    telemetry = get_system_telemetry()
    spider = get_spider_sense_status()
    protocol = get_current_protocol()
    return {
        "success": True,
        "active_protocol": protocol,
        "telemetry": telemetry,
        "spider_sense": spider
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.automation_agent:app", host="127.0.0.1", port=8001, reload=False)
