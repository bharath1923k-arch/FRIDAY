"""Deep VS Code & Cursor IDE Real-Time Bridge Service for Friday.

Connects Friday to the developer's active workspace, provides symbol lookups,
file opening at specific line coordinates, and direct file edits.
"""
import os
import sys
import time
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

log = logging.getLogger("vscode-bridge")

VSCODE_PATHS = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "Code.exe",
    Path(os.environ.get("ProgramFiles", "")) / "Microsoft VS Code" / "Code.exe",
    Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft VS Code" / "Code.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "cursor" / "Cursor.exe",
]


def _find_editor_executable() -> Optional[str]:
    """Locate 'code' or 'cursor' executable."""
    import shutil
    for name in ["code", "cursor"]:
        p = shutil.which(name)
        if p:
            return p
    for candidate in VSCODE_PATHS:
        if candidate.exists():
            return str(candidate)
    return None


def get_active_workspace_context(workspace_dir: str = ".", max_recent_files: int = 8) -> Dict[str, Any]:
    """Inspect active workspace directory to extract context, languages, and recent files."""
    if isinstance(workspace_dir, int):
        max_recent_files = workspace_dir
        workspace_dir = "."
    root = Path(workspace_dir).resolve()
    if not root.exists():
        return {"success": False, "error": f"Workspace directory '{workspace_dir}' not found."}

    recent_files: List[Dict[str, Any]] = []
    ext_counts: Dict[str, int] = {}
    now = time.time()

    # Scan workspace files (skip .git, .venv, node_modules)
    for p in root.rglob("*"):
        if any(ignored in p.parts for ignored in [".git", ".venv", "node_modules", "__pycache__", ".pytest_cache"]):
            continue
        if p.is_file():
            ext = p.suffix.lower()
            if ext:
                ext_counts[ext] = ext_counts.get(ext, 0) + 1
            
            try:
                mtime = p.stat().st_mtime
                if now - mtime < 86400 * 2:  # modified in last 48 hours
                    recent_files.append({
                        "filename": p.name,
                        "rel_path": str(p.relative_to(root)).replace("\\", "/"),
                        "age_hours": round((now - mtime) / 3600, 1)
                    })
            except Exception:
                pass

    recent_files.sort(key=lambda x: x["age_hours"])
    top_languages = sorted(ext_counts.items(), key=lambda x: x[1], reverse=True)[:4]

    return {
        "success": True,
        "workspace_root": str(root),
        "total_source_files": sum(ext_counts.values()),
        "top_extensions": [ext for ext, _ in top_languages],
        "recent_modified_files": recent_files[:max_recent_files],
        "message": f"Workspace '{root.name}' has {len(recent_files)} recently modified files."
    }


def open_in_vscode(file_path: str, line_number: int = 1) -> Dict[str, Any]:
    """Open or focus a specific file and line inside VS Code or Cursor."""
    p = Path(file_path).resolve()
    if not p.exists():
        # Check relative to current working dir
        cwd_p = (Path.cwd() / file_path).resolve()
        if cwd_p.exists():
            p = cwd_p
        else:
            return {"success": False, "error": f"File '{file_path}' does not exist on disk."}

    exe = _find_editor_executable()
    target_arg = f"{p}:{line_number}" if line_number > 1 else str(p)

    try:
        if exe:
            subprocess.Popen([exe, "-g", target_arg])
        else:
            # Fallback to system default editor
            os.startfile(str(p))

        from backend.system_service import focus_window_by_keywords
        focus_window_by_keywords(["visual studio code", "vscode", "cursor", "code"])

        return {
            "success": True,
            "file": str(p),
            "line": line_number,
            "message": f"Opened '{p.name}' at line {line_number} in VS Code."
        }
    except Exception as e:
        log.error("Error opening file in VS Code: %s", e)
        return {"success": False, "error": str(e)}


