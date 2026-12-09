"""Automated Verification Suite for Friday Master Cluster Orchestrator & Supervisor Agent.

Validates:
1. SQLite Schema Initialization (Registry, Telemetry History, Event Bus, Workflows)
2. Real-time Agent Health Probing & Telemetry Aggregation
3. Cluster Topology Node Graph Synthesis
4. Inter-Agent Event Bus (Publish, Subscribe, In-Memory Dispatch, SQLite Audit)
5. Multi-Agent Autonomous Workflow Engine (DAG Steps, Status Tracking, Result Logging)
6. FastAPI Microservice Endpoints (REST & IPC Security Gateways)
7. Voice Gateway Tool Declarations & Dispatching (tools.py)
"""
import sys
import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.orchestrator_service import OrchestratorService, DEFAULT_CLUSTER_AGENTS, orchestrator_service
from backend.orchestrator_agent import app as orchestrator_app
from backend.tools import dispatch_tool, TOOL_DECLARATIONS
from backend.security_config import FRIDAY_IPC_TOKEN, IPC_HEADER


@pytest.fixture
def temp_orchestrator_service(tmp_path):
    """Fixture providing an isolated OrchestratorService backed by a disposable SQLite database."""
    test_db = tmp_path / "test_cluster_memory.db"
    svc = OrchestratorService(db_path=test_db)
    return svc


def test_orchestrator_tables_initialization(temp_orchestrator_service):
    """Verify registry, telemetry history, event bus, and workflow tables are created."""
    with temp_orchestrator_service._get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [r[0] for r in cursor.fetchall()]

        assert "cluster_agent_registry" in tables
        assert "cluster_telemetry_history" in tables
        assert "cluster_event_bus" in tables
        assert "cluster_workflows" in tables

        # Verify seeded agents
        cursor.execute("SELECT COUNT(*) FROM cluster_agent_registry;")
        count = cursor.fetchone()[0]
        assert count == len(DEFAULT_CLUSTER_AGENTS)


def test_agent_health_probing_and_telemetry(temp_orchestrator_service):
    """Verify single agent probe and whole cluster telemetry aggregation."""
    # Probe a known agent port (e.g. 8000)
    rep = temp_orchestrator_service.probe_agent_health(8000)
    assert rep["success"] is True
    assert rep["port"] == 8000
    assert rep["name"] == "Voice Gateway"
    assert rep["status"] in ("ONLINE", "OFFLINE", "DEGRADED")
    assert "ping_ms" in rep
    assert "cpu_pct" in rep
    assert "memory_mb" in rep

    # Probe cluster-wide telemetry
    cluster_tel = temp_orchestrator_service.probe_all_agents()
    assert "cluster_status" in cluster_tel
    assert cluster_tel["total_agents"] == len(DEFAULT_CLUSTER_AGENTS)
    assert "agents" in cluster_tel
    assert len(cluster_tel["agents"]) == len(DEFAULT_CLUSTER_AGENTS)


def test_cluster_topology_generation(temp_orchestrator_service):
    """Verify network topology graph contains nodes and edges for all agents."""
    topo = temp_orchestrator_service.get_cluster_topology()
    assert "nodes" in topo
    assert "edges" in topo
    assert len(topo["nodes"]) == len(DEFAULT_CLUSTER_AGENTS)
    # Master orchestrator should connect to all other agents
    assert len(topo["edges"]) == len(DEFAULT_CLUSTER_AGENTS) - 1


def test_event_bus_publish_and_subscribe(temp_orchestrator_service):
    """Verify event publishing, subscriber callbacks, and event log retrieval."""
    received_events = []

    def on_alert(evt):
        received_events.append(evt)

    temp_orchestrator_service.subscribe("sentinel_alert", on_alert)

    # Publish an event
    eid = temp_orchestrator_service.publish_event(
        topic="sentinel_alert",
        sender="Sentinel Agent",
        payload={"threat": "CPU_SPIKE", "severity": "HIGH"}
    )
    assert eid.startswith("evt_")
    assert len(received_events) == 1
    assert received_events[0]["topic"] == "sentinel_alert"
    assert received_events[0]["payload"]["threat"] == "CPU_SPIKE"

    # Fetch recent events from SQLite
    events = temp_orchestrator_service.get_recent_events(limit=10, topic="sentinel_alert")
    assert len(events) >= 1
    assert events[0]["id"] == eid
    assert events[0]["sender"] == "Sentinel Agent"


