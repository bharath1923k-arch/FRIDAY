"""Spider-Vault Agent: Dedicated Microservice for Encrypted File & Document Management.

Port: 8011
Provides REST API endpoints for secure file/folder uploads, AES-256-GCM encryption,
document text extraction, ephemeral cleanup shredding, and inter-agent sharing.
"""
import io
import os
import sys
import json
import time
import zipfile
import logging
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Response, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.vault_service import vault_service

log = logging.getLogger("vault-agent")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

app = FastAPI(
    title="Friday Vault & File Intelligence Agent",
    description="Military-grade AES-256-GCM encrypted file storage, document analysis, and ephemeral shredding.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DeleteRequest(BaseModel):
    file_id: str


class CleanupRequest(BaseModel):
    older_than_seconds: Optional[int] = 0


@app.get("/api/health")
def health_check():
    """Health probe for Friday multi-agent cluster supervision."""
    files = vault_service.list_files(limit=1)
    return {
        "status": "ok",
        "service": "vault_agent",
        "port": 8011,
        "encryption": "AES-256-GCM",
        "timestamp": time.time()
    }


@app.post("/api/vault/upload")
async def upload_files(
    files: List[UploadFile] = File(...),
    retention_mode: str = Form("encrypted_vault"),
    folder_name: Optional[str] = Form(None)
):
    """Encrypt and store single or multiple files, or an archive/folder.
    
    retention_mode: 'encrypted_vault' (default permanent encrypted) or 'ephemeral_auto_delete'
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided in upload payload")

    saved_items = []
    zip_extracted_items = []

    for uf in files:
        content = await uf.read()
        filename = uf.filename or "uploaded_file"
        mime = uf.content_type

        # Check if file is a zip archive representing an uploaded folder
        if filename.lower().endswith(".zip") and folder_name:
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    for zip_info in zf.infolist():
                        if zip_info.is_dir():
                            continue
                        f_bytes = zf.read(zip_info.filename)
                        zip_extracted_items.append((zip_info.filename, f_bytes))
            except Exception as e:
                log.warning(f"Failed to expand zip folder: {e}")

        if not zip_extracted_items:
            res = vault_service.save_file(
                file_bytes=content,
                original_name=filename,
                retention_mode=retention_mode,
                mime_type=mime
            )
            saved_items.append(res)

    if zip_extracted_items:
        folder_res = vault_service.save_folder(
            files_list=zip_extracted_items,
            retention_mode=retention_mode,
            folder_name=folder_name or "Folder"
        )
        return {
            "success": True,
            "mode": "folder_manifest",
            "folder": folder_res,
            "uploaded_count": folder_res.get("file_count", 0),
            "retention_mode": retention_mode
        }

    return {
        "success": True,
        "mode": "individual_files",
        "files": saved_items,
        "uploaded_count": len(saved_items),
        "retention_mode": retention_mode
    }


@app.get("/api/vault/files")
def list_vault_files(
    retention_mode: Optional[str] = None,
    file_type: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = 50
):
    """List active encrypted vault files with filtering."""
    files = vault_service.list_files(
        retention_mode=retention_mode,
        file_type=file_type,
        search_query=q,
        limit=limit
    )
    return {
        "success": True,
        "count": len(files),
        "files": files
    }


@app.get("/api/vault/files/{file_id}")
def get_vault_file_metadata(file_id: str):
    """Get metadata and extracted text summary for a specific vault file."""
    meta = vault_service.get_file(file_id, decrypt=False)
    if not meta:
        raise HTTPException(status_code=404, detail=f"File {file_id} not found in vault")
    meta.pop("encrypted_rel_path", None)
    return {
        "success": True,
        "file": meta
    }


@app.get("/api/vault/files/{file_id}/stream")
def stream_decrypted_file(file_id: str):
    """Decrypt on the fly and stream bytes for authorized agent or browser display."""
    f = vault_service.get_file(file_id, decrypt=True)
    if not f or "data" not in f:
        raise HTTPException(status_code=404, detail=f"File {file_id} not found or corrupted")

    data_bytes = f["data"]
    mime = f.get("mime_type", "application/octet-stream")
    orig_name = f.get("original_name", "file")

    return Response(
        content=data_bytes,
        media_type=mime,
        headers={
            "Content-Disposition": f'inline; filename="{orig_name}"',
            "Content-Length": str(len(data_bytes))
        }
    )


@app.post("/api/vault/files/{file_id}/delete")
def delete_vault_file(file_id: str):
    """Cryptographically shred and delete a file from the vault."""
    ok = vault_service.delete_file(file_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"File {file_id} not found or already deleted")
    return {
        "success": True,
        "message": f"File {file_id} has been securely shredded and deleted.",
        "file_id": file_id
    }


@app.post("/api/vault/ephemeral/cleanup")
def cleanup_ephemeral_files(payload: CleanupRequest = CleanupRequest()):
    """Shred all ephemeral files marked for auto-delete after review."""
    count = vault_service.cleanup_ephemeral(payload.older_than_seconds or 0)
    return {
        "success": True,
        "shredded_count": count,
        "message": f"Cleaned up and securely shredded {count} ephemeral file(s)."
    }


@app.post("/api/vault/analyze")
async def analyze_vault_file(req: Request):
    """Perform multimodal analysis on an attached vault document or image using Gemini."""
    body = await req.json()
    file_id = body.get("file_id")
    user_prompt = body.get("prompt", "Analyze and summarize this document.")

    if not file_id:
        raise HTTPException(status_code=400, detail="file_id is required")

    f = vault_service.get_file(file_id, decrypt=True)
    if not f:
        raise HTTPException(status_code=404, detail="File not found")

    snippet = f.get("text_snippet", "")
    mime = f.get("mime_type", "")
    filename = f.get("original_name", "")

    # If file has extracted text, return structured summary
    analysis = {
        "file_id": file_id,
        "filename": filename,
        "mime_type": mime,
        "size_bytes": f.get("size_bytes", 0),
        "text_snippet": snippet[:2000],
        "summary": f"Analyzed '{filename}' ({f.get('file_type')}). Extracted {len(snippet)} characters of content.",
        "retention_mode": f.get("retention_mode")
    }

    # If marked ephemeral and user requested delete after review
    if f.get("retention_mode") == "ephemeral_auto_delete" and body.get("finalize_cleanup"):
        vault_service.delete_file(file_id)
        analysis["status"] = "REVIEWED_AND_SHREDDED"

    return {"success": True, "analysis": analysis}


class ToolExecutionRequest(BaseModel):
    name: str
    args: Optional[dict] = {}


@app.post("/api/vault/execute")
async def execute_vault_tool(req: ToolExecutionRequest):
    """IPC tool execution endpoint called by Friday Multi-Agent Gateway (Port 8000)."""
    name = req.name
    args = req.args or {}
    log.info(f"Vault Agent executing tool '{name}' with args: {args}")

    if name == "vault_list_files":
        files = vault_service.list_files(
            retention_mode=args.get("retention_mode"),
            file_type=args.get("file_type"),
            search_query=args.get("query"),
            limit=int(args.get("limit", 20))
        )
        return {
            "play_command": {"action": "open_vault_drawer", "tab": "files"},
            "execution_result": {
                "status": "success",
                "count": len(files),
                "files": files,
                "message": f"Found {len(files)} files in the Vault."
            }
        }

    if name == "vault_read_document":
        file_id = args.get("file_id")
        f = vault_service.get_file(file_id, decrypt=True)
        if not f:
            return {
                "play_command": None,
                "execution_result": {"status": "error", "message": f"File '{file_id}' not found in vault."}
            }
        snippet = f.get("text_snippet", "")
        return {
            "play_command": {"action": "open_vault_drawer", "tab": "viewer", "file_id": file_id},
            "execution_result": {
                "status": "success",
                "file_id": file_id,
                "filename": f.get("original_name"),
                "file_type": f.get("file_type"),
                "text_snippet": snippet[:4000],
                "metadata": f.get("metadata", {}),
                "message": f"Retrieved '{f.get('original_name')}' from Encrypted Vault."
            }
        }

    if name == "vault_delete_file":
        file_id = args.get("file_id")
        ok = vault_service.delete_file(file_id)
        return {
            "play_command": None,
            "execution_result": {
                "status": "success" if ok else "error",
                "message": f"File '{file_id}' has been securely shredded and deleted." if ok else f"File '{file_id}' not found."
            }
        }

    if name == "vault_cleanup_ephemeral":
        count = vault_service.cleanup_ephemeral(0)
        return {
            "play_command": None,
            "execution_result": {
                "status": "success",
                "shredded_count": count,
                "message": f"Finished review: securely shredded and deleted {count} ephemeral file(s) from disk."
            }
        }

    if name == "vault_share_to_agent":
        file_id = args.get("file_id")
        target_agent = args.get("target_agent", "linkedin")
        user_prompt = args.get("user_prompt", "")

        if target_agent == "linkedin":
            from backend.linkedin_service import linkedin_service
            res = linkedin_service.create_post_from_vault_file(file_id=file_id, user_prompt=user_prompt)
            return {
                "play_command": {
                    "action": "open_linkedin_drawer",
                    "tab": "composer",
                    "draft": res.get("post_content", ""),
                    "media_url": res.get("media_url")
                },
                "execution_result": {
                    "status": "success" if res.get("success") else "error",
                    "message": f"Attached file '{res.get('filename')}' to LinkedIn post draft.",
                    **res
                }
            }
        elif target_agent == "knowledge":
            from backend.knowledge_service import knowledge_service
            res = knowledge_service.ingest_vault_document(file_id=file_id)
            return {
                "play_command": None,
                "execution_result": {
                    "status": "success" if res.get("success") else "error",
                    "message": "Ingested vault document into Knowledge Vault.",
                    **res
                }
            }

        return {
            "play_command": None,
            "execution_result": {"status": "error", "message": f"Unknown target agent '{target_agent}'"}
        }

    return {
        "play_command": None,
        "execution_result": {"status": "error", "message": f"Unknown vault tool '{name}'"}
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.vault_agent:app", host="127.0.0.1", port=8011, log_level="info")
