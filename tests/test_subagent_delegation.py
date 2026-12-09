import pytest
from fastapi.testclient import TestClient
from backend.raw_server import app
from backend.subagent_router import (
    SUBAGENT_DIRECTORY,
    execute_subagent_task,
    get_all_agents_directory
)
from backend.tools import dispatch_tool
from backend.fast_command_lexer import FastCommandLexer

client = TestClient(app)

def test_agents_directory_structure():
    res = get_all_agents_directory()
    assert res["success"] is True
    agents = res["agents"]
    assert isinstance(agents, list)
    assert len(agents) >= 12
    agent_names = {a["key"] for a in agents}
    expected = {
        "automation", "vision", "memory", "sentinel", "code",
        "github", "linkedin", "healing", "knowledge",
        "orchestrator", "vault", "mail"
    }
    assert expected.issubset(agent_names)

def test_api_agents_directory_endpoint():
    response = client.get("/api/agents/directory")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "agents" in data
    assert len(data["agents"]) >= 12
    assert data["total_agents"] >= 12

def test_api_agents_delegate_endpoint():
    response = client.post("/api/agents/delegate", json={
        "agent": "memory",
        "task": "status",
        "parameters": {}
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["agent_key"] == "memory"
    assert "details" in data

def test_tool_dispatch_subagent_telemetry():
    ui_cmd, result = dispatch_tool("get_all_agents_telemetry", {})
    assert result["result"] == "ok"
    assert result["success"] is True
    assert "agents" in result
    assert result["total_agents"] >= 12
    assert ui_cmd["action"] == "open_agents_hub"

def test_tool_dispatch_delegate_subagent():
    ui_cmd, result = dispatch_tool("delegate_to_subagent", {
        "target_agent": "sentinel",
        "task": "status"
    })
    assert result["result"] == "ok"
    delegation = result["delegation"]
    assert delegation["success"] is True
    assert delegation["agent_key"] == "sentinel"
    assert "Sentinel" in delegation["spoken_summary"]

def test_tool_dispatch_command_all_agents():
    ui_cmd, result = dispatch_tool("command_all_agents", {
        "command": "ping"
    })
    assert result["result"] == "ok"
    assert "summary" in result
    assert ui_cmd["action"] == "open_agents_hub"

def test_fast_lexer_open_agents_hub():
    lexer = FastCommandLexer()
    # Test english commands
    res1 = lexer.match("open agents hub")
    assert res1 is not None
    assert res1[0] == "open_agents_hub"
    assert "Sir" in res1[2]

    res2 = lexer.match("show all agents")
    assert res2 is not None
    assert res2[0] == "open_agents_hub"
    assert "Sir" in res2[2]

    # Test tamil command
    res3 = lexer.match("agents hub thora")
    assert res3 is not None
    assert res3[0] == "open_agents_hub"
    assert "Sir" in res3[2]
