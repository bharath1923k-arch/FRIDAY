"""Spider-Code Intelligence Agent Microservice for Friday.

Runs as a dedicated local daemon on http://127.0.0.1:8005 handling all LeetCode
problem solving, multi-model algorithm synthesis, AST anti-plagiarism mutation,
complexity analysis, and human typing emulation via fast REST IPC.
"""
import sys
import logging
import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.leetcode_service import leetcode_service
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("code-agent")

app = FastAPI(title="Friday Spider-Code Intelligence Agent", version="1.0")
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

class SolveRequest(BaseModel):
    problem: str
    language: Optional[str] = "Python 3"
    ast_mutation: Optional[str] = "light"

class TypeRequest(BaseModel):
    code: str
    mode: Optional[str] = "word"
    speed: Optional[str] = "medium"
    auto_submit: Optional[bool] = True

class BrowserRequest(BaseModel):
    problem: str

class SubmitOnlineRequest(BaseModel):
    problem: str
    code: str
    language: Optional[str] = "Python 3"
    session_cookie: Optional[str] = None
    csrf_token: Optional[str] = None

class CookieUpdateRequest(BaseModel):
    session_cookie: str
    csrf_token: str

class HistoryRecordRequest(BaseModel):
    number: str
    title: str
    status: Optional[str] = "Verified & Accepted"
    language: Optional[str] = "Python 3"

class HFTokenUpdateRequest(BaseModel):
    hf_token: str

class AdvancedSolveRequest(BaseModel):
    problem: str
    language: Optional[str] = "Python 3"
    strategy: Optional[str] = "optimal"
    ast_mutation: Optional[str] = "off"
    auto_test: Optional[bool] = True
    model: Optional[str] = "qwen-32b"
    hf_token: Optional[str] = None

class TestRunRequest(BaseModel):
    problem: str
    code: str
    language: Optional[str] = "Python 3"
    custom_input: Optional[str] = None

class SelfHealRequest(BaseModel):
    problem: str
    broken_code: str
    error_feedback: str
    language: Optional[str] = "Python 3"

class ObfuscateRequest(BaseModel):
    code: str
    level: Optional[str] = "stealth"
    language: Optional[str] = "Python 3"

@app.get("/")
async def root():
    return {
        "status": "online",
        "agent": "Friday Spider-Code Intelligence Microservice Agent",
        "port": 8005,
        "capabilities": ["solve_leetcode_problem", "emulate_human_typing_leetcode", "submit_online", "open_browser", "submission_history", "update_cookies"]
    }

@app.get("/api/code/status")
async def get_status():
    problems = await asyncio.to_thread(leetcode_service.fetch_all_problems)
    return {
        "success": True,
        "agent": "Spider-Code Intelligence Agent",
        "port": 8005,
        "cached_problems_count": len(problems)
    }

@app.get("/api/code/history")
async def get_history():
    hist = await asyncio.to_thread(leetcode_service.fetch_user_practice_history)
    return {"success": True, "history": hist}

@app.get("/api/code/preview/{problem_id}")
async def get_preview(problem_id: str):
    res = await asyncio.to_thread(leetcode_service.get_problem_preview, problem_id)
    return res

@app.post("/api/code/open-browser", dependencies=[Depends(require_agent_ipc_auth)])
async def open_browser(req: BrowserRequest):
    res = await asyncio.to_thread(leetcode_service.open_problem_in_browser, req.problem)
    return res

@app.get("/api/code/auth-status")
async def get_auth_status():
    res = await asyncio.to_thread(leetcode_service.check_user_auth)
    return res

@app.post("/api/code/update-hf-token", dependencies=[Depends(require_agent_ipc_auth)])
async def update_hf_token(req: HFTokenUpdateRequest):
    await asyncio.to_thread(leetcode_service.update_hf_token, req.hf_token)
    return {"success": True, "message": "Hugging Face API token updated successfully!"}

@app.post("/api/code/update-cookies", dependencies=[Depends(require_agent_ipc_auth)])
async def update_cookies(req: CookieUpdateRequest):
    await asyncio.to_thread(leetcode_service.update_credentials, req.session_cookie, req.csrf_token)
    auth_status = await asyncio.to_thread(leetcode_service.check_user_auth)
    return {
        "success": True,
        "message": "LeetCode session cookies updated successfully!",
        "auth": auth_status
    }

@app.post("/api/code/submit-online", dependencies=[Depends(require_agent_ipc_auth)])
async def submit_online(req: SubmitOnlineRequest):
    res = await asyncio.to_thread(leetcode_service.submit_online, req.problem, req.code, req.language, req.session_cookie, req.csrf_token)
    return res

@app.post("/api/code/history")
async def add_history(req: HistoryRecordRequest):
    res = await asyncio.to_thread(leetcode_service.record_submission, req.number, req.title, req.status, req.language)
    return {"success": True, "entry": res}

@app.post("/api/code/solve", dependencies=[Depends(require_agent_ipc_auth)])
async def solve_code(req: SolveRequest):
    log.info("Code Agent solving problem: %s (lang=%s, ast=%s)", req.problem, req.language, req.ast_mutation)
    res = await asyncio.to_thread(leetcode_service.solve_problem, req.problem, req.language, req.ast_mutation)
    return res

