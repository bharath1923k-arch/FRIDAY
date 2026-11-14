"""Unit and integration test suite for Friday Encrypted Vault & File Intelligence Agent."""
import os
import io
import time
import zipfile
import pytest
from pathlib import Path
from starlette.testclient import TestClient

from backend.vault_service import (
    vault_service,
    ENCRYPTED_FILES_DIR,
)
from backend.vault_agent import app as vault_app
from backend.tools import dispatch_tool
from backend.linkedin_service import linkedin_service
from backend.knowledge_service import knowledge_service

vault_client = TestClient(vault_app)


# ==========================================
# 1. CRYPTOGRAPHIC INTEGRITY & SHREDDING
# ==========================================

def test_aes_256_gcm_roundtrip():
    """Verify AES-256-GCM symmetric encryption and decryption produce bit-exact original data."""
    original_data = b"CONFIDENTIAL_FRIDAY_OPERATIONAL_DATA_12345"
    associated = b"test_assoc_id"
    
    encrypted = vault_service.encrypt_bytes(original_data, associated_data=associated)
    assert encrypted != original_data
    assert len(encrypted) > len(original_data)  # Contains 12-byte nonce + 16-byte GCM tag

    decrypted = vault_service.decrypt_bytes(encrypted, associated_data=associated)
    assert decrypted == original_data


def test_aes_tampered_ciphertext_fails():
    """Verify that tampering with a single byte in ciphertext or auth tag fails authentication."""
    original = b"Top Secret System Architecture"
    associated = b"auth_check"
    encrypted = bytearray(vault_service.encrypt_bytes(original, associated_data=associated))

    # Tamper with payload byte
    encrypted[15] ^= 0xFF
    with pytest.raises(Exception):
        vault_service.decrypt_bytes(bytes(encrypted), associated_data=associated)


def test_secure_shred_file(tmp_path):
    """Verify multi-pass shredding overwrites file data before unlinking with zero remnants."""
    secret_file = tmp_path / "ephemeral_confidential.txt"
    secret_file.write_text("SENSITIVE TEMPORARY PASSCODE: 987654321")
    assert secret_file.exists()

    vault_service.secure_shred_file(secret_file, passes=2)
    assert not secret_file.exists()


# ==========================================
# 2. VAULT SERVICE INGESTION & RETENTION
# ==========================================

def test_ingest_text_file_default_retention():
    """Verify default retention mode saves file encrypted at rest and indexes extracted text."""
    content = "Friday Agent Mesh operates across 11 autonomous microservices."
    res = vault_service.save_file(
        file_bytes=content.encode("utf-8"),
        original_name="mesh_spec.txt",
        retention_mode="encrypted_vault",
        tags=["architecture", "specs"]
    )

    assert res["success"] is True
    file_id = res["file_id"]
    assert file_id.startswith("vlt_")
    assert res["filename"] == "mesh_spec.txt"
    assert res["retention_mode"] == "encrypted_vault"

    # Check that disk stored file is strictly encrypted (not plaintext)
    enc_path = ENCRYPTED_FILES_DIR / f"{file_id}.enc"
    assert enc_path.exists()
    disk_bytes = enc_path.read_bytes()
    assert content.encode("utf-8") not in disk_bytes

    # Retrieve and verify decrypted content
    meta = vault_service.get_file(file_id, decrypt=True)
    assert meta is not None
    assert meta["original_name"] == "mesh_spec.txt"
    assert "Friday Agent Mesh" in meta["text_snippet"]
    assert meta["data"] == content.encode("utf-8")

    # Clean up
    vault_service.delete_file(file_id)
    assert not enc_path.exists()


def test_ingest_image_and_content_parsing():
    """Verify image files are recognized, dimensions parsed, and safely encrypted."""
    from PIL import Image
    buf = io.BytesIO()
    img = Image.new("RGB", (64, 64), color="blue")
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    res = vault_service.save_file(
        file_bytes=png_bytes,
        original_name="microservice_chart.png",
        retention_mode="encrypted_vault"
    )

    assert res["success"] is True
    assert res["file_type"] == "image"
    file_id = res["file_id"]

    meta = vault_service.get_file(file_id, decrypt=True)
    assert meta["data"] == png_bytes
    assert meta["metadata"].get("width") == 64
    assert meta["metadata"].get("height") == 64

    vault_service.delete_file(file_id)


