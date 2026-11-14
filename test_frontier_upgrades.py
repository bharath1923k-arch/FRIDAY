import os
import sys
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.routine_engine import (
    create_custom_recipe,
    list_custom_recipes,
    delete_custom_recipe,
    execute_routine
)
from backend.afk_service import record_afk_session, get_afk_briefing
from backend.browser_agent import (
    browser_navigate_and_read,
    browser_search_and_extract
)
from backend.persona import get_friday_instruction

def test_tool_declarations():
    print(f"[TEST 1] Verifying TOOL_DECLARATIONS count...")
    assert len(TOOL_DECLARATIONS) >= 96, f"Expected at least 96 tools, found {len(TOOL_DECLARATIONS)}"
    names = {t["name"] for t in TOOL_DECLARATIONS}
    expected_new = {
        "create_custom_recipe",
        "list_custom_recipes",
        "delete_custom_recipe",
        "record_afk_session",
        "get_afk_briefing",
        "browser_navigate_and_read",
        "browser_search_and_extract",
        "browser_take_screenshot",
        "consult_pro_model"
    }
    for exp in expected_new:
        assert exp in names, f"Missing tool declaration: {exp}"
    print(f"  --> PASS: All 96 tools registered properly including consult_pro_model.")

def test_custom_recipes():
    print(f"[TEST 2] Testing Custom Voice Recipes...")
    # Create with list of steps
    res1 = create_custom_recipe(
        "frontier_test_routine",
        [
            {"action": "set_volume", "level": 45},
            {"action": "auto", "command": "echo Friday Macro Test"}
        ],
        "Frontier automated test routine"
    )
    assert res1.get("success"), f"Failed to create recipe: {res1}"
    print(f"  --> Recipe creation successful: {res1['recipe_name']}")

    # List recipes
    recipes = list_custom_recipes()
    found = any(r["name"] == "frontier_test_routine" for r in recipes)
    assert found, "Created recipe not found in list_custom_recipes()"
    print(f"  --> Recipe listed successfully. Total custom recipes: {len(recipes)}")

    # Execute routine
    exec_res = execute_routine("frontier_test_routine")
    assert exec_res.get("found") and exec_res.get("success"), f"Failed executing routine: {exec_res}"
    print(f"  --> Recipe execution successful: {exec_res['message']}")

    # Delete recipe
    del_res = delete_custom_recipe("frontier_test_routine")
    assert del_res.get("success"), f"Failed to delete recipe: {del_res}"
    print(f"  --> Recipe deleted successfully: {del_res['message']}")

def test_afk_service():
    print(f"[TEST 3] Testing AFK Executive Briefing Service...")
    away_res = record_afk_session("away")
    assert away_res.get("success") and away_res.get("status") == "away"
    print(f"  --> Recorded departure: {away_res['status']}")

    return_res = record_afk_session("returned")
    assert return_res.get("success") and return_res.get("status") == "returned"
    print(f"  --> Recorded return: {return_res['status']}")

    briefing = get_afk_briefing(hours_away=1.0)
    assert briefing.get("success")
    assert "spoken_summary" in briefing
    assert "telemetry_overview" in briefing
    print(f"  --> Briefing summary generated ({len(briefing['spoken_summary'])} chars): {briefing['spoken_summary']}")

def test_browser_agent():
    print(f"[TEST 4] Testing Browser Agent (Playwright)...")
    # Test safe navigation to example.com
    read_res = browser_navigate_and_read("https://example.com", extract_mode="headings")
    assert read_res.get("success"), f"Browser navigation failed: {read_res}"
    assert "example" in read_res.get("title", "").lower() or "example" in read_res.get("content", "").lower()
    print(f"  --> Browser navigated and read title: {read_res.get('title')}")

