"""Voice Routine & Macro Automation Engine for Friday AI Voice Agent.

Executes predefined suit modes and user-created custom multi-step "Friday Recipes":
- Predefined: Work Mode, Gaming Mode, Night Mode, Quiet Mode, Web-Shooter, Stark Dev Lab.
- Custom Recipes: User-defined multi-action pipelines stored in SQLite (e.g. Morning Standup, Deploy Mode).
"""
import logging
import sqlite3
import json
from pathlib import Path
from typing import Dict, Any, List, Union

from backend.system_service import open_app, open_website, minimize_all_windows
from backend.system_volume import change_system_volume
from backend.system_controls import set_brightness
from backend.hardware_service import toggle_microphone
from backend.spotify_service import search_playlist
from backend.terminal_service import execute_terminal_command

log = logging.getLogger("live-dj.routine_engine")
DB_FILE = Path(__file__).resolve().parents[1] / "friday_memory.db"


def _get_conn():
    conn = sqlite3.connect(DB_FILE, timeout=10.0)
    return conn


def _init_recipes_table():
    try:
        with _get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS custom_recipes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT DEFAULT '',
                    steps_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
    except Exception as e:
        log.warning(f"Error initializing custom_recipes table: {e}")

_init_recipes_table()


def create_custom_recipe(name: str, steps: Union[List[Dict[str, Any]], str], description: str = "") -> Dict[str, Any]:
    """Create or overwrite a custom voice routine macro recipe.
    
    Steps can be a JSON array or list of action dicts, e.g.:
    [
        {"action": "open_app", "target": "vs code"},
        {"action": "open_website", "target": "https://github.com"},
        {"action": "volume", "level": 40},
        {"action": "terminal", "command": "git status"}
    ]
    """
    clean_name = (name or "").strip().lower()
    if not clean_name:
        return {"success": False, "error": "Recipe name is required."}

    parsed_steps = []
    if isinstance(steps, str):
        try:
            parsed_steps = json.loads(steps)
        except Exception:
            # Parse human-readable lines or comma-separated steps
            lines = [s.strip() for s in steps.split("\n") if s.strip()]
            for line in lines:
                parsed_steps.append({"action": "auto", "command": line})
    elif isinstance(steps, list):
        parsed_steps = steps

    if not parsed_steps:
        return {"success": False, "error": "At least one step action is required for the recipe."}

    steps_str = json.dumps(parsed_steps)

    try:
        with _get_conn() as conn:
            conn.execute("""
                INSERT INTO custom_recipes (name, description, steps_json)
                VALUES (?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    description = excluded.description,
                    steps_json = excluded.steps_json
            """, (clean_name, description.strip(), steps_str))
            conn.commit()

        return {
            "success": True,
            "recipe_name": clean_name,
            "total_steps": len(parsed_steps),
            "description": description or f"Custom voice recipe '{clean_name}'",
            "message": f"Successfully created recipe '{clean_name}' with {len(parsed_steps)} automated steps."
        }
    except Exception as e:
        log.error(f"Error saving recipe {clean_name}: {e}")
        return {"success": False, "error": str(e)}


def list_custom_recipes() -> List[Dict[str, Any]]:
    """List all custom voice routine macro recipes."""
    try:
        with _get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, name, description, steps_json, created_at FROM custom_recipes ORDER BY id ASC")
            recipes = []
            for row in cur.fetchall():
                try:
                    steps = json.loads(row[3])
                except Exception:
                    steps = []
                recipes.append({
                    "id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "steps": steps,
                    "step_count": len(steps),
                    "created_at": row[4]
                })
            return recipes
    except Exception as e:
        log.warning(f"Error listing recipes: {e}")
        return []


def delete_custom_recipe(name: str) -> Dict[str, Any]:
    """Delete a custom voice recipe."""
    clean_name = (name or "").strip().lower()
    try:
        with _get_conn() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM custom_recipes WHERE name = ?", (clean_name,))
            conn.commit()
            if cur.rowcount > 0:
                return {"success": True, "message": f"Deleted custom recipe '{clean_name}'."}
            return {"success": False, "message": f"Recipe '{clean_name}' not found."}
    except Exception as e:
        return {"success": False, "error": str(e)}


def _execute_step(step: Dict[str, Any]) -> str:
    """Execute an individual recipe step action."""
    act = (step.get("action") or "").lower().strip()
    target = step.get("target") or step.get("value") or step.get("command") or ""

    if act in ["open_app", "launch_app"]:
        res = open_app(str(target))
        return f"Launched app {target}"
    elif act in ["open_website", "open_url", "browser"]:
        res = open_website(str(target))
        return f"Opened website {target}"
    elif act in ["volume", "set_volume"]:
        lvl = int(step.get("level", 50))
        change_system_volume("set_volume", lvl)
        return f"Set volume to {lvl}%"
    elif act in ["brightness", "set_brightness"]:
        lvl = int(step.get("level", 80))
        set_brightness(lvl)
        return f"Set brightness to {lvl}%"
    elif act in ["terminal", "run_command", "cmd"]:
        cmd_res = execute_terminal_command(str(target))
        return f"Executed command '{target}'"
    elif act in ["mute", "quiet"]:
        change_system_volume("mute")
        toggle_microphone("mute")
        return "Muted system and microphone"
    elif act in ["minimize", "clear_windows"]:
        minimize_all_windows()
        return "Minimized all desktop windows"
    elif act in ["music", "spotify"]:
        sp_data = search_playlist(str(target) or "lofi chill")
        return f"Loaded playlist for '{target}'"
    elif act == "auto":
        # Heuristic command parsing
        t_str = str(target).lower()
        if t_str.startswith("http"):
            open_website(target)
            return f"Opened {target}"
        elif "git " in t_str or "npm " in t_str or "dir" in t_str:
            execute_terminal_command(target)
            return f"Ran command {target}"
        else:
            open_app(target)
            return f"Opened {target}"
    return f"Completed step: {act}"


