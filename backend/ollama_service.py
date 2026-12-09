"""Local Ollama AI Engine & Function Calling Service for Friday AI Voice Assistant.

Supports offline local inference, streaming tokens, function calling, tool dispatching,
code intelligence, and system memory context using local models (e.g. llama3.2:latest,
qwen2.5-coder:7b, deepseek-r1:1.5b, moondream:latest, nomic-embed-text).
"""
import os
import logging
import json
import urllib.request
import urllib.error
from typing import Dict, List, Any, Optional, Iterator, Callable
from threading import Event

from backend.persona import get_friday_instruction, get_friday_instruction_local
from backend.memory_service import memory
from backend.tools import TOOL_DECLARATIONS, dispatch_tool

log = logging.getLogger("ollama-service")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_URL = os.getenv("OLLAMA_URL", f"{OLLAMA_HOST}/api/chat")
OLLAMA_TAGS_URL = f"{OLLAMA_HOST}/api/tags"

# Model configuration hierarchy: Prefer Llama 3.2 for personal conversation and Qwen 2.5 Coder for coding
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")
DEFAULT_CODE_MODEL = os.getenv("OLLAMA_CODE_MODEL", "qwen2.5-coder:7b")
DEFAULT_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")


def get_optimized_ollama_options(temperature: float = 0.4, max_tokens: int = 512) -> Dict[str, Any]:
    """Optimized hardware runtime options for RTX 5060 GPU offload and minimal CPU/RAM overhead.
    
    - num_gpu: 99 forces 100% layer offloading to NVIDIA RTX 5060 CUDA cores (0% CPU compute).
    - num_ctx: 4096 clamps the KV-cache window, saving ~1.5GB to 2.5GB VRAM.
    - num_thread: 8 bounds worker threads, avoiding core thrashing across 24 logical cores.
    - keep_alive: "20m" holds model residency in GPU VRAM to eliminate cold-start load delays.
    """
    return {
        "temperature": temperature,
        "num_gpu": 99,
        "num_ctx": 4096,
        "num_thread": 8,
        "num_predict": max_tokens,
        "top_k": 40,
        "top_p": 0.9,
    }