def test_dispatch_tool_frontier():
    print(f"[TEST 5] Testing dispatch_tool for all frontier tools...")
    # 1. create_custom_recipe
    _, r1 = dispatch_tool("create_custom_recipe", {
        "name": "voice_deploy_macro",
        "steps": [{"action": "auto", "command": "echo Macro"}],
        "description": "Voice deployed macro"
    })
    assert r1.get("result") == "ok" and r1.get("recipe_status", {}).get("success")
    print(f"  --> Dispatched create_custom_recipe OK")

    # 2. list_custom_recipes
    _, r2 = dispatch_tool("list_custom_recipes", {})
    assert r2.get("result") == "ok"
    assert any(x["name"] == "voice_deploy_macro" for x in r2.get("custom_recipes", []))
    print(f"  --> Dispatched list_custom_recipes OK")

    # 3. delete_custom_recipe
    _, r3 = dispatch_tool("delete_custom_recipe", {"name": "voice_deploy_macro"})
    assert r3.get("result") == "ok" and r3.get("delete_status", {}).get("success")
    print(f"  --> Dispatched delete_custom_recipe OK")

    # 4. record_afk_session
    _, r4 = dispatch_tool("record_afk_session", {"status": "away"})
    assert r4.get("result") == "ok"
    _, r4_ret = dispatch_tool("record_afk_session", {"status": "returned"})
    assert r4_ret.get("result") == "ok"
    print(f"  --> Dispatched record_afk_session OK")

    # 5. get_afk_briefing
    _, r5 = dispatch_tool("get_afk_briefing", {"hours_away": 1.5})
    assert r5.get("result") == "ok" and r5.get("afk_briefing", {}).get("success")
    print(f"  --> Dispatched get_afk_briefing OK")

    # 6. browser_navigate_and_read
    _, r6 = dispatch_tool("browser_navigate_and_read", {"url": "https://example.com", "extract_mode": "text"})
    assert r6.get("result") == "ok" and r6.get("browser_data", {}).get("success")
    print(f"  --> Dispatched browser_navigate_and_read OK")

def test_api_hud_overview():
    print(f"[TEST 6] Testing /api/hud/overview FastAPI endpoint...")
    from fastapi.testclient import TestClient
    from backend.raw_server import app

    client = TestClient(app)
    spidy_pin = os.getenv("SPIDY_PIN", "").strip()
    response = client.get("/api/hud/overview", headers={"X-Spidy-PIN": spidy_pin})
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert data.get("success") is True
    assert "active_tasks" in data
    assert "learned_facts" in data
    assert "custom_recipes" in data
    assert "recent_journals" in data
    assert "mood_state" in data
    print(f"  --> /api/hud/overview returned valid payload with keys: {list(data.keys())}")

def test_persona_instructions():
    print(f"[TEST 7] Verifying Persona Prompt Instructions...")
    instructions = get_friday_instruction()
    assert "Friday Recipes" in instructions
    assert "AFK Desktop Briefing" in instructions
    assert "Autonomous Browser Agent" in instructions
    assert "Holographic HUD" in instructions
    assert "Frontier Multimodal Deep Reasoning Co-Processor" in instructions
    assert "consult_pro_model" in instructions
    print(f"  --> Persona system instructions contains all Frontier & Pro directives.")

def test_pro_reasoning_coprocessor():
    print(f"[TEST 8] Testing Frontier Gemini Pro Multimodal Reasoning Brain...")
    from backend.pro_reasoning_agent import pro_reasoning_agent
    from fastapi.testclient import TestClient
    from backend.raw_server import app

    # 1. Agent unit solve
    res = pro_reasoning_agent.reason_and_solve(
        task="Optimize Python list deduplication preserving order",
        code_context="def dedup(lst):\n    return list(set(lst))",
        include_workspace=False
    )
    assert res.get("success"), f"Pro reasoning failed: {res}"
    assert "spoken_summary" in res
    assert res.get("model_used") in ["gemini-3.1-pro-preview", "gemini-3.5-flash", "gemini-3.1-flash-lite"]
    print(f"  --> Pro reasoning agent solve successful using model: {res.get('model_used')}")

    # 2. Dispatch tool check
    _, d_res = dispatch_tool("consult_pro_model", {
        "task": "Explain Python GIL in 1 sentence",
        "include_workspace": False
    })
    assert d_res.get("result") == "ok"
    assert d_res.get("pro_reasoning", {}).get("success")
    print(f"  --> Dispatched consult_pro_model tool OK")

    # 3. FastAPI endpoints check
    client = TestClient(app)
    spidy_pin = os.getenv("SPIDY_PIN", "").strip()
    st = client.get("/api/pro/status", headers={"X-Spidy-PIN": spidy_pin})
    assert st.status_code == 200 and st.json().get("status") == "online"
    print(f"  --> /api/pro/status endpoint OK")

if __name__ == "__main__":
    print("==================================================")
    print("RUNNING FRONTIER UPGRADES RALPH LOOP VERIFICATION")
    print("==================================================")
    test_tool_declarations()
    test_custom_recipes()
    test_afk_service()
    test_browser_agent()
    test_dispatch_tool_frontier()
    test_api_hud_overview()
    test_persona_instructions()
    test_pro_reasoning_coprocessor()
    print("==================================================")
    print("ALL TESTS PASSED WITH EXIT CODE 0! SUCCESS!")
    print("==================================================")