def test_ephemeral_lifecycle_and_secure_shred():
    """Verify ephemeral files are shredded and completely removed upon task completion."""
    content = "Delete this after reviewing my resume secrets."
    res = vault_service.save_file(
        file_bytes=content.encode("utf-8"),
        original_name="resume_draft.txt",
        retention_mode="ephemeral_auto_delete"
    )

    file_id = res["file_id"]
    assert res["retention_mode"] == "ephemeral_auto_delete"
    enc_path = ENCRYPTED_FILES_DIR / f"{file_id}.enc"
    assert enc_path.exists()

    # Trigger ephemeral cleanup
    count = vault_service.cleanup_ephemeral(older_than_seconds=0)
    assert count >= 1

    # File on disk must be completely gone
    assert not enc_path.exists()

    # Metadata must show deleted or not active
    meta = vault_service.get_file(file_id)
    assert meta is None  # get_file only queries active


def test_ingest_folder_manifest():
    """Verify folder ingestion creates a manifest and encrypts each file independently."""
    folder_files = [
        ("src/main.py", b"print('Hello Vault')"),
        ("src/config.json", b'{"debug": true}')
    ]
    manifest = vault_service.save_folder(
        files_list=folder_files,
        retention_mode="encrypted_vault",
        folder_name="AgentPackage"
    )

    assert manifest["success"] is True
    assert manifest["folder_id"].startswith("fld_")
    assert manifest["file_count"] == 2

    # Clean up created files
    for f in manifest["files"]:
        vault_service.delete_file(f["file_id"])


# ==========================================
# 3. FASTAPI REST API (PORT 8011)
# ==========================================

def test_api_health():
    """Verify Vault Agent responds to health probe."""
    res = vault_client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["service"] == "vault_agent"
    assert data["port"] == 8011
    assert data["encryption"] == "AES-256-GCM"