def get_installed_models() -> List[str]:
    """Retrieve list of locally installed model names from Ollama."""
    try:
        req = urllib.request.Request(OLLAMA_TAGS_URL, headers={"User-Agent": "Friday-AI/1.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return [m.get("name") for m in data.get("models", []) if m.get("name")]
    except Exception as e:
        log.warning("Could not fetch Ollama installed models: %s", e)
        return []


def resolve_model(requested_model: Optional[str] = None, role: str = "general") -> str:
    """Resolve the most appropriate installed model based on role and request."""
    installed = get_installed_models()
    if not installed:
        return requested_model or (DEFAULT_CODE_MODEL if role == "code" else DEFAULT_MODEL)

    target = requested_model or (DEFAULT_CODE_MODEL if role == "code" else DEFAULT_MODEL)

    # Check direct match or prefix match (e.g. 'llama3.2:latest' vs 'llama3.2')
    for m in installed:
        if m == target or m.startswith(f"{target}:") or target.startswith(f"{m}:"):
            return m

    # Role-based fallback (prioritizes 7b over 3b and 1.5b for code)
    if role == "code":
        coder_models = [m for m in installed if "coder" in m.lower() or "deepseek" in m.lower()]
        if coder_models:
            coder_models.sort(key=lambda x: (2 if "7b" in x else (1 if "3b" in x else 0)), reverse=True)
            return coder_models[0]

    # For general conversational chat, prioritize Llama 3.2 for high-speed dialogue and empathy
    if role == "general":
        llama_models = [m for m in installed if "llama3.2" in m.lower() or "llama" in m.lower()]
        if llama_models:
            return llama_models[0]

    # General fallback: return the first non-embedding model, or the first installed model
    text_models = [m for m in installed if "embed" not in m.lower()]
    return text_models[0] if text_models else installed[0]


def format_tools_for_ollama(user_prompt: str = "") -> List[Dict[str, Any]]:
    """Convert Friday TOOL_DECLARATIONS into Ollama OpenAI-compatible tool schemas.
    
    Dynamically prunes tool schemas based on user prompt intent.
    Passing all 191 tools (21,700+ tokens) overflows Llama 3.2's 4,096 KV cache.
    Pruning down to targeted subsets (<500 tokens) keeps latency under 150ms and prevents context choking.
    """
    if not user_prompt or not user_prompt.strip():
        # Default baseline tools when no specific prompt is passed (e.g. testing and core declarations)
        return [
            {"type": "function", "function": {"name": t["name"], "description": t.get("description", ""), "parameters": t.get("parameters", {})}}
            for t in TOOL_DECLARATIONS
        ]

    p = user_prompt.lower().strip()
    selected_names = set()

    # 1. Media Generation (Image & Video)
    if any(k in p for k in ["image", "photo", "picture", "draw", "flux", "generate image", "create image", "படம்", "வரை", "வரைய"]):
        selected_names.add("generate_image")
    if any(k in p for k in ["video", "clip", "animate", "movie", "generate video", "create video", "வீடியோ"]):
        selected_names.add("generate_video")

    # 2. Browser & Navigation
    if any(k in p for k in ["tab", "browser", "website", "url", "open site", "youtube", "டேப்"]):
        selected_names.update(["open_new_tab", "close_tab", "reopen_closed_tab", "switch_browser_tab", "open_youtube_search", "open_website"])

    # 3. Online Search & Queries
    if any(k in p for k in ["google", "search", "lookup", "find online", "search web", "தேடு"]):
        selected_names.update(["search_web", "open_google_search"])

    # 4. Volume & Audio Control
    if any(k in p for k in ["volume", "sound", "mute", "unmute", "louder", "quieter", "சத்தம்"]):
        selected_names.update(["change_system_volume", "set_volume", "mute", "unmute"])

    # 5. Brightness
    if any(k in p for k in ["brightness", "screen bright", "டிஸ்ப்ளே"]):
        selected_names.update(["set_brightness", "brightness_up", "brightness_down"])

    # 6. System Power & Windows
    if any(k in p for k in ["shutdown", "restart", "lock pc", "minimize", "மூடு", "பூட்டு"]):
        selected_names.update(["schedule_system_shutdown", "cancel_system_shutdown", "lock_pc", "minimize_all_windows"])

    # 7. App Launcher
    if any(k in p for k in ["open app", "launch", "open chrome", "open spotify", "open vscode", "open notepad", "திற"]):
        selected_names.update(["open_app", "close_app"])

    # 8. Coding & LeetCode
    if any(k in p for k in ["code", "leetcode", "python", "javascript", "bug", "write function", "algorithm", "கோடிங்"]):
        selected_names.update(["solve_leetcode_problem", "write_workspace_code", "find_symbol_in_workspace"])

    # 9. Git & GitHub
    if any(k in p for k in ["git", "github", "commit", "push", "branch", "repo"]):
        selected_names.update(["git_status", "git_commit_and_push", "git_create_branch", "upload_project_to_github"])

    # 10. LinkedIn
    if any(k in p for k in ["linkedin", "post", "carousel", "பதிவு"]):
        selected_names.update(["generate_linkedin_post", "publish_linkedin_post", "capture_learning_screenshot_post"])

    # 11. Screen Vision
    if any(k in p for k in ["screen", "look at my screen", "vision", "ocr", "see this", "ஸ்கிரீன்"]):
        selected_names.update(["analyze_screen_with_vision", "start_screen_vision", "stop_screen_vision"])

    # 12. Weather
    if any(k in p for k in ["weather", "temperature", "forecast", "மழை", "வானிலை"]):
        selected_names.add("get_weather")

    # If pure conversational or knowledge question, return empty to avoid any context bloat!
    if not selected_names:
        return []

    ollama_tools = []
    for tool in TOOL_DECLARATIONS:
        name = tool.get("name")
        if name in selected_names:
            desc = tool.get("description", "")
            params = tool.get("parameters", {"type": "object", "properties": {}})
            ollama_tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": desc,
                    "parameters": params
                }
            })
    return ollama_tools


