"""Frontier Multimodal Deep Reasoning Co-Processor ("Pro Brain") for Friday.

Connects Friday to Google's flagship reasoning models (Gemini 3.1 Pro Preview
with automatic fallback to Gemini 3.5 Flash with Extended Thinking).

Provides deep Python code reasoning, architectural design, AST bug diagnosis,
and multi-file workspace analysis.
"""
import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from google import genai
from google.genai import types

log = logging.getLogger("live-dj.pro_reasoning")

# Preferred models in priority order
PRIMARY_MODEL = os.getenv("DEEP_REASONING_MODEL", "gemini-3.1-pro-preview")
FALLBACK_MODELS = ["gemini-3.5-flash", "gemini-3.1-flash-lite"]

class ProReasoningAgent:
    def __init__(self):
        self.client = genai.Client()
        self.workspace_root = Path(__file__).resolve().parents[1]

    def _get_workspace_snippet(self, max_files: int = 5) -> str:
        """Collect recent Python files and structure for context."""
        try:
            snippets = []
            backend_dir = self.workspace_root / "backend"
            if backend_dir.exists():
                py_files = sorted(backend_dir.glob("*.py"), key=lambda p: p.stat().st_mtime, reverse=True)
                for f in py_files[:max_files]:
                    try:
                        content = f.read_text(encoding="utf-8", errors="ignore")[:1500]
                        snippets.append(f"--- File: backend/{f.name} (first 1500 chars) ---\n{content}\n")
                    except Exception:
                        pass
            return "\n".join(snippets)
        except Exception as e:
            return f"Workspace scan note: {e}"

    def reason_and_solve(
        self,
        task: str,
        code_context: Optional[str] = None,
        include_workspace: bool = False,
        task_type: str = "python_coding"
    ) -> Dict[str, Any]:
        """Perform deep reasoning and code generation with extended thinking."""
        clean_task = (task or "").strip()
        if not clean_task:
            return {"success": False, "error": "Task cannot be empty."}

        # Build comprehensive system and user prompt
        system_prompt = (
            "You are Friday's Frontier Deep Reasoning Brain powered by Google Gemini Pro. "
            "You are an omniscient senior Python architect and systems engineer. "
            "When presented with a task or bug: "
            "1. Deeply analyze the underlying cause or architectural need. "
            "2. Provide an authoritative, high-efficiency, production-grade Python solution with strict type annotations. "
            "3. Format your response into: "
            "   - 🔍 **Root Cause & Diagnosis** "
            "   - 💡 **Architectural Solution & Code** "
            "   - ⚡ **Performance & Best Practices** "
            "4. Keep the summary punchy so Friday can easily speak the key conclusion aloud."
        )

        user_content_parts = [f"Task / Question:\n{clean_task}\n"]

        if code_context:
            user_content_parts.append(f"Provided Code Context:\n```python\n{code_context}\n```\n")

        if include_workspace:
            ws_context = self._get_workspace_snippet()
            user_content_parts.append(f"Active Workspace Context:\n{ws_context}\n")

        full_prompt = "\n".join(user_content_parts)

        # Try models in priority order with thinking config
        models_to_try = [PRIMARY_MODEL] + [m for m in FALLBACK_MODELS if m != PRIMARY_MODEL]
        last_error = None

        for model_name in models_to_try:
            try:
                log.info(f"Consulting Pro Reasoning Brain with model: {model_name}")
                config = types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2,
                    thinking_config=types.ThinkingConfig(thinking_budget=1024)
                )

                resp = self.client.models.generate_content(
                    model=model_name,
                    contents=full_prompt,
                    config=config
                )

                if resp and resp.text:
                    output_text = resp.text.strip()
                    # Extract a clean, natural spoken summary
                    clean_first = output_text.replace("#", "").replace("*", "").replace("🔍", "").replace("💡", "").replace("⚡", "").strip()
                    first_line = clean_first.split("\n")[0].strip()
                    spoken_summary = first_line[:220] if first_line else f"Completed deep reasoning analysis for {clean_task}."

                    return {
                        "success": True,
                        "model_used": model_name,
                        "task": clean_task,
                        "spoken_summary": spoken_summary,
                        "solution": output_text,
                        "message": f"Deep reasoning completed successfully using {model_name}."
                    }
            except Exception as e:
                err_str = str(e)
                log.warning(f"Model {model_name} failed: {err_str[:120]}... Attempting fallback.")
                last_error = err_str

        # Autonomous Fallback to Local DeepSeek-R1 Chain-of-Thought Engine
        try:
            log.info("Cloud reasoning unavailable; falling back to local DeepSeek-R1 CoT Reasoning Engine.")
            local_res = self._reason_with_local_r1(clean_task, full_prompt, system_prompt)
            if local_res.get("success"):
                return local_res
        except Exception as local_e:
            log.warning(f"Local DeepSeek-R1 fallback notice: {local_e}")

        return {
            "success": False,
            "error": f"All reasoning models exhausted. Last error: {last_error}",
            "task": clean_task
        }

    def _reason_with_local_r1(self, clean_task: str, user_prompt: str, system_prompt: str) -> Dict[str, Any]:
        """Perform local chain-of-thought deep reasoning using Ollama deepseek-r1:1.5b."""
        import urllib.request
        import json
        import re

        payload = {
            "model": "deepseek-r1:1.5b",
            "prompt": f"{system_prompt}\n\n{user_prompt}",
            "stream": False,
            "options": {
                "temperature": 0.3
            }
        }
        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request("http://localhost:11434/api/generate", data=req_data, headers={"Content-Type": "application/json"})
        
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw_output = data.get("response", "").strip()

        # Extract <think> reasoning chain if present
        think_match = re.search(r"<think>(.*?)</think>", raw_output, re.DOTALL)
        reasoning_trace = think_match.group(1).strip() if think_match else ""
        solution = re.sub(r"<think>.*?</think>", "", raw_output, flags=re.DOTALL).strip()

        clean_first = solution.replace("#", "").replace("*", "").strip()
        first_line = clean_first.split("\n")[0].strip() if clean_first else f"Deep reasoning completed for {clean_task}."

        return {
            "success": True,
            "model_used": "deepseek-r1:1.5b (Local CoT)",
            "task": clean_task,
            "spoken_summary": first_line[:220],
            "reasoning_trace": reasoning_trace,
            "solution": solution,
            "message": "Local DeepSeek-R1 chain-of-thought reasoning completed successfully."
        }

    def get_status(self) -> Dict[str, Any]:
        """Return model engine status and configuration."""
        return {
            "status": "online",
            "primary_model": PRIMARY_MODEL,
            "fallback_models": FALLBACK_MODELS,
            "engine": "Frontier Gemini Pro Multimodal Reasoning",
            "workspace_root": str(self.workspace_root)
        }

# Global singleton
pro_reasoning_agent = ProReasoningAgent()
