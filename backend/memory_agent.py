"""Memory & Context Agent Microservice for Friday.

Runs on Port 8003.
Exposes REST endpoints for persistent memory, user preferences, code snippets, and audio notes.
"""
import logging
from typing import Dict, Any, Optional
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from backend.memory_service import memory
from backend.snippet_service import snippet_service
from backend.audio_memo import audio_memo_service
from backend.system_service import add_note, list_notes
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("memory-agent")

app = FastAPI(title="Friday Memory & Context Agent", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

class ToolExecuteRequest(BaseModel):
    name: str
    args: Optional[Dict[str, Any]] = {}

@app.get("/api/memory/status")
async def get_status():
    notes = list_notes()
    facts = memory.get_all_preferences()
    snippets = snippet_service.list_snippets()
    return {
        "success": True,
        "agent": "Memory & Context Agent",
        "port": 8003,
        "notes_count": len(notes) if isinstance(notes, list) else 0,
        "facts_count": len(facts) if isinstance(facts, dict) else 0,
        "snippets_count": len(snippets) if isinstance(snippets, list) else 0
    }

@app.post("/api/memory/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecuteRequest):
    tool_name = req.name
    args = req.args or {}
    log.info("Memory Agent executing tool '%s' with args: %s", tool_name, args)

    try:
        if tool_name == "add_note":
            res = add_note(args.get("text", ""))
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "list_notes":
            res = list_notes()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "remember_user_fact":
            key = args.get("key", "")
            val = args.get("value", "")
            u_id = args.get("user_id", "usr_master")
            res = memory.set_preference(key, val, user_id=u_id)
            return {"success": True, "tool_name": tool_name, "execution_result": f"Remembered {key} = {val}"}
        elif tool_name == "recall_user_facts":
            key = args.get("key")
            u_id = args.get("user_id", "usr_master")
            res = memory.get_preference(key, user_id=u_id) if key else memory.get_all_preferences(user_id=u_id)
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "save_code_snippet":
            res = snippet_service.save_snippet(args.get("title", "Untitled"), args.get("code", ""), args.get("language", "text"))
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "list_code_snippets":
            res = snippet_service.list_snippets()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "record_voice_memo":
            res = audio_memo_service.record_memo(args.get("title", "Memo"))
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "list_voice_memos":
            res = audio_memo_service.list_memos()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "create_memory":
            res = memory.create_memory(
                user_id=args.get("user_id", "usr_master"),
                category=args.get("category", "general"),
                key=args.get("key", ""),
                value=args.get("value", ""),
                project_id=args.get("project_id"),
                confidence_label=args.get("confidence_label", "CONFIRMED"),
                confidence_score=args.get("confidence_score"),
                source_type=args.get("source_type", "explicit"),
                structured_data=args.get("structured_data")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "search_memories":
            res = memory.search_memories(
                query=args.get("query", ""),
                user_id=args.get("user_id", "usr_master"),
                project_id=args.get("project_id"),
                limit=int(args.get("limit", 10))
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "list_memories":
            res = memory.list_memories(
                user_id=args.get("user_id", "usr_master"),
                project_id=args.get("project_id"),
                category=args.get("category"),
                include_outdated=bool(args.get("include_outdated", False)),
                limit=int(args.get("limit", 50))
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "update_memory":
            res = memory.update_memory(
                memory_id=args.get("memory_id", ""),
                user_id=args.get("user_id", "usr_master"),
                value=args.get("value"),
                confidence_label=args.get("confidence_label"),
                confidence_score=args.get("confidence_score"),
                category=args.get("category"),
                structured_data=args.get("structured_data"),
                project_id=args.get("project_id")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "mark_memory_outdated":
            ok = memory.mark_memory_outdated(
                memory_id=args.get("memory_id", ""),
                user_id=args.get("user_id", "usr_master")
            )
            return {"success": ok, "tool_name": tool_name, "execution_result": {"outdated": ok}}
        elif tool_name == "create_project":
            res = memory.create_project(
                project_id=args.get("project_id", ""),
                owner_user_id=args.get("owner_user_id", "usr_master"),
                name=args.get("name", ""),
                description=args.get("description", "")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "get_projects":
            res = memory.get_projects(user_id=args.get("user_id", "usr_master"))
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "delete_memory":
            ok = memory.delete_memory(
                memory_id=args.get("memory_id", ""),
                user_id=args.get("user_id", "usr_master"),
                soft=bool(args.get("soft", True))
            )
            return {"success": ok, "tool_name": tool_name, "execution_result": {"deleted": ok}}
        else:
            return {"success": False, "tool_name": tool_name, "error": f"Unknown memory tool: {tool_name}"}
    except Exception as e:
        log.error("Memory tool error (%s): %s", tool_name, e)
        return {"success": False, "tool_name": tool_name, "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8003)