def stream_chat_with_ollama(
    user_prompt: str,
    model_name: Optional[str] = None,
    system_lang: str = "English",
    role: str = "general",
    include_tools: bool = True,
    user_id: str = "stark_prime",
    user_role: str = "master",
    cancelled: Optional[Event] = None,
    can_start_tool: Optional[Callable[[], bool]] = None,
    request_timeout: float = 120,
) -> Iterator[Dict[str, Any]]:
    """Execute a real-time streaming turn with local Ollama LLM, yielding tokens and tool events."""
    actual_model = resolve_model(model_name, role=role)
    system_instruction = get_friday_instruction_local(system_lang, user_role=user_role) + "\n" + memory.get_context_summary(user_id=user_id)
    
    messages = [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": user_prompt}
    ]

    payload: Dict[str, Any] = {
        "model": actual_model,
        "messages": messages,
        "stream": True,
        "keep_alive": "20m",
        "options": get_optimized_ollama_options(temperature=0.4, max_tokens=512)
    }

    if include_tools:
        targeted_tools = format_tools_for_ollama(user_prompt)
        if targeted_tools:
            payload["tools"] = targeted_tools

    yield {"type": "start", "model": actual_model}

    try:
        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(OLLAMA_URL, data=req_data, headers={"Content-Type": "application/json"})
        
        tool_calls = []
        full_text = ""
        
        with urllib.request.urlopen(req, timeout=request_timeout) as resp:
            for line in resp:
                if cancelled is not None and cancelled.is_set():
                    return
                if not line or not line.strip():
                    continue
                chunk_data = json.loads(line.decode("utf-8"))
                msg = chunk_data.get("message", {})
                tcs = msg.get("tool_calls")
                if tcs:
                    tool_calls.extend(tcs)
                content = msg.get("content", "")
                if content:
                    full_text += content
                    yield {"type": "token", "text": content}
                if chunk_data.get("done", False):
                    break

        # If model invoked tools, execute them and stream follow-up explanation
        if tool_calls and include_tools:
            executed_actions = []
            messages.append({"role": "assistant", "content": full_text, "tool_calls": tool_calls})
            for tc in tool_calls:
                func = tc.get("function", {})
                tool_name = func.get("name")
                tool_args = func.get("arguments", {})
                if isinstance(tool_args, str):
                    try:
                        tool_args = json.loads(tool_args)
                    except Exception:
                        tool_args = {}

                yield {"type": "tool_start", "tool": tool_name, "args": tool_args}
                if (can_start_tool is not None and not can_start_tool()) or (
                    cancelled is not None and cancelled.is_set()
                ):
                    return
                play_cmd, tool_res = dispatch_tool(tool_name, tool_args)
                executed_actions.append({"tool": tool_name, "args": tool_args, "result": tool_res, "play": play_cmd})
                yield {"type": "tool_done", "tool": tool_name, "result": tool_res, "play": play_cmd}

                messages.append({
                    "role": "tool",
                    "content": json.dumps(tool_res) if not isinstance(tool_res, str) else tool_res,
                    "name": tool_name
                })

            if cancelled is not None and cancelled.is_set():
                return
            followup_payload = {
                "model": actual_model,
                "messages": messages,
                "stream": True,
                "keep_alive": "20m",
                "options": get_optimized_ollama_options(temperature=0.3, max_tokens=512)
            }
            f_req_data = json.dumps(followup_payload).encode("utf-8")
            f_req = urllib.request.Request(OLLAMA_URL, data=f_req_data, headers={"Content-Type": "application/json"})
            
            followup_text = ""
            with urllib.request.urlopen(f_req, timeout=request_timeout) as f_resp:
                for f_line in f_resp:
                    if cancelled is not None and cancelled.is_set():
                        return
                    if not f_line or not f_line.strip():
                        continue
                    f_chunk = json.loads(f_line.decode("utf-8"))
                    f_content = f_chunk.get("message", {}).get("content", "")
                    if f_content:
                        followup_text += f_content
                        yield {"type": "token", "text": f_content}
                    if f_chunk.get("done", False):
                        break
            full_text = (full_text + " " + followup_text).strip() if full_text else followup_text

        if cancelled is not None and cancelled.is_set():
            return

        # Securely persist turn to local SQLite memory
        memory.add_turn("user", user_prompt, user_id=user_id)
        if full_text:
            memory.add_turn("friday", full_text, user_id=user_id)

        yield {"type": "done", "full_text": full_text or "Done.", "model": actual_model}

    except urllib.error.URLError as e:
        log.error("Ollama streaming connection error: %s", e)
        yield {"type": "error", "error": f"Could not connect to local Ollama on {OLLAMA_URL}. Ensure Ollama is running."}
    except Exception as e:
        log.error("Ollama streaming execution error: %s", e)
        yield {"type": "error", "error": str(e)}