def test_multi_agent_workflow_engine(temp_orchestrator_service):
    """Verify autonomous workflow execution, step recording, and state retrieval."""
    # Execute pre-packaged workflow: full_cluster_audit
    wf_result = temp_orchestrator_service.execute_workflow("full_cluster_audit")
    assert wf_result["success"] is True
    wf_id = wf_result["workflow_id"]
    assert wf_id.startswith("wf_")
    assert wf_result["status"] in ("COMPLETED", "FAILED")
    assert "probe_cluster" in wf_result["results"]

    # Verify workflow status retrieval
    status_rep = temp_orchestrator_service.get_workflow_status(wf_id)
    assert status_rep["success"] is True
    assert status_rep["workflow_id"] == wf_id
    assert status_rep["name"] == "full_cluster_audit"

    # Verify workflow listing
    wf_list = temp_orchestrator_service.list_workflows(limit=5)
    assert len(wf_list) >= 1
    assert wf_list[0]["workflow_id"] == wf_id


def test_fastapi_orchestrator_endpoints(monkeypatch):
    """Verify FastAPI routes for cluster status, topology, events, and IPC security."""
    client = TestClient(orchestrator_app)
    monkeypatch.setattr(orchestrator_service, "auto_heal_cluster", lambda: {"success": True, "remediated_count": 0, "remediations": []})

    # 1. Health & Info
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["port"] == 8010

    # 2. Cluster Status & Topology
    res = client.get("/api/cluster/status")
    assert res.status_code == 200
    assert res.json()["success"] is True

    res = client.get("/api/cluster/topology")
    assert res.status_code == 200
    assert len(res.json()["topology"]["nodes"]) >= 10

    # 3. Event Bus API
    pub_res = client.post("/api/cluster/events/publish", json={
        "topic": "test_broadcast",
        "sender": "Pytest",
        "payload": {"status": "testing"}
    })
    assert pub_res.status_code == 200
    assert pub_res.json()["success"] is True
    assert "event_id" in pub_res.json()

    evt_res = client.get("/api/cluster/events?limit=5")
    assert evt_res.status_code == 200
    assert evt_res.json()["count"] >= 1

    # 4. Workflow API
    wf_res = client.post("/api/cluster/workflow/execute", json={
        "workflow_name": "full_cluster_audit"
    })
    assert wf_res.status_code == 200
    wf_data = wf_res.json()
    assert wf_data["success"] is True

    # 5. IPC Security Gate on Protected Actions
    # Cross-site untrusted request without token -> 403 Forbidden
    unauth_res = client.post(
        "/api/cluster/agent/restart",
        json={"agent": 8002},
        headers={"Origin": "http://evil.com", "Sec-Fetch-Site": "cross-site"}
    )
    assert unauth_res.status_code == 403

    unauth_heal = client.post(
        "/api/cluster/auto-heal",
        headers={"Origin": "http://evil.com", "Sec-Fetch-Site": "cross-site"}
    )
    assert unauth_heal.status_code == 403

    # Valid IPC token -> allows call to execute even from external origin
    auth_headers = {IPC_HEADER: FRIDAY_IPC_TOKEN, "Origin": "http://evil.com"}
    auth_heal = client.post("/api/cluster/auto-heal", headers=auth_headers)
    assert auth_heal.status_code == 200
    assert auth_heal.json()["success"] is True


