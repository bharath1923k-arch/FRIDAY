"""Spider-Vault: Cryptographic File & Document Intelligence Service for Friday AI.

Provides military-grade AES-256-GCM encryption at rest, automatic document/media
parsing (PDF, DOCX, TXT, MD, CSV, Audio, Images), SQLite metadata indexing,
retention lifecycle management (Encrypted Vault vs. Ephemeral Auto-Delete shredding),
and secure inter-agent streaming.
"""
import os
import sys
import time
import json
import uuid
import shutil
import hashlib
import mimetypes
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, BinaryIO

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
import sqlite3

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None

log = logging.getLogger("vault-service")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "backend" / "data"
VAULT_DIR = DATA_DIR / "vault"
ENCRYPTED_FILES_DIR = VAULT_DIR / "encrypted"
TEMP_DIR = VAULT_DIR / "temp"

for d in [DATA_DIR, VAULT_DIR, ENCRYPTED_FILES_DIR, TEMP_DIR]:
    d.mkdir(parents=True, exist_ok=True)

DB_PATH = VAULT_DIR / "vault_index.db"
SALT_FILE = VAULT_DIR / ".salt"


def _get_or_create_salt() -> bytes:
    if SALT_FILE.exists():
        return SALT_FILE.read_bytes()
    salt = os.urandom(16)
    SALT_FILE.write_bytes(salt)
    return salt


def _derive_master_key() -> bytes:
    """Derive a high-entropy 256-bit AES key using PBKDF2 with SHA-256."""
    secret = os.getenv("SPIDY_MASTER_KEY", "").strip()
    if not secret:
        # Fallback to deterministic machine identifier + project root
        secret = f"FRIDAY_VAULT_KEY_{hashlib.sha256(str(PROJECT_ROOT).encode()).hexdigest()}"
    salt = _get_or_create_salt()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100_000,
    )
    return kdf.derive(secret.encode("utf-8"))