def test_api_upload_single_file_and_stream():
    """Verify multipart upload, retrieval, and decrypted streaming via HTTP."""
    file_content = b"High-throughput event streaming with ZeroMQ and WebSockets."
    response = vault_client.post(
        "/api/vault/upload",
        files={"files": ("streaming_guide.txt", io.BytesIO(file_content), "text/plain")},
        data={"retention_mode": "encrypted_vault"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["uploaded_count"] == 1
    uploaded_file = data["files"][0]
    file_id = uploaded_file["file_id"]

    # Read back file metadata
    meta_res = vault_client.get(f"/api/vault/files/{file_id}")
    assert meta_res.status_code == 200
    meta = meta_res.json()
    assert meta["file"]["original_name"] == "streaming_guide.txt"
    assert "ZeroMQ" in meta["file"]["text_snippet"]

    # Stream decrypted file
    stream_res = vault_client.get(f"/api/vault/files/{file_id}/stream")
    assert stream_res.status_code == 200
    assert stream_res.content == file_content

    # Clean up test file
    del_res = vault_client.post(f"/api/vault/files/{file_id}/delete")
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True


def test_api_analyze_file():
    """Verify /api/vault/analyze returns synthesized intelligence summary for agent consumption."""
    file_content = b"Phase 1: Encrypt storage. Phase 2: Inter-agent bus. Phase 3: Ephemeral purge."
    upload = vault_client.post(
        "/api/vault/upload",
        files={"files": ("phases.txt", io.BytesIO(file_content), "text/plain")},
        data={"retention_mode": "ephemeral_auto_delete"}
    )
    file_id = upload.json()["files"][0]["file_id"]

    analyze_res = vault_client.post(f"/api/vault/analyze", json={"file_id": file_id, "finalize_cleanup": True})
    assert analyze_res.status_code == 200
    analysis = analyze_res.json()
    assert analysis["success"] is True
    assert analysis["analysis"]["filename"] == "phases.txt"
    assert "Phase 1: Encrypt" in analysis["analysis"]["text_snippet"]
    assert analysis["analysis"]["status"] == "REVIEWED_AND_SHREDDED"

    # Verify shredded
    assert not (ENCRYPTED_FILES_DIR / f"{file_id}.enc").exists()


def test_api_execute_tool_ipc():
    """Verify IPC execution endpoint /api/vault/execute properly handles tool dispatch."""
    # Ingest a temporary file
    res = vault_service.save_file(
        file_bytes=b"IPC payload execution test",
        original_name="ipc_test.txt"
    )
    file_id = res["file_id"]

    # Test tool execution for vault_list_files
    ipc_res = vault_client.post(
        "/api/vault/execute",
        json={"name": "vault_list_files", "args": {"limit": 10}}
    )
    assert ipc_res.status_code == 200
    body = ipc_res.json()
    assert "execution_result" in body
    assert body["execution_result"]["status"] == "success"

    # Clean up
    vault_service.delete_file(file_id)


# ==========================================
# 4. MULTI-AGENT INTEROPERABILITY
# ==========================================

def test_linkedin_post_from_vault_file():
    """Verify LinkedIn agent can access vault media/doc to synthesize technical LinkedIn posts."""
    spec_content = (
        b"# Autonomous Edge AI Architecture\n"
        b"We built a sub-100ms distributed voice assistant using FastAPI, WebSockets,\n"
        b"and Gemini Live API. Featuring 11 microservices and AES-256-GCM vault security."
    )
    upload = vault_service.save_file(
        file_bytes=spec_content,
        original_name="architecture_spec.md",
        retention_mode="encrypted_vault"
    )
    file_id = upload["file_id"]

    # Call linkedin_service.create_post_from_vault_file
    post_res = linkedin_service.create_post_from_vault_file(
        file_id=file_id,
        user_prompt="Highlight the sub-100ms latency and 11 microservice architecture"
    )

    assert post_res["success"] is True
    assert "content" in post_res
    assert len(post_res["content"]) > 50
    assert "share_url" in post_res
    assert "architecture_spec.md" in post_res.get("filename", "")

    # Clean up
    vault_service.delete_file(file_id)


def test_knowledge_agent_ingest_vault_doc():
    """Verify Knowledge agent can ingest vault documents directly into RAG knowledge cards."""
    doc_content = (
        b"Vector Embedding Protocol: High-dimensional semantic vectors are calculated "
        b"and indexed using cosine similarity for real-time document search."
    )
    upload = vault_service.save_file(
        file_bytes=doc_content,
        original_name="vector_guide.txt",
        retention_mode="encrypted_vault"
    )
    file_id = upload["file_id"]

    # Ingest into knowledge service
    rag_res = knowledge_service.ingest_vault_document(file_id=file_id, topic="Vector Search")
    assert rag_res["success"] is True
    assert "concept_id" in rag_res
    assert "Vector Search" in rag_res["topic"]

    # Clean up
    vault_service.delete_file(file_id)


def test_tools_dispatch_vault_operations():
    """Verify tools.dispatch_tool can invoke all vault tool functions transparently."""
    # Ingest a temporary test file via service
    ingest = vault_service.save_file(
        file_bytes=b"Testing tool dispatch for Vault Agent.",
        original_name="dispatch_test.txt",
        retention_mode="ephemeral_auto_delete"
    )
    file_id = ingest["file_id"]

    # 1. vault_list_files
    cmd, list_res = dispatch_tool("vault_list_files", {"limit": 10})
    assert list_res["result"] == "ok"
    assert any(f["file_id"] == file_id for f in list_res["files"])

    # 2. vault_read_document
    cmd, read_res = dispatch_tool("vault_read_document", {"file_id": file_id})
    assert read_res["result"] == "ok"
    assert "Testing tool dispatch" in read_res["text_snippet"]

    # 3. vault_share_to_agent (share to linkedin)
    cmd, share_res = dispatch_tool("vault_share_to_agent", {
        "file_id": file_id,
        "agent_name": "linkedin",
        "action": "summarize and draft post"
    })
    assert share_res["result"] == "ok"
    assert "content" in share_res
    assert "share_url" in share_res

    # 4. vault_cleanup_ephemeral
    cmd, clean_res = dispatch_tool("vault_cleanup_ephemeral", {})
    assert clean_res["result"] == "ok"
    assert clean_res["shredded_count"] >= 1
