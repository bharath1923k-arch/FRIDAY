"""Centralized Security Configuration & Hardening Engine for Friday AI Assistant.

Provides:
- Unified CORS Origin Validation (Gateway & Microservice Agents)
- Cryptographic Inter-Process (IPC) Authentication Token Management
- Sensitive File & Credential Protection (Blocks .env, keys, tokens, SAM)
- Server-Side Request Forgery (SSRF) Guard for Browser & Web Agents
- Dangerous Terminal Command & Execution Cradle Detection
"""
import os
import re
import hmac
import secrets
import urllib.parse
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
from fastapi import Request, HTTPException
from starlette.requests import HTTPConnection

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = Path(__file__).resolve().parent

# 1. Central CORS Allowed Origin Pattern
# Matches localhost, 127.0.0.1, private RFC-1918 subnets, and Cloudflare trycloudflare tunnels
ALLOWED_ORIGIN_REGEX = (
    r"^https?://(localhost|127\.0\.0\.1|"
    r"192\.168\.\d+\.\d+|"
    r"10\.\d+\.\d+\.\d+|"
    r"172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|"
    r"[a-zA-Z0-9-]+\.trycloudflare\.com)(:\d+)?$"
)

# 2. Cryptographic Internal IPC Cluster Secret
IPC_TOKEN_FILE = BACKEND_DIR / ".friday_ipc_token"
IPC_HEADER = "x-friday-internal-token"


def get_friday_ipc_token() -> str:
    """Retrieve or generate the shared internal IPC authentication token."""
    env_token = os.getenv("FRIDAY_IPC_SECRET", "").strip()
    if env_token and len(env_token) >= 16:
        return env_token

    if IPC_TOKEN_FILE.exists():
        try:
            token = IPC_TOKEN_FILE.read_text(encoding="utf-8").strip()
            if len(token) >= 32:
                return token
        except Exception:
            pass

    token = secrets.token_hex(32)
    try:
        IPC_TOKEN_FILE.write_text(token, encoding="utf-8")
    except Exception:
        pass
    return token


FRIDAY_IPC_TOKEN = get_friday_ipc_token()


def is_authorized_ipc_or_local(request: HTTPConnection) -> bool:
    """Verify that a request to an agent endpoint originates from an authenticated caller.
    
    Accepts:
    1. Valid 'X-Friday-Internal-Token' matching cluster secret.
    2. Local loopback / testclient callers with trusted or empty Origin header.
    Rejects:
    - Untrusted Origin headers (cross-origin CSRF from malicious sites).
    - Cross-site fetch attempts.
    """
    # 1. Check IPC header
    token = request.headers.get(IPC_HEADER, "").strip()
    if token and hmac.compare_digest(token, FRIDAY_IPC_TOKEN):
        return True

    # 2. Origin validation
    origin = request.headers.get("origin")
    if origin and not re.match(ALLOWED_ORIGIN_REGEX, origin):
        return False

    # 3. Check Sec-Fetch-Site to block cross-site browser requests
    sec_site = request.headers.get("sec-fetch-site", "").lower()
    if sec_site == "cross-site":
        return False

    # 4. Check client IP
    client_ip = request.client.host if request.client else "127.0.0.1"
    if client_ip in ("127.0.0.1", "::1", "localhost", "testclient"):
        return True

    return False


async def require_agent_ipc_auth(request: Request):
    """FastAPI dependency to protect microservice tool execution routes."""
    if not is_authorized_ipc_or_local(request):
        raise HTTPException(
            status_code=403,
            detail="Access forbidden: Untrusted cross-origin or unauthorized IPC request."
        )


# 3. Sensitive Path & Credential Leakage Guard
SENSITIVE_FILENAME_PATTERNS = [
    r"^\.env(\..+)?$",
    r"^credentials.*\.json$",
    r"^client_secret.*\.json$",
    r"^service_account.*\.json$",
    r"^id_rsa.*$",
    r"^id_ed25519.*$",
    r"^id_ecdsa.*$",
    r".*\.pem$",
    r".*\.key$",
    r".*\.pfx$",
    r".*\.keystore$",
    r"^sam$",
    r"^system$",
]