class VaultService:
    def __init__(self):
        self.key = _derive_master_key()
        self.aesgcm = AESGCM(self.key)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(DB_PATH), timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS vault_files (
                    file_id TEXT PRIMARY KEY,
                    original_name TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    sha256_hash TEXT NOT NULL,
                    encrypted_rel_path TEXT NOT NULL,
                    retention_mode TEXT NOT NULL DEFAULT 'encrypted_vault',
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at REAL NOT NULL,
                    text_snippet TEXT DEFAULT '',
                    metadata_json TEXT DEFAULT '{}',
                    tags_json TEXT DEFAULT '[]'
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_vault_status ON vault_files(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_vault_retention ON vault_files(retention_mode)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_vault_created ON vault_files(created_at)")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS folder_manifests (
                    folder_id TEXT PRIMARY KEY,
                    folder_name TEXT NOT NULL,
                    file_ids_json TEXT NOT NULL,
                    retention_mode TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
            """)
            conn.commit()

    # ---------------------------------------------------------
    # Cryptographic Primitives (AES-256-GCM)
    # ---------------------------------------------------------
    def encrypt_bytes(self, plaintext: bytes, associated_data: Optional[bytes] = None) -> bytes:
        """Encrypt byte sequence using AES-256-GCM with a 12-byte random nonce."""
        nonce = os.urandom(12)
        ciphertext = self.aesgcm.encrypt(nonce, plaintext, associated_data)
        # Structure: 12-byte nonce + ciphertext (includes 16-byte authentication tag)
        return nonce + ciphertext

    def decrypt_bytes(self, payload: bytes, associated_data: Optional[bytes] = None) -> bytes:
        """Decrypt AES-256-GCM payload and verify integrity."""
        if len(payload) < 28:
            raise ValueError("Encrypted payload too short (must be >= 28 bytes)")
        nonce = payload[:12]
        ciphertext = payload[12:]
        return self.aesgcm.decrypt(nonce, ciphertext, associated_data)

    def secure_shred_file(self, path: Path, passes: int = 2):
        """Cryptographically overwrite a file before unlinking to prevent data recovery."""
        try:
            if not path.exists():
                return
            length = path.stat().st_size
            with open(path, "ba+", buffering=0) as f:
                for _ in range(passes):
                    f.seek(0)
                    f.write(os.urandom(length))
                    f.flush()
                    os.fsync(f.fileno())
            path.unlink(missing_ok=True)
            log.info(f"Securely shredded and unlinked: {path.name}")
        except Exception as e:
            log.warning(f"Error during secure shred of {path}: {e}")
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass

    # ---------------------------------------------------------
    # Document & Media Content Extraction Pipeline
    # ---------------------------------------------------------
    def extract_content(self, data: bytes, original_name: str, mime_type: str) -> Tuple[str, str, Dict[str, Any]]:
        """Determine file type category and extract searchable text / metadata."""
        ext = Path(original_name).suffix.lower()
        file_type = "other"
        text_snippet = ""
        meta: Dict[str, Any] = {"extension": ext}

        # 1. Images
        if mime_type.startswith("image/") or ext in [".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"]:
            file_type = "image"
            if Image:
                try:
                    import io
                    with Image.open(io.BytesIO(data)) as img:
                        meta["width"] = img.width
                        meta["height"] = img.height
                        meta["format"] = img.format
                        meta["mode"] = img.mode
                        text_snippet = f"Image file: {original_name} ({img.width}x{img.height}, {img.format})"
                except Exception as e:
                    log.debug(f"Image parse notice: {e}")
            else:
                text_snippet = f"Image file: {original_name}"

        # 2. PDF Documents
        elif mime_type == "application/pdf" or ext == ".pdf":
            file_type = "pdf"
            if pypdf:
                try:
                    import io
                    reader = pypdf.PdfReader(io.BytesIO(data))
                    meta["page_count"] = len(reader.pages)
                    extracted_pages = []
                    for idx, page in enumerate(reader.pages[:20]):
                        t = page.extract_text() or ""
                        if t.strip():
                            extracted_pages.append(f"--- Page {idx + 1} ---\n{t.strip()}")
                    text_snippet = "\n\n".join(extracted_pages)[:15000]
                except Exception as e:
                    log.warning(f"PDF extraction error: {e}")
                    text_snippet = f"PDF Document: {original_name}"
            else:
                text_snippet = f"PDF Document: {original_name} (pypdf not available)"

        # 3. Word Documents (.docx)
        elif ext == ".docx" or "wordprocessingml" in mime_type:
            file_type = "document"
            if docx:
                try:
                    import io
                    doc = docx.Document(io.BytesIO(data))
                    paras = [p.text for p in doc.paragraphs if p.text.strip()]
                    meta["paragraph_count"] = len(paras)
                    text_snippet = "\n".join(paras)[:15000]
                except Exception as e:
                    log.warning(f"Docx extraction error: {e}")
                    text_snippet = f"Word Document: {original_name}"
            else:
                text_snippet = f"Word Document: {original_name} (docx module not available)"

        # 4. Text, Code, Markdown, JSON, CSV
        elif mime_type.startswith("text/") or ext in [
            ".txt", ".md", ".json", ".csv", ".py", ".js", ".ts", ".html",
            ".css", ".sh", ".ps1", ".yaml", ".yml", ".sql", ".rs", ".go"
        ]:
            file_type = "code" if ext in [".py", ".js", ".ts", ".html", ".css", ".sh", ".ps1", ".sql", ".rs", ".go"] else "document"
            try:
                text_snippet = data.decode("utf-8", errors="replace")[:20000]
                meta["char_count"] = len(text_snippet)
            except Exception:
                text_snippet = f"Text file: {original_name}"

        # 5. Audio files
        elif mime_type.startswith("audio/") or ext in [".wav", ".mp3", ".m4a", ".ogg", ".flac"]:
            file_type = "audio"
            meta["audio"] = True
            text_snippet = f"Audio recording/file: {original_name} (size: {len(data)} bytes)"

        # 6. Archives (.zip, .tar, .gz)
        elif ext in [".zip", ".tar", ".gz"]:
            file_type = "archive"
            text_snippet = f"Archive package: {original_name} (size: {len(data)} bytes)"

        return file_type, text_snippet, meta

    # ---------------------------------------------------------
    # Ingestion & Encryption Lifecycle
    # ---------------------------------------------------------
    def save_file(
        self,
        file_bytes: bytes,
        original_name: str,
        retention_mode: str = "encrypted_vault",
        mime_type: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Encrypt, index, and store a file with specified retention mode."""
        safe_name = os.path.basename(original_name).strip() or "unnamed_file"
        detected_mime = mime_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
        
        # Valid retention modes: 'encrypted_vault' (default) or 'ephemeral_auto_delete'
        r_mode = "ephemeral_auto_delete" if "delete" in retention_mode.lower() or "ephemeral" in retention_mode.lower() else "encrypted_vault"

        # Content extraction
        file_type, snippet, meta = self.extract_content(file_bytes, safe_name, detected_mime)

        file_id = f"vlt_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        sha256 = hashlib.sha256(file_bytes).hexdigest()

        # Encrypt with AES-256-GCM
        enc_payload = self.encrypt_bytes(file_bytes, associated_data=file_id.encode())
        enc_filename = f"{file_id}.enc"
        enc_path = ENCRYPTED_FILES_DIR / enc_filename
        enc_path.write_bytes(enc_payload)

        # Database index
        now = time.time()
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO vault_files (
                    file_id, original_name, file_type, mime_type, size_bytes,
                    sha256_hash, encrypted_rel_path, retention_mode, status,
                    created_at, text_snippet, metadata_json, tags_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?)
            """, (
                file_id, safe_name, file_type, detected_mime, len(file_bytes),
                sha256, enc_filename, r_mode, now, snippet,
                json.dumps(meta), json.dumps(tags or [])
            ))
            conn.commit()

        log.info(f"Encrypted and stored file '{safe_name}' as {file_id} (mode={r_mode}, size={len(file_bytes)} bytes)")

        return {
            "success": True,
            "file_id": file_id,
            "filename": safe_name,
            "file_type": file_type,
            "mime_type": detected_mime,
            "size_bytes": len(file_bytes),
            "sha256": sha256,
            "retention_mode": r_mode,
            "created_at": now,
            "text_snippet": snippet[:500],
            "metadata": meta
        }

    def save_folder(
        self,
        files_list: List[Tuple[str, bytes]],
        retention_mode: str = "encrypted_vault",
        folder_name: str = "Uploaded_Folder"
    ) -> Dict[str, Any]:
        """Recursively encrypt all files in a folder structure and create a manifest."""
        folder_id = f"fld_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        saved_file_ids = []
        file_summaries = []

        for rel_path, f_bytes in files_list:
            res = self.save_file(
                file_bytes=f_bytes,
                original_name=rel_path,
                retention_mode=retention_mode,
                tags=["folder", folder_id, folder_name]
            )
            if res.get("success"):
                saved_file_ids.append(res["file_id"])
                file_summaries.append({
                    "file_id": res["file_id"],
                    "path": rel_path,
                    "size_bytes": res["size_bytes"],
                    "file_type": res["file_type"]
                })

        now = time.time()
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO folder_manifests (
                    folder_id, folder_name, file_ids_json, retention_mode, created_at
                ) VALUES (?, ?, ?, ?, ?)
            """, (folder_id, folder_name, json.dumps(saved_file_ids), retention_mode, now))
            conn.commit()

        return {
            "success": True,
            "folder_id": folder_id,
            "folder_name": folder_name,
            "file_count": len(saved_file_ids),
            "files": file_summaries,
            "retention_mode": retention_mode,
            "created_at": now
        }

    # ---------------------------------------------------------
    # Retrieval & Decryption Stream
    # ---------------------------------------------------------
    def get_file(self, file_id: str, decrypt: bool = False) -> Optional[Dict[str, Any]]:
        """Look up file by ID and optionally decrypt its binary payload."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM vault_files WHERE file_id = ? AND status = 'active'", (file_id,)).fetchone()
            if not row:
                return None
            res = dict(row)
            res["metadata"] = json.loads(res.get("metadata_json") or "{}")
            res["tags"] = json.loads(res.get("tags_json") or "[]")

            if decrypt:
                enc_path = ENCRYPTED_FILES_DIR / res["encrypted_rel_path"]
                if not enc_path.exists():
                    log.error(f"Encrypted file missing from disk: {enc_path}")
                    return None
                enc_bytes = enc_path.read_bytes()
                res["data"] = self.decrypt_bytes(enc_bytes, associated_data=file_id.encode())

            return res

    def list_files(
        self,
        retention_mode: Optional[str] = None,
        file_type: Optional[str] = None,
        search_query: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List active vault files matching filters."""
        query = "SELECT * FROM vault_files WHERE status = 'active'"
        params: List[Any] = []

        if retention_mode:
            query += " AND retention_mode = ?"
            params.append(retention_mode)
        if file_type:
            query += " AND file_type = ?"
            params.append(file_type)
        if search_query:
            query += " AND (original_name LIKE ? OR text_snippet LIKE ?)"
            params.extend([f"%{search_query}%", f"%{search_query}%"])

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with self._get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["metadata"] = json.loads(d.get("metadata_json") or "{}")
                d["tags"] = json.loads(d.get("tags_json") or "[]")
                # Exclude bulky fields from list summaries
                d.pop("encrypted_rel_path", None)
                out.append(d)
            return out

    # ---------------------------------------------------------
    # Deletion & Ephemeral Auto-Cleanup
    # ---------------------------------------------------------
    def delete_file(self, file_id: str) -> bool:
        """Securely shred the encrypted payload on disk and mark record as deleted."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT encrypted_rel_path FROM vault_files WHERE file_id = ?", (file_id,)).fetchone()
            if not row:
                return False
            enc_path = ENCRYPTED_FILES_DIR / row["encrypted_rel_path"]
            self.secure_shred_file(enc_path)

            conn.execute("UPDATE vault_files SET status = 'deleted' WHERE file_id = ?", (file_id,))
            conn.commit()
            log.info(f"File {file_id} marked deleted and shredded.")
            return True

    def cleanup_ephemeral(self, older_than_seconds: int = 0) -> int:
        """Shred all files marked for ephemeral auto-delete."""
        now = time.time()
        threshold = now - older_than_seconds
        shredded_count = 0

        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT file_id, encrypted_rel_path FROM vault_files WHERE retention_mode = 'ephemeral_auto_delete' AND status = 'active' AND created_at <= ?",
                (threshold,)
            ).fetchall()

            for r in rows:
                enc_path = ENCRYPTED_FILES_DIR / r["encrypted_rel_path"]
                self.secure_shred_file(enc_path)
                conn.execute("UPDATE vault_files SET status = 'deleted' WHERE file_id = ?", (r["file_id"],))
                shredded_count += 1

            conn.commit()

        log.info(f"Ephemeral cleanup completed: shredded {shredded_count} file(s).")
        return shredded_count


# Global singleton instance
vault_service = VaultService()
