"""Spider-Sense Sentinel & Telemetry Agent Microservice for Friday.

Runs on Port 8004.
Exposes REST endpoints for hardware telemetry, spider-sense alerts, system specs, volume, and health checks.
"""
import logging
from typing import Dict, Any, Optional
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.hardware_service import get_detailed_hardware_specs, get_full_health_report, get_wifi_status
from backend.spider_sense import get_spider_sense_status
from backend.system_controls import get_system_telemetry, set_brightness
from backend.system_volume import change_system_volume
from backend.system_service import (
    get_system_info, get_ip_address,
    schedule_system_shutdown, cancel_system_shutdown, get_system_shutdown_status
)
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("sentinel-agent")

app = FastAPI(title="Friday Spider-Sense Sentinel Agent", version="1.0.0")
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

@app.get("/api/sentinel/status")
async def get_status():
    spider = get_spider_sense_status()
    telemetry = get_system_telemetry()
    return {
        "success": True,
        "agent": "Spider-Sense Sentinel & Telemetry Agent",
        "port": 8004,
        "spider_sense": spider,
        "telemetry": telemetry
    }

@app.post("/api/sentinel/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecuteRequest):
    tool_name = req.name
    args = req.args or {}
    log.info("Sentinel Agent executing tool '%s' with args: %s", tool_name, args)

    try:
        if tool_name == "get_detailed_hardware_specs":
            res = get_detailed_hardware_specs()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "get_spider_sense_status":
            res = get_spider_sense_status()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "get_system_telemetry":
            res = get_system_telemetry()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "get_full_health_report":
            res = get_full_health_report()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "get_wifi_status":
            res = get_wifi_status()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "get_system_info":
            res = get_system_info()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name == "get_ip_address":
            res = get_ip_address()
            return {"success": True, "tool_name": tool_name, "execution_result": res}
        elif tool_name in ["change_system_volume", "volume_up", "volume_down", "set_volume", "mute", "unmute"]:
            action = args.get("action", tool_name)
            if tool_name in ["volume_up", "volume_down", "set_volume", "mute", "unmute"]:
                action = tool_name
            level = args.get("level", None)
            if level is None:
                level = args.get("volume", None)
            res = change_system_volume(action, level)
            return {
                "success": True,
                "tool_name": tool_name,
                "execution_result": {"volume": res, "action": action, "success": True},
                "play_command": {"action": action, "value": res}
            }
        elif tool_name in ["set_brightness", "brightness_down", "brightness_up"]:
            level = args.get("level", None)
            delta = args.get("delta", None)
            action = "down" if tool_name == "brightness_down" else ("up" if tool_name == "brightness_up" else args.get("action", ""))
            res = set_brightness(level=level, action=action, delta=delta)
            return {
                "success": True,
                "tool_name": tool_name,
                "execution_result": res,
                "play_command": {"action": tool_name, "value": res.get("brightness", 50)}
            }
        elif tool_name == "schedule_system_shutdown":
            target_time = args.get("target_time")
            minutes = args.get("minutes")
            seconds = args.get("seconds")
            reason = args.get("reason", "Friday AI Scheduled Shutdown")
            res = schedule_system_shutdown(seconds=seconds, target_time=target_time, minutes=minutes, reason=reason)
            return {
                "success": res.get("success", True),
                "tool_name": tool_name,
                "execution_result": res,
                "play_command": {"action": "system_shutdown", "status": res}
            }
        elif tool_name == "cancel_system_shutdown":
            res = cancel_system_shutdown()
            return {
                "success": True,
                "tool_name": tool_name,
                "execution_result": res,
                "play_command": {"action": "cancel_shutdown", "status": res}
            }
        elif tool_name == "get_system_shutdown_status":
            res = get_system_shutdown_status()
            return {
                "success": True,
                "tool_name": tool_name,
                "execution_result": res
            }
        else:
            return {"success": False, "tool_name": tool_name, "error": f"Unknown sentinel tool: {tool_name}"}
    except Exception as e:
        log.error("Sentinel tool error (%s): %s", tool_name, e)
        return {"success": False, "tool_name": tool_name, "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8004)