def execute_recipe_by_name(name: str) -> Dict[str, Any]:
    """Execute a stored custom recipe by matching its name."""
    clean_name = (name or "").strip().lower()
    try:
        with _get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT name, description, steps_json FROM custom_recipes WHERE name = ? OR name LIKE ?", (clean_name, f"%{clean_name}%"))
            row = cur.fetchone()
            if not row:
                return {"found": False}

            r_name, r_desc, steps_raw = row
            steps = json.loads(steps_raw)
            executed_results = []
            for step in steps:
                try:
                    msg = _execute_step(step)
                    executed_results.append(msg)
                except Exception as ex:
                    executed_results.append(f"Step failed ({step}): {ex}")

            return {
                "found": True,
                "success": True,
                "routine": r_name.title(),
                "description": r_desc,
                "executed_steps": executed_results,
                "message": f"Executed custom recipe '{r_name.title()}': {len(executed_results)} actions completed. ({'; '.join(executed_results[:3])})"
            }
    except Exception as e:
        log.error(f"Error executing custom recipe {clean_name}: {e}")
        return {"found": False, "error": str(e)}


def execute_routine(routine_name: str) -> Dict[str, Any]:
    """Execute a predefined routine or custom user recipe."""
    name_clean = routine_name.lower().strip()
    log.info(f"Executing voice routine macro: {name_clean}")

    # 1. Check if a custom recipe matches first
    custom_res = execute_recipe_by_name(name_clean)
    if custom_res.get("found"):
        return custom_res

    # 2. Predefined Suit Modes
    if "work" in name_clean:
        open_app("vs code")
        open_website("https://github.com")
        change_system_volume("set_volume", 40)
        set_brightness(80)
        sp_data = search_playlist("lofi chill")
        return {
            "success": True,
            "routine": "Work Mode",
            "message": "Activated Work Mode: Launched VS Code, GitHub, adjusted volume to 40%, brightness to 80%, and started Lo-Fi focus tracks.",
            "spotify": sp_data
        }

    elif "gaming" in name_clean or "game" in name_clean:
        minimize_all_windows()
        change_system_volume("set_volume", 85)
        set_brightness(100)
        return {
            "success": True,
            "routine": "Gaming Mode",
            "message": "Activated Gaming Mode: Cleared background windows, boosted volume to 85%, and set display brightness to maximum."
        }

    elif "night" in name_clean or "sleep" in name_clean:
        set_brightness(20)
        change_system_volume("set_volume", 25)
        return {
            "success": True,
            "routine": "Night Mode",
            "message": "Activated Night Mode: Dimmed display brightness to 20% and lowered system volume to 25%."
        }

    elif "quiet" in name_clean or "silent" in name_clean:
        change_system_volume("mute")
        toggle_microphone("mute")
        return {
            "success": True,
            "routine": "Quiet Mode",
            "message": "Activated Quiet Mode: Muted all system speakers and suit microphone."
        }

    elif "web" in name_clean or "shooter" in name_clean or "spidey" in name_clean:
        open_app("vs code")
        open_app("discord")
        change_system_volume("set_volume", 70)
        set_brightness(90)
        sp_data = search_playlist("spider-man synthwave")
        return {
            "success": True,
            "routine": "Web-Shooter Routine",
            "message": "Activated Web-Shooter Routine: VS Code & Discord launched, volume set to 70%, Spider-Man synthwave focus queue engaged.",
            "spotify": sp_data
        }

    elif "dev_lab" in name_clean or "lab" in name_clean or "stark" in name_clean:
        open_app("vs code")
        open_app("terminal")
        open_website("https://github.com")
        change_system_volume("set_volume", 50)
        return {
            "success": True,
            "routine": "Stark Dev Lab Routine",
            "message": "Activated Stark Dev Lab Routine: VS Code, Terminal, and GitHub launched for custom suit fabrication."
        }

    elif "stealth_recon" in name_clean or "recon" in name_clean:
        minimize_all_windows()
        change_system_volume("mute")
        return {
            "success": True,
            "routine": "Stealth Recon Routine",
            "message": "Activated Stealth Recon Routine: Cleared windows and muted system audio for quiet reconnaissance."
        }

    else:
        return {"success": False, "message": f"Unknown routine: {routine_name}"}
