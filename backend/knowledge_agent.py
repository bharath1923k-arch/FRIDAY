"""Friday Knowledge Gaining & Continuous Learning Agent Microservice.

Runs as a dedicated local daemon on http://127.0.0.1:8009 handling:
- Autonomous knowledge harvesting & technical concept distillation
- Autonomous curiosity research & RAG ingestion
- Knowledge Vault FTS5 semantic search & retrieval
- Learning digest synthesis & recall challenges
- Personal learning goals tracking & milestone advancement
- Cluster REST IPC routing for the Friday Multi-Agent Cluster
"""
import sys
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.knowledge_service import knowledge_service
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("knowledge-agent")

app = FastAPI(title="Friday Knowledge Gaining Agent", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Request Models
class HarvestRequest(BaseModel):
    content: str
    title: Optional[str] = None
    topic: Optional[str] = None
    category: Optional[str] = "general"
    code_snippet: Optional[str] = None
    source_type: Optional[str] = "manual"
    source_reference: Optional[str] = ""
    tags: Optional[List[str]] = None
    user_id: Optional[str] = "usr_master"
    auto_distill: Optional[bool] = True


class ResearchRequest(BaseModel):
    topic: str
    depth: Optional[str] = "deep"
    user_id: Optional[str] = "usr_master"


class GoalRequest(BaseModel):
    topic: str
    description: Optional[str] = ""
    target_date: Optional[str] = ""
    milestones: Optional[List[str]] = None
    user_id: Optional[str] = "usr_master"


class GoalProgressRequest(BaseModel):
    goal_id: str
    progress_pct: int
    status: Optional[str] = None
    user_id: Optional[str] = "usr_master"


class ToolExecuteRequest(BaseModel):
    name: str
    args: Optional[Dict[str, Any]] = {}


# Status Endpoints
@app.get("/")
@app.get("/api/knowledge/status")
async def get_status():
    stats = await asyncio.to_thread(knowledge_service.get_vault_stats)
    return {
        "success": True,
        "agent": "Knowledge Gaining Agent",
        "port": 8009,
        "status": "online",
        **stats
    }


# Knowledge Operations
@app.post("/api/knowledge/harvest", dependencies=[Depends(require_agent_ipc_auth)])
async def harvest_knowledge(req: HarvestRequest):
    res = await asyncio.to_thread(
        knowledge_service.harvest_knowledge,
        content=req.content,
        title=req.title,
        topic=req.topic,
        category=req.category or "general",
        code_snippet=req.code_snippet,
        source_type=req.source_type or "manual",
        source_reference=req.source_reference or "",
        tags=req.tags,
        user_id=req.user_id or "usr_master",
        auto_distill=req.auto_distill if req.auto_distill is not None else True
    )
    return res


@app.post("/api/knowledge/research", dependencies=[Depends(require_agent_ipc_auth)])
async def autonomous_research(req: ResearchRequest):
    res = await asyncio.to_thread(
        knowledge_service.autonomous_research,
        topic=req.topic,
        depth=req.depth or "deep",
        user_id=req.user_id or "usr_master"
    )
    return res


@app.get("/api/knowledge/search")
async def search_knowledge(
    q: Optional[str] = "",
    topic: Optional[str] = None,
    user_id: Optional[str] = "usr_master",
    limit: Optional[int] = 10
):
    res = await asyncio.to_thread(
        knowledge_service.search_knowledge,
        query=q or "",
        topic=topic,
        user_id=user_id or "usr_master",
        limit=limit or 10
    )
    return {"success": True, "count": len(res), "results": res}


@app.get("/api/knowledge/digest")
async def get_digest(days: Optional[int] = 7, user_id: Optional[str] = "usr_master"):
    res = await asyncio.to_thread(
        knowledge_service.get_learning_digest,
        user_id=user_id or "usr_master",
        days=days or 7
    )
    return res


@app.post("/api/knowledge/goal", dependencies=[Depends(require_agent_ipc_auth)])
async def set_goal(req: GoalRequest):
    res = await asyncio.to_thread(
        knowledge_service.set_learning_goal,
        topic=req.topic,
        description=req.description or "",
        target_date=req.target_date or "",
        milestones=req.milestones,
        user_id=req.user_id or "usr_master"
    )
    return res


@app.get("/api/knowledge/goals")
async def list_goals(user_id: Optional[str] = "usr_master", status: Optional[str] = "active"):
    res = await asyncio.to_thread(
        knowledge_service.list_learning_goals,
        user_id=user_id or "usr_master",
        status=status or "active"
    )
    return {"success": True, "count": len(res), "goals": res}


@app.post("/api/knowledge/goal/progress", dependencies=[Depends(require_agent_ipc_auth)])
async def update_goal_progress(req: GoalProgressRequest):
    res = await asyncio.to_thread(
        knowledge_service.update_goal_progress,
        goal_id=req.goal_id,
        progress_pct=req.progress_pct,
        status=req.status,
        user_id=req.user_id or "usr_master"
    )
    return res


# Cluster IPC Tool Execution Gateway
@app.post("/api/knowledge/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecuteRequest):
    tool_name = req.name
    args = req.args or {}
    log.info("Knowledge Agent executing IPC tool '%s' with args: %s", tool_name, args)

    try:
        if tool_name == "learn_topic_autonomously":
            res = await asyncio.to_thread(
                knowledge_service.autonomous_research,
                topic=args.get("topic", ""),
                depth=args.get("depth", "deep"),
                user_id=args.get("user_id", "usr_master")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "harvest_knowledge":
            res = await asyncio.to_thread(
                knowledge_service.harvest_knowledge,
                content=args.get("content", ""),
                title=args.get("title"),
                topic=args.get("topic"),
                category=args.get("category", "general"),
                code_snippet=args.get("code_snippet"),
                source_type=args.get("source_type", "voice_command"),
                source_reference=args.get("source_reference", ""),
                tags=args.get("tags"),
                user_id=args.get("user_id", "usr_master")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "search_knowledge_vault":
            res = await asyncio.to_thread(
                knowledge_service.search_knowledge,
                query=args.get("query", ""),
                topic=args.get("topic"),
                user_id=args.get("user_id", "usr_master"),
                limit=int(args.get("limit", 10))
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "get_learning_digest":
            res = await asyncio.to_thread(
                knowledge_service.get_learning_digest,
                user_id=args.get("user_id", "usr_master"),
                days=int(args.get("days", 7))
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "set_learning_goal":
            res = await asyncio.to_thread(
                knowledge_service.set_learning_goal,
                topic=args.get("topic", ""),
                description=args.get("description", ""),
                target_date=args.get("target_date", ""),
                milestones=args.get("milestones"),
                user_id=args.get("user_id", "usr_master")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        elif tool_name == "list_learning_goals":
            res = await asyncio.to_thread(
                knowledge_service.list_learning_goals,
                user_id=args.get("user_id", "usr_master"),
                status=args.get("status", "active")
            )
            return {"success": True, "tool_name": tool_name, "execution_result": res}

        else:
            return {"success": False, "tool_name": tool_name, "error": f"Unknown knowledge tool: {tool_name}"}

    except Exception as e:
        log.error("Knowledge tool execution error (%s): %s", tool_name, e)
        return {"success": False, "tool_name": tool_name, "error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8009)