@app.post("/api/code/solve-advanced", dependencies=[Depends(require_agent_ipc_auth)])
async def solve_code_advanced(req: AdvancedSolveRequest):
    log.info("Code Agent ADVANCED solving: %s (lang=%s, strat=%s, ast=%s, auto_test=%s, model=%s)", req.problem, req.language, req.strategy, req.ast_mutation, req.auto_test, req.model)
    res = await asyncio.to_thread(
        leetcode_service.solve_problem_advanced,
        req.problem,
        req.language,
        req.strategy,
        req.ast_mutation,
        req.auto_test,
        req.model or "qwen-32b",
        req.hf_token
    )
    return res

@app.post("/api/code/test-run", dependencies=[Depends(require_agent_ipc_auth)])
async def test_run_code(req: TestRunRequest):
    log.info("Code Agent test-run executing on: %s (lang=%s)", req.problem, req.language)
    res = await asyncio.to_thread(leetcode_service.run_test_cases, req.problem, req.code, req.language, req.custom_input)
    return res

@app.post("/api/code/self-heal", dependencies=[Depends(require_agent_ipc_auth)])
async def self_heal_code(req: SelfHealRequest):
    log.info("Code Agent autonomous self-healing requested for: %s", req.problem)
    res = await asyncio.to_thread(leetcode_service.auto_heal_solution, req.problem, req.broken_code, {"runtime_error": req.error_feedback}, req.language)
    return res

@app.get("/api/code/details/{problem_id}")
async def get_details(problem_id: str):
    res = await asyncio.to_thread(leetcode_service.fetch_problem_details, problem_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"Problem {problem_id} not found")
    return {"success": True, "details": res}

@app.post("/api/code/obfuscate", dependencies=[Depends(require_agent_ipc_auth)])
async def obfuscate_code(req: ObfuscateRequest):
    res = await asyncio.to_thread(leetcode_service.mutate_ast_code, req.code, req.level, req.language)
    return {"success": True, "obfuscated_code": res}

@app.post("/api/code/solve-auto", dependencies=[Depends(require_agent_ipc_auth)])
async def solve_auto(req: SolveRequest):
    log.info("Code Agent AUTO-PIPELINE solving & submitting problem: %s (lang=%s, ast=%s)", req.problem, req.language, req.ast_mutation)
    res = await asyncio.to_thread(leetcode_service.auto_solve_and_submit_pipeline, req.problem, req.language, req.ast_mutation)
    return res

@app.post("/api/code/type-human", dependencies=[Depends(require_agent_ipc_auth)])
async def type_human(req: TypeRequest):
    log.info("Code Agent human typing emulation requested (mode=%s, speed=%s, auto_submit=%s)...", req.mode, req.speed, req.auto_submit)
    res = await asyncio.to_thread(leetcode_service.emulate_human_typing, req.code, req.mode, req.speed, 0.5, req.auto_submit)
    return res

@app.post("/api/code/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecutionRequest):
    t_name = req.name
    t_args = req.args or {}
    log.info("Code Agent executing IPC tool '%s' with args: %s", t_name, t_args)

    if t_name == "solve_leetcode_problem":
        prob = t_args.get("problem", "")
        lang = t_args.get("language", "Python 3")
        ast = t_args.get("ast_mutation", "light")
        res = await asyncio.to_thread(leetcode_service.auto_solve_and_submit_pipeline, prob, lang, ast)
        return {"success": True, "tool_name": t_name, "execution_result": res}
    elif t_name == "solve_advanced_leetcode":
        prob = t_args.get("problem", "")
        lang = t_args.get("language", "Python 3")
        strat = t_args.get("strategy", "optimal")
        ast = t_args.get("ast_mutation", "off")
        test_flag = t_args.get("auto_test", True)
        res = await asyncio.to_thread(leetcode_service.solve_problem_advanced, prob, lang, strat, ast, test_flag)
        return {"success": True, "tool_name": t_name, "execution_result": res}
    elif t_name == "test_run_leetcode":
        prob = t_args.get("problem", "")
        code_txt = t_args.get("code", "")
        lang = t_args.get("language", "Python 3")
        c_in = t_args.get("custom_input", None)
        res = await asyncio.to_thread(leetcode_service.run_test_cases, prob, code_txt, lang, c_in)
        return {"success": True, "tool_name": t_name, "execution_result": res}
    elif t_name == "emulate_human_typing_leetcode":
        code_txt = t_args.get("code", "")
        mode_val = t_args.get("mode", "word")
        spd = t_args.get("speed", "medium")
        sub_flag = t_args.get("auto_submit", True)
        res = await asyncio.to_thread(leetcode_service.emulate_human_typing, code_txt, mode_val, spd, 0.5, sub_flag)
        return {"success": True, "tool_name": t_name, "execution_result": res}
    else:
        return {"success": False, "tool_name": t_name, "error": f"Unknown code tool: {t_name}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.code_agent:app", host="127.0.0.1", port=8005, reload=False)