def test_voice_dispatch_tool_orchestration_integration(monkeypatch):
    """Verify Friday Voice Gateway dispatch_tool integration for cluster management commands."""
    monkeypatch.setattr(orchestrator_service, "auto_heal_cluster", lambda: {"success": True, "remediated_count": 0, "remediations": []})

    # 1. get_cluster_status
    _, res1 = dispatch_tool("get_cluster_status", {})
    assert res1["result"] == "ok"
    assert "cluster" in res1

    # 2. broadcast_cluster_event
    _, res2 = dispatch_tool("broadcast_cluster_event", {
        "topic": "voice_broadcast",
        "payload": {"message": "Cluster operational"}
    })
    assert res2["result"] == "ok"
    assert "event_id" in res2

    # 3. execute_multi_agent_workflow
    _, res3 = dispatch_tool("execute_multi_agent_workflow", {
        "workflow_name": "full_cluster_audit"
    })
    assert res3["result"] == "ok"
    assert "workflow" in res3
    wf_id = res3["workflow"]["workflow_id"]

    # 4. get_workflow_status
    _, res4 = dispatch_tool("get_workflow_status", {"workflow_id": wf_id})
    assert res4["result"] == "ok"
    assert res4["workflow"]["workflow_id"] == wf_id

    # 5. auto_heal_cluster
    _, res5 = dispatch_tool("auto_heal_cluster", {})
    assert res5["result"] == "ok"
    assert "auto_heal" in res5

    # 6. Verify declarations in TOOL_DECLARATIONS
    decl_names = [d["name"] for d in TOOL_DECLARATIONS]
    assert "get_cluster_status" in decl_names
    assert "restart_agent_service" in decl_names
    assert "execute_multi_agent_workflow" in decl_names
    assert "get_workflow_status" in decl_names
    assert "auto_heal_cluster" in decl_names
    assert "broadcast_cluster_event" in decl_names

@pytest.mark.parametrize("stop_at", ["before", "/parent", "/a", "failure"])
def test_workflow_cancellation_preserves_started_outcomes(tmp_path, monkeypatch, stop_at):
    import threading
    from backend import orchestrator_service as module

    service = module.OrchestratorService(db_path=tmp_path / "cancel-workflow.db")
    cancelled = threading.Event()
    calls = []

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return b'{"actual": "completed"}'

    def dispatch(request, **kwargs):
        path = "/" + request.full_url.rsplit("/", 1)[1]
        calls.append(path)
        if path == stop_at or stop_at == "failure":
            cancelled.set()
        if stop_at == "failure":
            raise TimeoutError("mock agent failure")
        return Response()

    monkeypatch.setattr(module.urllib.request, "urlopen", dispatch)
    if stop_at == "before":
        cancelled.set()
    steps = [{"step_id": name, "port": 8001, "path": "/" + name} for name in ("parent", "a", "b")]
    result = service.execute_workflow("test-dependencies", {"steps": steps}, cancelled=cancelled)
    expected = {"before": [], "/parent": ["/parent"], "/a": ["/parent", "/a"], "failure": ["/parent"]}
    assert calls == expected[stop_at]
    assert result["status"] == "CANCELLED"
    assert result["success"] is False
    assert service.get_workflow_status(result["workflow_id"])["status"] == "CANCELLED"
    assert list(result["results"]) == [path.lstrip("/") for path in calls]
    if stop_at in {"/parent", "/a"}:
        assert result["results"][stop_at.lstrip("/")]["data"] == {"actual": "completed"}
    if stop_at == "failure":
        assert result["results"]["parent"]["status"] == "offline_simulated"

@pytest.mark.parametrize(("route", "body", "method", "result"), [
    ("/api/cluster/events/publish", {"topic": "test", "sender": "test", "payload": {}},
     "publish_event", "evt_test"),
    ("/api/cluster/workflow/execute", {"workflow_name": "test"},
     "execute_workflow", {"success": True}),
])
def test_cluster_mutation_requires_existing_ipc_policy(monkeypatch, route, body, method, result):
    from unittest.mock import Mock
    from backend import security_config

    monkeypatch.setattr(security_config, "FRIDAY_IPC_TOKEN", "synthetic-orchestrator-token")
    action = Mock(return_value=result)
    monkeypatch.setattr(orchestrator_service, method, action)
    local = TestClient(orchestrator_app, client=("127.0.0.1", 55555))
    remote = TestClient(orchestrator_app, client=("192.0.2.10", 55555))
    assert remote.post(route, json=body).status_code == 403
    assert remote.post(route, json=body, headers={IPC_HEADER: "invalid"}).status_code == 403
    assert local.post(route, json=body, headers={"Origin": "https://untrusted.invalid"}).status_code == 403
    action.assert_not_called()
    assert local.post(route, json=body).json()["success"] is True
    assert remote.post(route, json=body, headers={IPC_HEADER: "synthetic-orchestrator-token"}).json()["success"] is True
    assert action.call_count == 2