def find_symbol_in_workspace(query: str, workspace_dir: str = ".") -> Dict[str, Any]:
    """Search for class, function, or keyword declarations across code files in workspace."""
    clean_q = (query or "").strip().lower()
    if not clean_q:
        return {"success": False, "error": "Query string is empty."}

    root = Path(workspace_dir).resolve()
    matches: List[Dict[str, Any]] = []

    valid_extensions = {".py", ".js", ".ts", ".html", ".css", ".json", ".md", ".toml"}

    for p in root.rglob("*"):
        if any(ignored in p.parts for ignored in [".git", ".venv", "node_modules", "__pycache__"]):
            continue
        if p.is_file() and p.suffix.lower() in valid_extensions:
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    for idx, line in enumerate(f, start=1):
                        if clean_q in line.lower():
                            matches.append({
                                "file": str(p.relative_to(root)).replace("\\", "/"),
                                "line": idx,
                                "preview": line.strip()[:140]
                            })
                            if len(matches) >= 10:
                                break
            except Exception:
                pass
        if len(matches) >= 10:
            break

    return {
        "success": True,
        "query": query,
        "match_count": len(matches),
        "matches": matches,
        "summary": f"Found {len(matches)} occurrences of '{query}' across the workspace."
    }


def write_workspace_code(file_path: str, code_content: str, mode: str = "overwrite") -> Dict[str, Any]:
    """Write or append code directly to a file in the workspace."""
    from backend.security_config import is_sensitive_path
    is_sens, reason = is_sensitive_path(file_path)
    if is_sens:
        return {"success": False, "error": f"Security restriction: {reason}"}
    p = Path(file_path).resolve()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        write_mode = "a" if mode.lower() == "append" else "w"
        with open(p, write_mode, encoding="utf-8") as f:
            f.write(code_content if mode.lower() == "overwrite" else "\n" + code_content)

        return {
            "success": True,
            "filepath": str(p),
            "bytes_written": len(code_content.encode("utf-8")),
            "message": f"Successfully updated '{p.name}' in mode '{mode}'."
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def build_workspace_ast_graph(workspace_dir: str = ".") -> Dict[str, Any]:
    """Parse workspace source files into an AST symbol and dependency graph."""
    import ast
    root = Path(workspace_dir).resolve()
    if not root.exists():
        return {"success": False, "error": f"Directory '{workspace_dir}' does not exist."}

    modules: Dict[str, Any] = {}
    total_classes = 0
    total_functions = 0
    dependency_edges: List[Dict[str, str]] = []

    for p in root.rglob("*"):
        if any(ignored in p.parts for ignored in [".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", "dist", "build"]):
            continue

        if p.is_file() and p.suffix.lower() == ".py":
            rel_path = str(p.relative_to(root)).replace("\\", "/")
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                tree = ast.parse(content, filename=p.name)
            except Exception:
                continue

            classes = []
            functions = []
            imports = []

            for node in ast.iter_child_nodes(tree):
                if isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                    total_classes += 1
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(node.name)
                    total_functions += 1
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                        dependency_edges.append({"from": rel_path, "to": alias.name})
                elif isinstance(node, ast.ImportFrom):
                    mod_name = node.module or ""
                    imports.append(mod_name)
                    dependency_edges.append({"from": rel_path, "to": mod_name})

            modules[rel_path] = {
                "file": p.name,
                "classes": classes,
                "functions": functions,
                "imports": list(set(imports)),
                "lines_of_code": len(content.splitlines())
            }

    # Cache graph to disk for fast subsequent recall
    cache_path = root / ".workspace_graph.json"
    graph_data = {
        "workspace_root": str(root),
        "total_python_modules": len(modules),
        "total_classes": total_classes,
        "total_functions": total_functions,
        "total_dependencies": len(dependency_edges),
        "modules": modules,
        "cached_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    try:
        import json
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(graph_data, f, indent=2)
    except Exception as ex:
        log.debug("Notice caching graph: %s", ex)

    return {
        "success": True,
        "total_modules": len(modules),
        "total_classes": total_classes,
        "total_functions": total_functions,
        "summary": f"Indexed {len(modules)} modules, {total_classes} classes, and {total_functions} functions.",
        "top_modules": sorted(modules.keys())[:12]
    }


def get_workspace_architecture_graph(workspace_dir: str = ".") -> Dict[str, Any]:
    """Retrieve or build the high-level codebase architectural graph and dependency map."""
    import json
    root = Path(workspace_dir).resolve()
    cache_path = root / ".workspace_graph.json"

    if cache_path.exists():
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {
                "success": True,
                "from_cache": True,
                "total_modules": data.get("total_python_modules", 0),
                "total_classes": data.get("total_classes", 0),
                "total_functions": data.get("total_functions", 0),
                "cached_at": data.get("cached_at"),
                "modules_summary": {k: {"classes": v.get("classes"), "functions": v.get("functions")[:6]} for k, v in list(data.get("modules", {}).items())[:10]}
            }
        except Exception:
            pass

    return build_workspace_ast_graph(workspace_dir)

