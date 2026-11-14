"""Vision & Multimodal Agent Microservice for Friday.

Runs on Port 8002.
Exposes REST endpoints for vision analysis, desktop frame capture, and local VLM optical understanding.
"""
import logging
from typing import Dict, Any, Optional
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from backend.vision_service import capture_vision_frame, analyze_screen_with_local_vlm
from backend.security_config import ALLOWED_ORIGIN_REGEX, require_agent_ipc_auth

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("vision-agent")

app = FastAPI(title="Friday Vision Agent", version="1.1.0")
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

class VisionAnalyzeRequest(BaseModel):
    prompt: Optional[str] = "Describe what is on this computer screen in detail."
    model: Optional[str] = "moondream"
    image_path: Optional[str] = None

@app.get("/api/vision/status")
async def get_status():
    return {
        "success": True,
        "agent": "Vision & Multimodal Agent",
        "port": 8002,
        "capabilities": [
            "capture_vision_frame",
            "take_screenshot",
            "analyze_screen_with_local_vlm",
            "moondream_vlm"
        ]
    }

@app.post("/api/vision/analyze")
async def analyze_screen_endpoint(req: VisionAnalyzeRequest):
    """Direct visual question answering on screen using local Ollama moondream VLM."""
    res = analyze_screen_with_local_vlm(prompt=req.prompt, image_path=req.image_path, model=req.model)
    return res

@app.post("/api/vision/execute", dependencies=[Depends(require_agent_ipc_auth)])
async def execute_tool(req: ToolExecuteRequest):
    tool_name = req.name
    args = req.args or {}
    log.info("Vision Agent executing tool '%s' with args: %s", tool_name, args)

    if tool_name in ["capture_vision_frame", "take_screenshot"]:
        res = capture_vision_frame()
        return {"success": True, "tool_name": tool_name, "execution_result": res}
    elif tool_name in ["analyze_screen", "analyze_screen_with_local_vlm", "describe_screen", "analyze_screen_with_vision"]:
        prompt = args.get("prompt") or args.get("question") or "Describe what is on this computer screen in detail."
        res = analyze_screen_with_local_vlm(prompt=prompt)
        return {"success": True, "tool_name": tool_name, "execution_result": res}
    else:
        return {"success": False, "tool_name": tool_name, "error": f"Unknown vision tool: {tool_name}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
