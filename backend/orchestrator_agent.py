"""Friday Master Cluster Orchestrator & Supervisor Agent Microservice.

Runs as a dedicated local daemon on http://127.0.0.1:8010 handling:
- Cluster-wide continuous health probing and telemetry aggregation across all 11 microservices (Ports 8000–8010)
- Autonomous microservice lifecycle management (start, stop, graceful restart, and self-healing recovery)
- Inter-agent message and event bus (Pub/Sub) with SQLite audit trails
- Multi-agent workflow execution engine (DAG pipelines)
- Real-time WebSocket telemetry push for UI dashboards & mobile apps
"""
import sys
import json
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.orchestrator_service import orchestrator_service, DEFAULT_CLUSTER_AGENTS
from backend.security_config import ALLOWED_ORIGIN_REGEX, is_authorized_ipc_or_local, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("orchestrator-agent")

app = FastAPI(
    title="Friday Master Cluster Orchestrator Agent",
    description="Central Management, Health Telemetry, Event Bus & DAG Workflow Engine",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Active WebSocket connections for live telemetry broadcast
active_ws_clients: List[WebSocket] = []


# Request Models
class AgentRestartRequest(BaseModel):
    agent: Any  # port int or agent name str


class PublishEventRequest(BaseModel):
    topic: str
    sender: str
    payload: Dict[str, Any]


class ExecuteWorkflowRequest(BaseModel):
    workflow_name: str
    parameters: Optional[Dict[str, Any]] = None


# Basic Health & Information Endpoints
@app.get("/")
async def root():
    return {
        "status": "online",
        "agent": "Friday Master Cluster Orchestrator & Supervisor Agent",
        "port": 8010,
        "role": "Supreme Cluster Supervisor & Workflow DAG Engine",
        "monitored_agents_count": len(DEFAULT_CLUSTER_AGENTS)
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "orchestrator-agent", "port": 8010}


# Cluster Telemetry & Surveillance
@app.get("/api/cluster/status")
async def get_cluster_status():
    """Retrieve instant health and telemetry snapshot across all microservices."""
    res = orchestrator_service.probe_all_agents()
    return {"success": True, "telemetry": res}


@app.get("/api/cluster/topology")
async def get_cluster_topology():
    """Retrieve node and edge graph representation of the multi-agent cluster."""
    topo = orchestrator_service.get_cluster_topology()
    return {"success": True, "topology": topo}


@app.get("/api/cluster/agents")
async def list_registered_agents():
    """List all registered microservices and their capabilities."""
    return {"success": True, "count": len(DEFAULT_CLUSTER_AGENTS), "agents": DEFAULT_CLUSTER_AGENTS}


@app.get("/api/cluster/agent/{port_or_name}/probe")
async def probe_single_agent(port_or_name: str):
    """Probe a specific microservice agent."""
    target = int(port_or_name) if port_or_name.isdigit() else port_or_name
    probe = orchestrator_service.probe_agent_health(target)
    return probe


# Lifecycle & Self-Healing Actions
@app.post("/api/cluster/agent/restart", dependencies=[Depends(require_agent_ipc_auth)])
async def restart_agent_endpoint(req: AgentRestartRequest):
    """Restart a specific agent microservice."""
    res = orchestrator_service.restart_agent(req.agent)
    if not res.get("success"):
        raise HTTPException(status_code=500, detail=res.get("error"))
    return res


@app.post("/api/cluster/auto-heal", dependencies=[Depends(require_agent_ipc_auth)])
async def trigger_auto_heal():
    """Scan cluster and automatically recover all degraded or dead agents."""
    res = orchestrator_service.auto_heal_cluster()
    return res


# Inter-Agent Event Bus Endpoints
@app.post("/api/cluster/events/publish", dependencies=[Depends(require_agent_ipc_auth)])
async def publish_event_endpoint(req: PublishEventRequest):
    """Publish an event across the cluster-wide message bus."""
    event_id = orchestrator_service.publish_event(
        topic=req.topic,
        sender=req.sender,
        payload=req.payload
    )
    return {"success": True, "event_id": event_id}


@app.get("/api/cluster/events")
async def get_cluster_events(limit: int = 50, topic: Optional[str] = None):
    """Retrieve recent event history from the message bus."""
    events = orchestrator_service.get_recent_events(limit=limit, topic=topic)
    return {"success": True, "count": len(events), "events": events}


# Multi-Agent Workflow Engine Endpoints
@app.post("/api/cluster/workflow/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_workflow_endpoint(req: ExecuteWorkflowRequest):
    """Execute an autonomous cross-agent workflow."""
    res = orchestrator_service.execute_workflow(req.workflow_name, req.parameters)
    return res


@app.get("/api/cluster/workflow/{workflow_id}")
async def get_workflow_endpoint(workflow_id: str):
    """Retrieve execution status and step results for a specific workflow."""
    res = orchestrator_service.get_workflow_status(workflow_id)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("error"))
    return res


@app.get("/api/cluster/workflows")
async def list_workflows_endpoint(limit: int = 20):
    """List recent multi-agent workflow runs."""
    wfs = orchestrator_service.list_workflows(limit=limit)
    return {"success": True, "count": len(wfs), "workflows": wfs}


# WebSocket Live Telemetry Streaming
@app.websocket("/api/cluster/ws/telemetry")
async def telemetry_websocket(websocket: WebSocket):
    """Streaming WebSocket connection for live telemetry dashboards."""
    if not is_authorized_ipc_or_local(websocket):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    active_ws_clients.append(websocket)
    log.info("Client connected to Orchestrator telemetry WebSocket.")
    try:
        while True:
            # Send live telemetry every 3 seconds
            telemetry = orchestrator_service.probe_all_agents()
            await websocket.send_text(json.dumps({
                "type": "telemetry_pulse",
                "data": telemetry
            }))
            await asyncio.sleep(3.0)
    except WebSocketDisconnect:
        log.info("Client disconnected from Orchestrator telemetry WebSocket.")
    except Exception:
        log.warning("Orchestrator telemetry WebSocket ended with an error.")
    finally:
        active_ws_clients.remove(websocket)