def chat_with_ollama(
    user_prompt: str,
    model_name: Optional[str] = None,
    system_lang: str = "English",
    role: str = "general",
    include_tools: bool = True,
    user_id: str = "stark_prime",
    user_role: str = "master"
) -> Dict[str, Any]:
    """Execute a complete synchronous turn with local Ollama LLM, including tool call resolution."""
    actual_model = resolve_model(model_name, role=role)
    system_instruction = get_friday_instruction_local(system_lang, user_role=user_role) + "\n" + memory.get_context_summary(user_id=user_id)
    
    messages = [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": user_prompt}
    ]

    payload: Dict[str, Any] = {
        "model": actual_model,
        "messages": messages,
        "stream": False,
        "keep_alive": "20m",
        "options": get_optimized_ollama_options(temperature=0.4, max_tokens=512)
    }

    if include_tools:
        targeted_tools = format_tools_for_ollama(user_prompt)
        if targeted_tools:
            payload["tools"] = targeted_tools

    try:
        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(OLLAMA_URL, data=req_data, headers={"Content-Type": "application/json"})
        
        with urllib.request.urlopen(req, timeout=120) as resp:
            resp_body = json.loads(resp.read().decode("utf-8"))

        message = resp_body.get("message", {})
        tool_calls = message.get("tool_calls", [])
        executed_actions = []

        if tool_calls and include_tools:
            messages.append(message)
            for tc in tool_calls:
                func = tc.get("function", {})
                tool_name = func.get("name")
                tool_args = func.get("arguments", {})

                if isinstance(tool_args, str):
                    try:
                        tool_args = json.loads(tool_args)
                    except Exception:
                        tool_args = {}

                log.info("Ollama requested tool call: %s with args %s", tool_name, tool_args)
                play_cmd, tool_res = dispatch_tool(tool_name, tool_args)
                executed_actions.append({"tool": tool_name, "args": tool_args, "result": tool_res, "play": play_cmd})

                messages.append({
                    "role": "tool",
                    "content": json.dumps(tool_res) if not isinstance(tool_res, str) else tool_res,
                    "name": tool_name
                })

            followup_payload = {
                "model": actual_model,
                "messages": messages,
                "stream": False,
                "keep_alive": "20m",
                "options": get_optimized_ollama_options(temperature=0.3, max_tokens=512)
            }
            followup_req_data = json.dumps(followup_payload).encode("utf-8")
            followup_req = urllib.request.Request(OLLAMA_URL, data=followup_req_data, headers={"Content-Type": "application/json"})
            
            with urllib.request.urlopen(followup_req, timeout=120) as f_resp:
                f_resp_body = json.loads(f_resp.read().decode("utf-8"))
                final_text = f_resp_body.get("message", {}).get("content", "")
        else:
            final_text = message.get("content", "")

        # Save turn to local SQLite memory
        memory.add_turn("user", user_prompt, user_id=user_id)
        if final_text:
            memory.add_turn("friday", final_text, user_id=user_id)

        return {
            "success": True,
            "response": final_text or "Done.",
            "tool_actions": executed_actions,
            "model": actual_model
        }

    except urllib.error.URLError as e:
        log.error("Ollama connection error: %s", e)
        return {"success": False, "error": f"Could not connect to local Ollama server on {OLLAMA_URL}. Ensure Ollama is running."}
    except Exception as e:
        log.error("Ollama execution error: %s", e)
        return {"success": False, "error": str(e)}


def chat_with_ollama_coder(
    prompt: str,
    language: str = "Python 3"
) -> Dict[str, Any]:
    """Dedicated code synthesis and LeetCode solving via local code model."""
    coder_instruction = (
        f"You are Friday's Code Intelligence Engine. Provide optimal, correct, clean {language} solutions "
        "with time and space complexity explanations. Return markdown fenced code."
    )
    actual_model = resolve_model(DEFAULT_CODE_MODEL, role="code")
    messages = [
        {"role": "system", "content": coder_instruction},
        {"role": "user", "content": prompt}
    ]
    payload = {
        "model": actual_model,
        "messages": messages,
        "stream": False,
        "keep_alive": "20m",
        "options": get_optimized_ollama_options(temperature=0.2, max_tokens=1024)
    }
    try:
        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(OLLAMA_URL, data=req_data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            resp_body = json.loads(resp.read().decode("utf-8"))
        content = resp_body.get("message", {}).get("content", "")
        return {
            "success": True,
            "response": content,
            "model": actual_model
        }
    except Exception as e:
        log.error("Ollama coder execution error: %s", e)
        return {"success": False, "error": str(e)}