def is_sensitive_path(filepath: str | Path) -> Tuple[bool, str]:
    """Inspect file path and verify it does NOT target sensitive credentials or system hives."""
    try:
        p = Path(filepath).resolve()
        name_lower = p.name.lower()

        for pattern in SENSITIVE_FILENAME_PATTERNS:
            if re.match(pattern, name_lower, re.IGNORECASE):
                return True, f"Access blocked: '{p.name}' is a sensitive credential file."

        str_path = str(p).lower()
        blocked_dirs = [
            "\\windows\\system32",
            "\\windows\\syswow64",
            "\\windows\\system",
        ]
        for b_dir in blocked_dirs:
            if b_dir in str_path:
                return True, "Access blocked: Targeting protected Windows system directory."

        return False, ""
    except Exception as e:
        return True, f"Path evaluation error: {e}"


# 4. Server-Side Request Forgery (SSRF) Guard
SSRF_BLOCKED_HOSTS = {
    "127.0.0.1", "localhost", "0.0.0.0", "::1", "[::1]",
    "169.254.169.254", "metadata.google.internal", "metadata"
}

AGENT_PORTS = {8000, 8001, 8002, 8003, 8004, 8005, 8006, 8007}


def is_ssrf_dangerous_url(url: str) -> Tuple[bool, str]:
    """Verify that a target URL is not pointing to local loopback, link-local, or cloud metadata."""
    try:
        clean_url = (url or "").strip()
        if not clean_url:
            return True, "Empty URL provided."

        parsed = urllib.parse.urlparse(clean_url if "://" in clean_url else f"http://{clean_url}")
        host = (parsed.hostname or "").lower().strip()
        if not host:
            return True, "Invalid or missing hostname in URL."

        if host in SSRF_BLOCKED_HOSTS:
            return True, f"SSRF blocked: Host '{host}' is internal loopback or cloud metadata."

        if host.startswith("127.") or host.startswith("169.254."):
            return True, f"SSRF blocked: Host '{host}' is loopback or link-local."

        if parsed.port in AGENT_PORTS:
            return True, f"SSRF blocked: Targeting internal Friday microservice on port {parsed.port}."

        return False, ""
    except Exception as e:
        return True, f"URL parse failure: {e}"


# 5. Dangerous Terminal Command & Execution Cradle Detection
DANGEROUS_COMMAND_PATTERNS = [
    # Disk formatting and destructive deletion
    r"\bformat\b",
    r"\brmdir\s+/[sS]",
    r"\bdel\s+/[fF]\s+/[sS]\s+/[qQ]",
    r"\bdel\s+/[sS]\s+/[qQ]",
    r"\bRemove-Item\b.*-[rR]ecurse.*-[fF]orce",
    r"\bClear-Disk\b",
    r"\bInitialize-Disk\b",
    r"\bdrop\s+database\b",
    r"\brm\s+-rf\s+[/~]",
    # Dangerous shutdown / reboot
    r"\bshutdown\s+/[rRsS]\s+/[tT]\s+0",
    r"\bStop-Computer\b.*-[fF]orce",
    # Remote download and execute cradles
    r"\biex\b",
    r"\bInvoke-Expression\b",
    r"\|\s*iex\b",
    r"\|\s*Invoke-Expression\b",
    # Registry destruction
    r"\breg\s+delete\s+hklm\b",
    r"\breg\s+delete\s+hkcr\b",
]


def is_dangerous_terminal_command(cmd: str) -> Tuple[bool, str]:
    """Check a terminal command against destructive patterns and malicious execution cradles."""
    clean_cmd = (cmd or "").strip()
    if not clean_cmd:
        return True, "Empty command."

    for pat in DANGEROUS_COMMAND_PATTERNS:
        if re.search(pat, clean_cmd, re.IGNORECASE):
            return True, f"Command execution blocked for security reasons: Matches dangerous pattern '{pat}'."

    return False, ""
