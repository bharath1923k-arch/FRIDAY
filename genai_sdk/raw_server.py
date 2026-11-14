"""live-dj — the raw Gemini Live backend (EP1).

No framework. One Gemini Live session per browser, two asyncio tasks:
  - upstream:   browser mic (16k PCM)  -> session.send_realtime_input
  - downstream: session.receive()      -> browser (voice bytes + transcripts + play commands)

GOTCHA (the reason it dropped after one turn): session.receive() is a PER-TURN async
generator — it ends when a turn completes. You must call it again in a loop for the next turn.

Mira also CONTROLS MUSIC via function calling (tools.py), returning INSTANTLY so the voice never stalls.
"""
import asyncio
import json
import logging
import os
import re
import urllib.request
from pathlib import Path
from typing import Dict, Any, List, Optional

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types

from backend.persona import FRIDAY_INSTRUCTION, get_friday_instruction
from backend.tools import TOOL_DECLARATIONS, dispatch_tool

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("live-dj")

MODEL = os.getenv("LIVE_MODEL", "gemini-3.8-live")
VOICE = os.getenv("LIVE_VOICE", "Aoede")

client = genai.Client()  # reads GOOGLE_API_KEY + GOOGLE_GENAI_USE_VERTEXAI=FALSE from .env

from backend.memory_service import memory

LANGUAGE_MAP = {
    "auto": "Auto-Detect",
    "en-US": "English",
    "en-GB": "English (UK)",
    "en-IN": "English (India)",
    "es-ES": "Spanish",
    "fr-FR": "French",
    "de-DE": "German",
    "hi-IN": "Hindi",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
    "ja-JP": "Japanese",
    "pt-BR": "Portuguese",
    "zh-CN": "Chinese",
}

def build_live_config(lang: str = "English") -> types.LiveConnectConfig:
    f_decls = [types.FunctionDeclaration(**t) for t in TOOL_DECLARATIONS]
    return types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction=types.Content(
            parts=[types.Part.from_text(text=get_friday_instruction(lang))]
        ),
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOICE)
            )
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        tools=[types.Tool(function_declarations=f_decls)]
    )


from contextlib import asynccontextmanager
from backend.tray_service import init_tray_service
from backend.hotkey_service import init_hotkey_listener
from backend.spider_sense import (
    start_spider_sense_monitor, stop_spider_sense_monitor, get_spider_sense_status,
    register_alert_listener, unregister_alert_listener
)

active_connections: set[WebSocket] = set()
active_live_holder: dict = {"ws": None, "session_ctx": None, "lock": None}
main_loop = None
global_tray = None

def pop_up_friday_window():
    ps_cmd = """
    $ws = New-Object -ComObject WScript.Shell
    $activated = $ws.AppActivate('Spider-Suit')
    if (-not $activated) { $activated = $ws.AppActivate('Friday') }
    if (-not $activated) { $activated = $ws.AppActivate('127.0.0.1:8000') }
    if (-not $activated) {
        $chromePaths = @(
            "$env:ProgramFiles\\Google\\Chrome\\Application\\chrome.exe",
            "${env:ProgramFiles(x86)}\\Google\\Chrome\\Application\\chrome.exe",
            "$env:LocalAppData\\Google\\Chrome\\Application\\chrome.exe",
            "${env:ProgramFiles(x86)}\\Microsoft\\Edge\\Application\\msedge.exe",
            "$env:ProgramFiles\\Microsoft\\Edge\\Application\\msedge.exe"
        )
        foreach ($p in $chromePaths) {
            if (Test-Path $p) {
                Start-Process $p -ArgumentList "--app=http://127.0.0.1:8000"
                break
            }
        }
    }
    """
    try:
        import subprocess
        subprocess.Popen(["powershell", "-Command", ps_cmd])
    except Exception as e:
        log.warning(f"Error executing pop_up_friday_window: {e}")

def trigger_hotkey_broadcast():
    pop_up_friday_window()
    if main_loop and main_loop.is_running():
        for connection in list(active_connections):
            try:
                asyncio.run_coroutine_threadsafe(
                    connection.send_text(json.dumps({"type": "hotkey_toggle"})),
                    main_loop
                )
            except Exception as e:
                log.warning(f"Error sending hotkey broadcast: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    global global_tray, main_loop
    main_loop = asyncio.get_running_loop()
    def _on_hotkey():
        log.info("Hotkey pressed: Bringing Friday HUD to front!")
        trigger_hotkey_broadcast()
        focus_window_by_keywords(["friday", "live-dj", "chrome", "edge", "localhost"])
        if global_tray:
            global_tray.show_notification("Friday Active", "Friday HUD brought to front!")

    init_hotkey_listener(_on_hotkey)
    global_tray = init_tray_service(
        on_show_hud=_on_hotkey,
        on_toggle_mic=lambda: log.info("Tray toggle mic requested"),
        on_exit=lambda: log.info("Tray exit requested")
    )

    def on_spider_alert(alert):
        log.warning("Broadcasting Spider-Sense Alert to active WebSockets: %s", alert.get("message"))
        if main_loop and main_loop.is_running():
            msg = json.dumps({
                "type": "spider_sense_alert",
                "alert": alert,
                "message": alert.get("message", "System Alert"),
                "voice_text": alert.get("voice_text", "Tactical alert triggered.")
            })
            for conn in list(active_connections):
                try:
                    asyncio.run_coroutine_threadsafe(
                        conn.send_text(msg),
                        main_loop
                    )
                except Exception as ex:
                    log.warning("Error broadcasting spider alert: %s", ex)

    register_alert_listener(on_spider_alert)
    start_spider_sense_monitor()
    log.info("Friday Native System Tray, Hotkeys, & Spider-Sense Alert Services Active.")
    yield
    unregister_alert_listener(on_spider_alert)
    stop_spider_sense_monitor()
    if global_tray:
        global_tray.stop()

import hmac
import secrets
import io
import base64
import time
from typing import Optional
from pydantic import BaseModel
from backend.security_config import ALLOWED_ORIGIN_REGEX, FRIDAY_IPC_TOKEN, IPC_HEADER
from backend.master_key_security import master_key_security

app = FastAPI(title="live-dj", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_no_cache_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

class AuthRateLimiter:
    """In-memory rate limiter tracking failed authentication attempts by IP.
    Blocks IP after 5 failed attempts in 60s for a duration of 10 minutes (600s).
    """
    def __init__(self, max_attempts: int = 5, window_seconds: int = 60, lockout_seconds: int = 600):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.lockout_seconds = lockout_seconds
        self._failures: dict[str, list[float]] = {}
        self._lockouts: dict[str, float] = {}

    def is_locked(self, ip: str) -> tuple[bool, int]:
        if ip in ("127.0.0.1", "::1", "localhost", "testclient"):
            return False, 0
        now = time.time()
        lockout_until = self._lockouts.get(ip, 0)
        if now < lockout_until:
            return True, int(lockout_until - now)
        if ip in self._lockouts:
            del self._lockouts[ip]
        return False, 0

    def record_failure(self, ip: str) -> bool:
        """Record a failed auth attempt. Returns True if now locked out."""
        if ip in ("127.0.0.1", "::1", "localhost", "testclient"):
            return False
        now = time.time()
        recent = [t for t in self._failures.get(ip, []) if now - t < self.window_seconds]
        recent.append(now)
        self._failures[ip] = recent
        if len(recent) >= self.max_attempts:
            self._lockouts[ip] = now + self.lockout_seconds
            self._failures.pop(ip, None)
            return True
        return False

    def record_success(self, ip: str):
        self._failures.pop(ip, None)
        self._lockouts.pop(ip, None)

class SessionManager:
    """Manages short-lived ephemeral pairing tokens and authenticated session tokens."""
    def __init__(self):
        self._sessions: dict[str, dict] = {}
        self._pairing_tokens: dict[str, dict] = {}

    def create_pairing_token(self, ttl_seconds: int = 600) -> str:
        """Create a single-use 10-minute ephemeral pairing token."""
        token = secrets.token_urlsafe(16)
        now = time.time()
        self._pairing_tokens[token] = {
            "created_at": now,
            "expires_at": now + ttl_seconds,
            "used": False
        }
        return token

    def exchange_pairing_token(self, token: str, user_id: str = "usr_master") -> Optional[str]:
        """Verify, burn, and exchange an ephemeral pairing token for a session token."""
        now = time.time()
        info = self._pairing_tokens.get(token)
        if not info:
            return None
        if info["used"] or now > info["expires_at"]:
            self._pairing_tokens.pop(token, None)
            return None
        info["used"] = True
        self._pairing_tokens.pop(token, None)
        return self.create_session(user_id=user_id)

    def create_session(self, user_id: str = "usr_master", ttl_seconds: int = 86400) -> str:
        """Create a 24-hour authenticated session token bound to a user identity."""
        token = secrets.token_hex(24)
        now = time.time()
        self._sessions[token] = {
            "user_id": user_id,
            "created_at": now,
            "expires_at": now + ttl_seconds
        }
        return token

    def validate_session(self, token: str) -> bool:
        if not token:
            return False
        now = time.time()
        info = self._sessions.get(token)
        if not info:
            return False
        if now > info["expires_at"]:
            self._sessions.pop(token, None)
            return False
        return True

    def get_session_user(self, token: str) -> Optional[str]:
        """Retrieve the authenticated user_id associated with this session token."""
        if not self.validate_session(token):
            return None
        info = self._sessions.get(token)
        return info.get("user_id") if info else None

    def revoke_session(self, token: str):
        self._sessions.pop(token, None)

auth_limiter = AuthRateLimiter(max_attempts=5, window_seconds=60, lockout_seconds=600)
session_mgr = SessionManager()
session_active_websockets: dict[str, set] = {}

def get_trusted_client_ip(request: Request) -> str:
    """Extract client IP respecting trusted proxy boundaries.
    Only trust cf-connecting-ip if immediate TCP peer is loopback (local cloudflared tunnel)
    and Host header is a Cloudflare domain.
    """
    peer_ip = request.client.host if request.client else "127.0.0.1"
    host = request.headers.get("host", "").lower()
    is_cf_host = "trycloudflare.com" in host or "cloudflare" in host

    if peer_ip in ("127.0.0.1", "::1", "localhost", "testclient") and is_cf_host:
        cf_ip = request.headers.get("cf-connecting-ip")
        if cf_ip:
            return cf_ip.strip()

    return peer_ip

def is_remote_request(request: Request) -> bool:
    """Detect if request originates from Cloudflare Tunnel or external remote network."""
    client_ip = get_trusted_client_ip(request)
    if client_ip not in ("127.0.0.1", "::1", "localhost", "testclient"):
        return True
    host = request.headers.get("host", "").lower()
    if "trycloudflare.com" in host or "cloudflare" in host:
        return True
    origin = request.headers.get("origin", "").lower()
    if origin and ("trycloudflare.com" in origin or "cloudflare" in origin):
        return True
    if request.headers.get("cf-ray") or request.headers.get("cf-connecting-ip"):
        return True
    peer_ip = request.client.host if request.client else "127.0.0.1"
    if peer_ip not in ("127.0.0.1", "::1", "localhost", "testclient"):
        return True
    return False

def verify_client_credentials(candidate: str) -> bool:
    """Validate candidate key/passcode against Spidy Master Key PBKDF2 vault, master secret, and key ID."""
    if not candidate:
        return False
    return master_key_security.verify_master_passcode(candidate)

def verify_client_pin(candidate: str, expected_pin: str = "") -> bool:
    """Backwards-compatible alias routing to Spidy Master Key verification."""
    return verify_client_credentials(candidate)

def extract_credentials(request: Request) -> tuple[str, str]:
    """Extract session token and Spidy Master Key / passcode from request headers, cookies, or query parameters."""
    session_token = (
        request.headers.get("x-spidy-session", "") or
        request.cookies.get("spidy_session", "") or
        request.query_params.get("session", "")
    ).strip()

    auth_header = request.headers.get("authorization", "").strip()
    if auth_header.startswith("Bearer "):
        bearer_val = auth_header[7:].strip()
        if not session_token:
            session_token = bearer_val

    master_key = (
        request.headers.get("x-spidy-master-key", "") or
        request.headers.get("x-spidy-pin", "") or
        request.cookies.get("spidy_master_key", "") or
        request.cookies.get("spidy_pin", "") or
        request.query_params.get("master_key", "") or
        request.query_params.get("pin", "")
    ).strip()

    return session_token, master_key

PUBLIC_PATHS = {
    "/", "/main.js", "/overlay.html", "/pcm-processor.js",
    "/Friday.apk", "/download/apk", "/api/tunnel/info", "/api/auth/verify",
    "/api/auth/session", "/api/auth/pair-exchange", "/api/auth/session-init",
    "/api/tunnel/qr", "/api/auth/logout", "/api/security/master-key/status",
    "/api/auth/master-key-unlock",
    "/api/system-shutdown", "/api/system-time", "/api/system-brightness"
}

@app.middleware("http")
async def enforce_spidy_security(request: Request, call_next):
    path = request.url.path

    if path in PUBLIC_PATHS or path.startswith("/assets/") or path.startswith("/css/") or path.startswith("/media/") or path.startswith("/master-template"):
        return await call_next(request)

    # Check if request targets an internal API route
    if path.startswith("/api/"):
        client_ip = get_trusted_client_ip(request)
        is_locked, remaining = auth_limiter.is_locked(client_ip)
        if is_locked:
            return Response(
                content=json.dumps({
                    "success": False,
                    "error": "RATE_LIMITED",
                    "message": f"Too many failed authentication attempts. Locked out for {remaining}s."
                }),
                status_code=429,
                media_type="application/json"
            )

        session_token, client_key = extract_credentials(request)
        is_remote = is_remote_request(request)

        authenticated = False
        if not is_remote:
            authenticated = True
        elif session_token and session_mgr.validate_session(session_token):
            authenticated = True
        elif client_key and verify_client_credentials(client_key):
            authenticated = True

        if not authenticated:
            auth_limiter.record_failure(client_ip)
            log.warning("Blocked unauthorized API request: path=%s remote=%s ip=%s", path, is_remote, client_ip)
            return Response(
                content=json.dumps({
                    "success": False,
                    "error": "AUTH_REQUIRED",
                    "security_type": "SPIDY_MASTER_KEY",
                    "message": "Access denied: Valid Spidy Master Key, Passcode, or Session required."
                }),
                status_code=401,
                media_type="application/json"
            )

        auth_limiter.record_success(client_ip)

    return await call_next(request)

class AuthSessionRequest(BaseModel):
    master_key: Optional[str] = ""
    pin: Optional[str] = ""
    user_id: Optional[str] = "usr_master"

class AuthPairRequest(BaseModel):
    pair_token: str
    user_id: Optional[str] = "usr_master"

@app.post("/api/auth/session")
async def create_auth_session(req: AuthSessionRequest, request: Request):
    client_ip = get_trusted_client_ip(request)
    is_locked, remaining = auth_limiter.is_locked(client_ip)
    if is_locked:
        return Response(
            content=json.dumps({"success": False, "error": "RATE_LIMITED", "message": f"Rate limited. Try again in {remaining}s."}),
            status_code=429,
            media_type="application/json"
        )

    cand = (req.master_key or req.pin or "").strip()
    is_remote = is_remote_request(request)

    authenticated = False
    auth_method = "passcode"
    if cand:
        if verify_client_credentials(cand):
            authenticated = True
    elif not is_remote and master_key_security.verify_physical_usb()[0]:
        authenticated = True
        auth_method = "physical_usb"

    if authenticated:
        auth_limiter.record_success(client_ip)
        u_id = req.user_id.strip() if req.user_id else "usr_master"
        token = session_mgr.create_session(user_id=u_id, ttl_seconds=86400)
        resp = Response(
            content=json.dumps({
                "authenticated": True,
                "session_token": token,
                "user_id": u_id,
                "auth_method": auth_method,
                "expires_in": 86400
            }),
            media_type="application/json"
        )
        resp.set_cookie(
            key="spidy_session",
            value=token,
            max_age=86400,
            httponly=True,
            samesite="lax",
            secure=is_remote
        )
        return resp

    auth_limiter.record_failure(client_ip)
    return Response(
        content=json.dumps({
            "success": False,
            "error": "INVALID_MASTER_KEY",
            "message": "Invalid Spidy Master Key or Passcode"
        }),
        status_code=401,
        media_type="application/json"
    )

@app.post("/api/auth/master-key-unlock")
async def unlock_via_master_key(request: Request):
    """Authenticate immediately using verified physical USB Spidy Master Key."""
    is_valid, msg, details = master_key_security.verify_physical_usb()
    if not is_valid:
        return Response(
            content=json.dumps({
                "success": False,
                "error": "KEY_NOT_FOUND",
                "message": msg
            }),
            status_code=403,
            media_type="application/json"
        )

    token = session_mgr.create_session(user_id="usr_master", ttl_seconds=86400)
    is_remote = is_remote_request(request)
    resp = Response(
        content=json.dumps({
            "success": True,
            "authenticated": True,
            "session_token": token,
            "auth_method": "physical_usb",
            "device": details.get("volume_name", ""),
            "drive": details.get("drive", ""),
            "message": "Physical Spidy Master Key verified."
        }),
        media_type="application/json"
    )
    resp.set_cookie(
        key="spidy_session",
        value=token,
        max_age=86400,
        httponly=True,
        samesite="lax",
        secure=is_remote
    )
    return resp

@app.get("/api/security/master-key/status")
async def get_master_key_status():
    """Return real-time physical USB and pairing telemetry."""
    return master_key_security.get_status()

@app.post("/api/auth/pair-exchange")
async def exchange_pair_token(req: AuthPairRequest, request: Request):
    client_ip = get_trusted_client_ip(request)
    is_locked, remaining = auth_limiter.is_locked(client_ip)
    if is_locked:
        return Response(
            content=json.dumps({"success": False, "error": "RATE_LIMITED", "message": f"Rate limited. Try again in {remaining}s."}),
            status_code=429,
            media_type="application/json"
        )

    u_id = req.user_id.strip() if req.user_id else "usr_master"
    session_token = session_mgr.exchange_pairing_token(req.pair_token, user_id=u_id)
    if session_token:
        auth_limiter.record_success(client_ip)
        is_remote = is_remote_request(request)
        resp = Response(
            content=json.dumps({"authenticated": True, "session_token": session_token, "user_id": u_id, "expires_in": 86400}),
            media_type="application/json"
        )
        resp.set_cookie(
            key="spidy_session",
            value=session_token,
            max_age=86400,
            httponly=True,
            samesite="lax",
            secure=is_remote
        )
        return resp

    auth_limiter.record_failure(client_ip)
    return Response(
        content=json.dumps({"success": False, "error": "INVALID_PAIR_TOKEN", "message": "Pairing token is invalid or has expired."}),
        status_code=401,
        media_type="application/json"
    )

@app.post("/api/auth/pair-token")
async def create_pair_token(request: Request):
    """Generate ephemeral single-use 10-minute pairing token."""
    session_token, client_key = extract_credentials(request)
    is_remote = is_remote_request(request)
    is_auth = (
        (session_token and session_mgr.validate_session(session_token)) or
        (not is_remote and master_key_security.verify_physical_usb()[0]) or
        (client_key and verify_client_credentials(client_key))
    )
    if not is_remote or is_auth:
        pair_tok = session_mgr.create_pairing_token(ttl_seconds=600)
        return {"success": True, "pair_token": pair_tok, "expires_in": 600}

    return Response(
        content=json.dumps({"success": False, "error": "AUTH_REQUIRED"}),
        status_code=401,
        media_type="application/json"
    )

@app.get("/api/auth/session-init")
async def local_session_init(request: Request):
    """Seamless local session bootstrap for local desktop browser/UI."""
    if is_remote_request(request):
        return Response(
            content=json.dumps({"authenticated": False, "error": "LOCAL_ONLY"}),
            status_code=403,
            media_type="application/json"
        )
    sec_site = request.headers.get("sec-fetch-site")
    if sec_site and sec_site not in ("same-origin", "none", "same-site"):
        return Response(
            content=json.dumps({"authenticated": False, "error": "CROSS_ORIGIN_FORBIDDEN"}),
            status_code=403,
            media_type="application/json"
        )

    token = session_mgr.create_session(ttl_seconds=86400)
    return {"authenticated": True, "session_token": token, "expires_in": 86400}

@app.get("/api/auth/verify")
async def verify_auth(request: Request):
    session_token, client_key = extract_credentials(request)
    if session_token and session_mgr.validate_session(session_token):
        return {"authenticated": True, "type": "session"}
    if client_key and verify_client_credentials(client_key):
        return {"authenticated": True, "type": "master_key"}
    return {"authenticated": False}

@app.post("/api/auth/logout")
async def logout(request: Request):
    """Revoke authenticated session, close bound websockets, and clear HttpOnly cookie."""
    session_token, _ = extract_credentials(request)
    if session_token:
        session_mgr.revoke_session(session_token)
        conns = session_active_websockets.pop(session_token, set())
        for ws_conn in list(conns):
            try:
                await ws_conn.close(code=4001, reason="Session Revoked")
            except Exception:
                pass
    is_remote = is_remote_request(request)
    resp = Response(
        content=json.dumps({"success": True, "message": "Logged out successfully"}),
        media_type="application/json"
    )
    resp.delete_cookie(
        key="spidy_session",
        path="/",
        httponly=True,
        samesite="lax",
        secure=is_remote
    )
    return resp

@app.get("/api/tunnel/qr")
async def get_tunnel_qr(request: Request, data: Optional[str] = None):
    """Generate in-memory QR code without sending any URL or secret to third parties."""
    target_data = data
    if not target_data:
        t_url = get_active_tunnel_url()
        local_ip = get_local_ip()
        base_url = t_url or f"http://{local_ip}:8000"
        pair_token = session_mgr.create_pairing_token(ttl_seconds=600)
        target_data = f"{base_url}?pair={pair_token}"

    try:
        import qrcode
    except ImportError:
        return Response(content="QR code generator unavailable (qrcode module not installed).", status_code=501, media_type="text/plain")

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(target_data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#08090E", back_color="#FFFFFF")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    accept_header = request.headers.get("accept", "")
    if "image/png" in accept_header or request.query_params.get("raw") == "true":
        return Response(content=png_bytes, media_type="image/png")

    b64_img = base64.b64encode(png_bytes).decode("ascii")
    data_uri = f"data:image/png;base64,{b64_img}"
    return {
        "success": True,
        "qr_data_uri": data_uri,
        "target_url": target_data
    }

from fastapi.responses import FileResponse

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
ASSETS = Path(__file__).resolve().parents[1] / "assets"

if ASSETS.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS)), name="assets")

MEDIA = FRONTEND / "media"
if not MEDIA.exists():
    MEDIA.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(MEDIA)), name="media")

CSS_DIR = FRONTEND / "css"
if CSS_DIR.exists():
    app.mount("/css", StaticFiles(directory=str(CSS_DIR)), name="css")

MASTER_TEMPLATE = FRONTEND / "master-template"
if MASTER_TEMPLATE.exists():
    app.mount("/master-template", StaticFiles(directory=str(MASTER_TEMPLATE), html=True), name="master-template")

NO_CACHE_HEADERS = {
    "Cache-Control": "no-cache, no-store, must-revalidate",
    "Pragma": "no-cache",
    "Expires": "0"
}

@app.get("/")
async def get_index():
    return FileResponse(FRONTEND / "index.html", headers=NO_CACHE_HEADERS)

@app.get("/main.js")
async def get_main_js():
    return FileResponse(FRONTEND / "main.js", media_type="application/javascript", headers=NO_CACHE_HEADERS)

@app.get("/overlay.html")
async def get_overlay_html():
    return FileResponse(FRONTEND / "overlay.html")

APK_FILE = Path(__file__).resolve().parents[1] / "Friday.apk"

@app.get("/Friday.apk")
@app.get("/download/apk")
async def download_friday_apk():
    if APK_FILE.exists():
        return FileResponse(
            APK_FILE,
            media_type="application/vnd.android.package-archive",
            filename="Friday.apk"
        )
    return FileResponse(FRONTEND / "Friday.apk", media_type="application/vnd.android.package-archive", filename="Friday.apk")

from backend.system_volume import get_current_system_volume, change_system_volume
from backend.system_controls import get_current_brightness, set_brightness
from pydantic import BaseModel
from typing import Optional
from backend.ollama_service import chat_with_ollama

class OllamaChatRequest(BaseModel):
    prompt: str
    model: Optional[str] = "qwen2.5:1.5b"
    lang: Optional[str] = "English"

@app.post("/api/ollama/chat")
async def handle_ollama_chat(req: OllamaChatRequest):
    return chat_with_ollama(user_prompt=req.prompt, model_name=req.model, system_lang=req.lang)

@app.get("/api/ollama/status")
async def get_ollama_status():
    import urllib.request, json
    try:
        req = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3)
        data = json.loads(req.read().decode("utf-8"))
        models = [m.get("name") for m in data.get("models", [])]
        return {"online": True, "models": models}
    except Exception as e:
        return {"online": False, "models": [], "error": str(e)}

@app.get("/api/spider-sense/status")
async def get_spider_sense_api_status():
    return get_spider_sense_status()

class SystemVolumeRequest(BaseModel):
    action: Optional[str] = "set_volume"
    volume: Optional[float] = None

@app.get("/api/system-volume")
async def get_sys_vol():
    return get_current_system_volume()

@app.post("/api/system-volume")
async def set_sys_vol(req: SystemVolumeRequest):
    change_system_volume(req.action or "set_volume", req.volume)
    return get_current_system_volume()

from backend.diagnostic_service import diagnostic_service

@app.post("/api/diagnostics/run")
@app.get("/api/diagnostics/run")
async def handle_run_diagnostics():
    return await asyncio.to_thread(diagnostic_service.run_self_tests)

@app.get("/api/diagnostics/report")
async def handle_get_diagnostic_report():
    report = diagnostic_service.get_last_report()
    if not report:
        return await asyncio.to_thread(diagnostic_service.run_self_tests)
    return report

class SystemBrightnessRequest(BaseModel):
    action: Optional[str] = "set_brightness"
    level: Optional[int] = None
    delta: Optional[int] = None

@app.get("/api/system-brightness")
async def get_sys_brightness():
    return get_current_brightness()

@app.post("/api/system-brightness")
async def post_sys_brightness(req: SystemBrightnessRequest):
    return set_brightness(level=req.level, action=req.action, delta=req.delta)

class SystemShutdownRequest(BaseModel):
    action: Optional[str] = "schedule"
    target_time: Optional[str] = None
    minutes: Optional[int] = None
    seconds: Optional[int] = None
    reason: Optional[str] = "Friday AI Scheduled Shutdown"

@app.get("/api/system-shutdown")
async def get_sys_shutdown():
    from backend.system_service import get_system_shutdown_status
    return get_system_shutdown_status()

@app.post("/api/system-shutdown")
async def post_sys_shutdown(req: SystemShutdownRequest):
    from backend.system_service import schedule_system_shutdown, cancel_system_shutdown
    if (req.action or "").lower() in ["cancel", "abort", "stop"]:
        return cancel_system_shutdown()
    return schedule_system_shutdown(
        seconds=req.seconds,
        target_time=req.target_time,
        minutes=req.minutes,
        reason=req.reason or "Friday AI Scheduled Shutdown"
    )

@app.get("/api/system-time")
async def get_sys_time():
    from backend.system_service import get_system_time
    return get_system_time()

@app.get("/pcm-processor.js")
async def get_pcm_js():
    return FileResponse(FRONTEND / "pcm-processor.js", media_type="application/javascript")

from backend.rag_service import rag_service

class RAGIngestRequest(BaseModel):
    path: str

class RAGQueryRequest(BaseModel):
    query: str
    use_local: Optional[bool] = False
    model: Optional[str] = "qwen2.5:1.5b"

@app.post("/api/rag/ingest")
async def handle_rag_ingest(req: RAGIngestRequest):
    p = Path(req.path).resolve()
    if p.is_dir():
        return rag_service.ingest_directory(str(p))
    return rag_service.ingest_file(str(p))

@app.post("/api/rag/query")
async def handle_rag_query(req: RAGQueryRequest):
    return rag_service.answer_query(req.query, use_local=bool(req.use_local), model=req.model or "qwen2.5:1.5b")

@app.get("/api/rag/stats")
async def handle_rag_stats():
    return rag_service.get_stats()

@app.post("/api/rag/clear")
async def handle_rag_clear():
    return rag_service.clear()

from backend.routine_engine import list_custom_recipes
from backend.memory_service import memory

@app.get("/api/hud/overview")
async def get_hud_overview(request: Request):
    """Return consolidated memory scratchpad, recipes, and persona state for HUD.
    Learned facts and preferences are strictly scoped to the server-verified active user session.
    The assistant scratchpad (active tasks) and persona mood represent local single-seat assistant state.
    """
    session_token, client_key = extract_credentials(request)
    active_user_id = "usr_master"
    if session_token and session_mgr.validate_session(session_token):
        active_user_id = session_mgr.get_session_user(session_token) or "usr_master"
    elif client_key and verify_client_credentials(client_key):
        active_user_id = "usr_master"
    elif not is_remote_request(request) and master_key_security.verify_physical_usb()[0]:
        active_user_id = "usr_master"

    # Strictly scope learned facts and preferences to the authenticated session identity
    learned = memory.get_learned_facts(user_id=active_user_id)
    prefs = memory.get_all_preferences(user_id=active_user_id)

    return {
        "success": True,
        "user_id": active_user_id,
        "active_tasks": memory.get_active_tasks(),
        "learned_facts": learned[:8],
        "preferences": prefs,
        "custom_recipes": list_custom_recipes()[:6],
        "recent_journals": memory.get_recent_journals(3),
        "mood_state": memory.get_mood_state()
    }

from backend.system_input_service import system_input_service

class TypingConfirmRequest(BaseModel):
    action_id: Optional[str] = None

@app.get("/api/automation/typing/pending")
async def get_pending_typing_actions(request: Request):
    """Retrieve all staged typing authorization actions pending user confirmation."""
    return {
        "success": True,
        "pending_actions": system_input_service.list_pending_actions()
    }

@app.post("/api/automation/typing/confirm")
async def confirm_typing_action(req: TypingConfirmRequest, request: Request):
    """Authorize and execute a staged system typing action."""
    return system_input_service.confirm_and_execute(action_id=req.action_id, user_confirmed=True)

@app.post("/api/automation/typing/cancel")
async def cancel_typing_action(req: TypingConfirmRequest, request: Request):
    """Cancel and reject a staged system typing action."""
    return system_input_service.cancel_action(action_id=req.action_id)

from backend.github_service import github_service

class GitHubUploadRequest(BaseModel):
    path: str
    repo_name: Optional[str] = None
    is_private: Optional[bool] = False
    description: Optional[str] = None
    branch: Optional[str] = "main"
    bypass_secret_scan: Optional[bool] = False
    generate_ci: Optional[bool] = True
    custom_commit_msg: Optional[str] = None
    enable_safety_guard: Optional[bool] = False
    bypass_safety_guard: Optional[bool] = False

class GitHubCreateIssueRequest(BaseModel):
    repo_name: str
    title: str
    body: Optional[str] = None
    labels: Optional[list] = None

class GitHubCreateReleaseRequest(BaseModel):
    repo_name: str
    tag_name: str
    target_branch: Optional[str] = "main"
    name: Optional[str] = None
    body: Optional[str] = None
    generate_ai_notes: Optional[bool] = True
    asset_path: Optional[str] = None

class GitHubPathRequest(BaseModel):
    path: str

class GitHubDeployPagesRequest(BaseModel):
    path: str
    repo_name: Optional[str] = None
    branch: Optional[str] = "gh-pages"

class GitHubReviewPRRequest(BaseModel):
    repo_name: str
    pull_number: int

class GitHubAutoFixIssueRequest(BaseModel):
    path: str
    repo_name: str
    issue_number: int

class GitHubInjectBadgesRequest(BaseModel):
    path: str
    repo_name: Optional[str] = None

class GitHubCreateGistRequest(BaseModel):
    description: Optional[str] = "Friday AI Code Snippet"
    files: Dict[str, str]
    is_public: Optional[bool] = False

class GitHubVoiceGitRequest(BaseModel):
    path: str
    action: str
    commit_message: Optional[str] = None
    branch: Optional[str] = None
    files: Optional[list] = None

class GitHubPrePushCheckRequest(BaseModel):
    path: str
    command: Optional[str] = None

class GitHubConflictResolveRequest(BaseModel):
    path: str
    target_branch: Optional[str] = None
    auto_apply: Optional[bool] = False

class GitHubDiffRequest(BaseModel):
    path: str
    file_path: Optional[str] = None

class GitHubStageRequest(BaseModel):
    path: str
    files: Optional[list] = None
    action: Optional[str] = "stage"

class GitHubBumpSuggestRequest(BaseModel):
    repo_name: str
    path: Optional[str] = None

class GitHubDoctorRequest(BaseModel):
    path: str
    auto_upgrade: Optional[bool] = False

@app.get("/api/github/status")
async def get_raw_github_status():
    prof = github_service.get_user_profile()
    return {"online": prof.get("success", False), **prof}

@app.get("/api/github/realtime")
async def get_raw_github_realtime(force: bool = False):
    return github_service.get_realtime_overview(force_refresh=force)

@app.get("/api/github/repos")
async def get_raw_github_repos(limit: int = 15):
    return github_service.list_repositories(limit=limit)

@app.get("/api/github/streak")
async def get_raw_github_streak():
    return github_service.get_streak_and_contributions()

@app.get("/api/github/issues")
async def get_raw_github_issues(repo_name: Optional[str] = None, state: str = "open", limit: int = 15):
    return github_service.list_issues_and_prs(repo_name=repo_name, state=state, limit=limit)

@app.post("/api/github/issues/create")
async def handle_raw_create_issue(req: GitHubCreateIssueRequest):
    return github_service.create_issue(repo_name=req.repo_name, title=req.title, body=req.body, labels=req.labels)

@app.post("/api/github/release")
async def handle_raw_create_release(req: GitHubCreateReleaseRequest):
    return github_service.create_release(
        repo_name=req.repo_name,
        tag_name=req.tag_name,
        target_branch=req.target_branch or "main",
        name=req.name,
        body=req.body,
        generate_ai_notes=bool(req.generate_ai_notes),
        asset_path=req.asset_path
    )

@app.post("/api/github/scan-secrets")
async def handle_raw_scan_secrets(req: GitHubPathRequest):
    return github_service.scan_project_for_secrets(req.path)

@app.post("/api/github/commit-message")
async def handle_raw_generate_commit_message(req: GitHubPathRequest):
    return github_service.generate_ai_commit_message(req.path)

@app.get("/api/github/traffic")
async def get_raw_github_traffic(repo_name: str):
    return github_service.get_repo_traffic_and_stars(repo_name=repo_name)

@app.post("/api/github/pages/deploy")
async def handle_raw_deploy_pages(req: GitHubDeployPagesRequest):
    return github_service.deploy_to_github_pages(project_path=req.path, repo_name=req.repo_name, branch=req.branch or "gh-pages")

@app.post("/api/github/pulls/review")
async def handle_raw_review_pr(req: GitHubReviewPRRequest):
    return github_service.review_pull_request(repo_name=req.repo_name, pull_number=req.pull_number)

@app.post("/api/github/issues/autofix")
async def handle_raw_autofix_issue(req: GitHubAutoFixIssueRequest):
    return github_service.auto_fix_issue(project_path=req.path, repo_name=req.repo_name, issue_number=req.issue_number)

@app.post("/api/github/badges/inject")
async def handle_raw_inject_badges(req: GitHubInjectBadgesRequest):
    return github_service.generate_and_inject_badges(project_path=req.path, repo_name=req.repo_name)

@app.post("/api/github/gists/create")
async def handle_raw_create_gist(req: GitHubCreateGistRequest):
    return github_service.create_gist(description=req.description or "", files_dict=req.files, is_public=bool(req.is_public))

@app.post("/api/github/upload")
async def handle_raw_github_upload(req: GitHubUploadRequest):
    return github_service.upload_project(
        project_path=req.path,
        repo_name=req.repo_name,
        is_private=bool(req.is_private),
        description=req.description,
        branch=req.branch or "main",
        bypass_secret_scan=bool(req.bypass_secret_scan),
        generate_ci=bool(req.generate_ci),
        custom_commit_msg=req.custom_commit_msg,
        enable_safety_guard=bool(req.enable_safety_guard),
        bypass_safety_guard=bool(req.bypass_safety_guard)
    )

@app.post("/api/github/git-exec")
async def handle_raw_voice_git(req: GitHubVoiceGitRequest):
    return github_service.execute_voice_git(
        project_path=req.path,
        action=req.action,
        commit_message=req.commit_message,
        branch=req.branch,
        files=req.files
    )

@app.post("/api/github/pre-push-check")
async def handle_raw_pre_push_check(req: GitHubPrePushCheckRequest):
    return github_service.run_pre_push_safety_guard(
        project_path=req.path,
        command=req.command
    )

@app.post("/api/github/conflicts/check")
async def handle_raw_conflicts_check(req: GitHubConflictResolveRequest):
    return github_service.detect_and_resolve_conflicts(
        project_path=req.path,
        target_branch=req.target_branch,
        auto_apply=False
    )

@app.post("/api/github/conflicts/resolve")
async def handle_raw_conflicts_resolve(req: GitHubConflictResolveRequest):
    return github_service.detect_and_resolve_conflicts(
        project_path=req.path,
        target_branch=req.target_branch,
        auto_apply=True
    )

@app.get("/api/github/alerts")
async def handle_raw_github_alerts(force: bool = False):
    return github_service.get_notifications_and_alerts(force_refresh=force)

@app.post("/api/github/diff")
async def handle_raw_git_diff(req: GitHubDiffRequest):
    return github_service.get_working_tree_diff(
        project_path=req.path,
        file_path=req.file_path
    )

@app.post("/api/github/stage")
async def handle_raw_git_stage(req: GitHubStageRequest):
    return github_service.stage_or_unstage_files(
        project_path=req.path,
        files=req.files or [],
        action=req.action or "stage"
    )

@app.post("/api/github/release/bump-suggest")
async def handle_raw_bump_suggest(req: GitHubBumpSuggestRequest):
    return github_service.suggest_and_bump_version(
        repo_name=req.repo_name,
        project_path=req.path
    )

@app.post("/api/github/doctor/audit")
async def handle_raw_doctor_audit(req: GitHubDoctorRequest):
    return github_service.audit_and_doctor_dependencies(
        project_path=req.path,
        auto_upgrade=False
    )

@app.post("/api/github/doctor/fix")
async def handle_raw_doctor_fix(req: GitHubDoctorRequest):
    return github_service.audit_and_doctor_dependencies(
        project_path=req.path,
        auto_upgrade=True
    )

from backend.pro_reasoning_agent import pro_reasoning_agent

class ProReasoningRequest(BaseModel):
    task: str
    code_context: Optional[str] = None
    include_workspace: Optional[bool] = False

@app.get("/api/pro/status")
async def get_pro_status():
    return pro_reasoning_agent.get_status()

@app.post("/api/pro/query")
async def handle_pro_query(req: ProReasoningRequest):
    return await asyncio.to_thread(
        pro_reasoning_agent.reason_and_solve,
        task=req.task,
        code_context=req.code_context,
        include_workspace=bool(req.include_workspace)
    )

# ---------- Spider-Code Microservice Reverse Proxy ----------
from fastapi import Request, Response
import httpx
from backend.tunnel_service import get_active_tunnel_url, is_tunnel_running, get_local_ip

CODE_AGENT_BASE = "http://127.0.0.1:8005"

@app.api_route("/api/code/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_code_agent(request: Request, full_path: str):
    target_url = f"{CODE_AGENT_BASE}/api/code/{full_path}"
    if request.url.query:
        target_url = f"{target_url}?{request.url.query}"

    body = await request.body()
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)
    headers[IPC_HEADER] = FRIDAY_IPC_TOKEN

    async with httpx.AsyncClient(timeout=60.0) as http_client:
        try:
            resp = await http_client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body
            )
            return Response(
                content=resp.content,
                status_code=resp.status_code,
                headers=dict(resp.headers)
            )
        except Exception as e:
            log.warning(f"Proxy notice: Code Agent unreachable on 8005 ({e})")
            return Response(
                content=json.dumps({"success": False, "error": f"Code Agent unreachable: {e}"}),
                status_code=502,
                media_type="application/json"
            )

# ---------- Spider-LinkedIn Microservice Reverse Proxy ----------
LINKEDIN_AGENT_BASE = "http://127.0.0.1:8007"

@app.api_route("/api/linkedin/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_linkedin_agent(request: Request, full_path: str):
    target_url = f"{LINKEDIN_AGENT_BASE}/api/linkedin/{full_path}"
    if request.url.query:
        target_url = f"{target_url}?{request.url.query}"

    body = await request.body()
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)
    headers[IPC_HEADER] = FRIDAY_IPC_TOKEN

    async with httpx.AsyncClient(timeout=60.0) as http_client:
        try:
            resp = await http_client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body
            )
            return Response(
                content=resp.content,
                status_code=resp.status_code,
                headers=dict(resp.headers)
            )
        except Exception as e:
            log.warning(f"Proxy notice: LinkedIn Agent unreachable on 8007 ({e}) - trying local service fallback")
            from backend.linkedin_service import linkedin_service
            if full_path == "status":
                return Response(content=json.dumps(linkedin_service.get_status()), media_type="application/json")
            elif full_path == "posts":
                return Response(content=json.dumps({"success": True, "posts": linkedin_service.get_posts_history()}), media_type="application/json")
            return Response(
                content=json.dumps({"success": False, "error": f"LinkedIn Agent unreachable: {e}"}),
                status_code=502,
                media_type="application/json"
            )

HEAL_AGENT_BASE = "http://127.0.0.1:8008"

@app.api_route("/api/heal/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_heal_agent(request: Request, full_path: str):
    target_url = f"{HEAL_AGENT_BASE}/api/heal/{full_path}"
    if request.url.query:
        target_url = f"{target_url}?{request.url.query}"

    body = await request.body()
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)
    headers[IPC_HEADER] = FRIDAY_IPC_TOKEN

    async with httpx.AsyncClient(timeout=60.0) as http_client:
        try:
            resp = await http_client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body
            )
            return Response(
                content=resp.content,
                status_code=resp.status_code,
                headers=dict(resp.headers)
            )
        except Exception as e:
            log.warning(f"Proxy notice: Self-Healing Agent unreachable on 8008 ({e}) - trying local service fallback")
            from backend.self_healing_service import self_healing_service
            if full_path == "status":
                audit = self_healing_service.run_system_health_audit()
                hist = self_healing_service.get_incident_history(5)
                return Response(
                    content=json.dumps({"success": True, "agent": "Self-Healing Fallback", "health_audit": audit, "recent_incidents": hist}),
                    media_type="application/json"
                )
            elif full_path == "history":
                hist = self_healing_service.get_incident_history(20)
                return Response(
                    content=json.dumps({"success": True, "history": hist}),
                    media_type="application/json"
                )
            elif full_path == "realtime":
                overview = self_healing_service.get_realtime_overview()
                return Response(
                    content=json.dumps(overview),
                    media_type="application/json"
                )
            elif full_path == "analytics":
                analytics = self_healing_service.get_healing_analytics()
                return Response(
                    content=json.dumps({"success": True, "analytics": analytics}),
                    media_type="application/json"
                )
            elif full_path == "lint":
                lint_res = self_healing_service.run_preflight_ast_lint()
                return Response(
                    content=json.dumps(lint_res),
                    media_type="application/json"
                )
            elif full_path == "chaos-test":
                chaos_res = self_healing_service.run_chaos_resilience_test()
                return Response(
                    content=json.dumps(chaos_res),
                    media_type="application/json"
                )
            elif full_path == "git-medic":
                git_res = self_healing_service.heal_git_repository()
                return Response(
                    content=json.dumps(git_res),
                    media_type="application/json"
                )
            return Response(
                content=json.dumps({"success": False, "error": f"Self-Healing Agent unreachable: {e}"}),
                status_code=502,
                media_type="application/json"
            )

@app.get("/api/heal/realtime")
async def get_raw_healing_realtime(force: bool = False):
    from backend.self_healing_service import self_healing_service
    return self_healing_service.get_realtime_overview(force_refresh=force)

@app.get("/api/tunnel/info")
async def get_tunnel_info(request: Request):
    t_url = get_active_tunnel_url()
    local_ip = get_local_ip()
    mk_status = master_key_security.get_status()

    info = {
        "active": is_tunnel_running() or (t_url is not None),
        "tunnel_url": t_url,
        "local_ip": local_ip,
        "local_url": f"http://{local_ip}:8000",
        "security_type": "SPIDY_MASTER_KEY",
        "pin_required": True,
        "master_key_required": True,
        "physical_usb_present": mk_status.get("physical_usb_present", False),
        "paired_device_name": mk_status.get("paired_device_name", "")
    }
    return info







AGENT_PORT_MAP = {
    # Port 8002 - Vision & Multimodal Agent
    "capture_vision_frame": "http://127.0.0.1:8002/api/vision/execute",
    "take_screenshot": "http://127.0.0.1:8002/api/vision/execute",

    # Port 8003 - Memory & Context Agent
    "add_note": "http://127.0.0.1:8003/api/memory/execute",
    "list_notes": "http://127.0.0.1:8003/api/memory/execute",
    "remember_user_fact": "http://127.0.0.1:8003/api/memory/execute",
    "recall_user_facts": "http://127.0.0.1:8003/api/memory/execute",
    "save_code_snippet": "http://127.0.0.1:8003/api/memory/execute",
    "list_code_snippets": "http://127.0.0.1:8003/api/memory/execute",
    "record_voice_memo": "http://127.0.0.1:8003/api/memory/execute",
    "list_voice_memos": "http://127.0.0.1:8003/api/memory/execute",
    "create_memory": "http://127.0.0.1:8003/api/memory/execute",
    "search_memories": "http://127.0.0.1:8003/api/memory/execute",
    "list_memories": "http://127.0.0.1:8003/api/memory/execute",
    "update_memory": "http://127.0.0.1:8003/api/memory/execute",
    "mark_memory_outdated": "http://127.0.0.1:8003/api/memory/execute",
    "create_project": "http://127.0.0.1:8003/api/memory/execute",
    "get_projects": "http://127.0.0.1:8003/api/memory/execute",
    "delete_memory": "http://127.0.0.1:8003/api/memory/execute",

    # Port 8004 - Spider-Sense Sentinel Agent
    "get_detailed_hardware_specs": "http://127.0.0.1:8004/api/sentinel/execute",
    "get_spider_sense_status": "http://127.0.0.1:8004/api/sentinel/execute",
    "get_system_telemetry": "http://127.0.0.1:8004/api/sentinel/execute",
    "get_full_health_report": "http://127.0.0.1:8004/api/sentinel/execute",
    "get_wifi_status": "http://127.0.0.1:8004/api/sentinel/execute",
    "get_system_info": "http://127.0.0.1:8004/api/sentinel/execute",
    "get_ip_address": "http://127.0.0.1:8004/api/sentinel/execute",
    "change_system_volume": "http://127.0.0.1:8004/api/sentinel/execute",
    "volume_up": "http://127.0.0.1:8004/api/sentinel/execute",
    "volume_down": "http://127.0.0.1:8004/api/sentinel/execute",
    "set_volume": "http://127.0.0.1:8004/api/sentinel/execute",
    "mute": "http://127.0.0.1:8004/api/sentinel/execute",
    "unmute": "http://127.0.0.1:8004/api/sentinel/execute",
    "set_brightness": "http://127.0.0.1:8004/api/sentinel/execute",
    "brightness_down": "http://127.0.0.1:8004/api/sentinel/execute",
    "brightness_up": "http://127.0.0.1:8004/api/sentinel/execute",
    "schedule_system_shutdown": "http://127.0.0.1:8004/api/sentinel/execute",
    "cancel_system_shutdown": "http://127.0.0.1:8004/api/sentinel/execute",
    "get_system_shutdown_status": "http://127.0.0.1:8004/api/sentinel/execute",

    # Port 8005 - Spider-Code Intelligence Agent
    "solve_leetcode_problem": "http://127.0.0.1:8005/api/code/execute",
    "emulate_human_typing_leetcode": "http://127.0.0.1:8005/api/code/execute",

    # Port 8006 - GitHub DevOps Agent
    "upload_project_to_github": "http://127.0.0.1:8006/api/github/execute",
    "get_github_overview": "http://127.0.0.1:8006/api/github/execute",
    "check_github_streak": "http://127.0.0.1:8006/api/github/execute",
    "get_github_issues_and_prs": "http://127.0.0.1:8006/api/github/execute",
    "create_github_issue": "http://127.0.0.1:8006/api/github/execute",
    "publish_github_release": "http://127.0.0.1:8006/api/github/execute",
    "generate_github_commit_message": "http://127.0.0.1:8006/api/github/execute",
    "get_github_traffic_and_stars": "http://127.0.0.1:8006/api/github/execute",
    "deploy_github_pages": "http://127.0.0.1:8006/api/github/execute",
    "review_github_pull_request": "http://127.0.0.1:8006/api/github/execute",
    "auto_fix_github_issue": "http://127.0.0.1:8006/api/github/execute",
    "inject_readme_badges": "http://127.0.0.1:8006/api/github/execute",
    "create_github_gist": "http://127.0.0.1:8006/api/github/execute",
    "git_voice_command": "http://127.0.0.1:8006/api/github/execute",
    "run_pre_push_guard": "http://127.0.0.1:8006/api/github/execute",
    "resolve_git_conflicts": "http://127.0.0.1:8006/api/github/execute",
    "get_github_alerts": "http://127.0.0.1:8006/api/github/execute",
    "audit_project_dependencies": "http://127.0.0.1:8006/api/github/execute",

    # Port 8007 - LinkedIn Professional Agent
    "generate_linkedin_post": "http://127.0.0.1:8007/api/linkedin/execute",
    "publish_linkedin_post": "http://127.0.0.1:8007/api/linkedin/execute",
    "share_project_on_linkedin": "http://127.0.0.1:8007/api/linkedin/execute",
    "create_linkedin_post_from_git": "http://127.0.0.1:8007/api/linkedin/execute",
    "generate_linkedin_carousel": "http://127.0.0.1:8007/api/linkedin/execute",
    "score_linkedin_post": "http://127.0.0.1:8007/api/linkedin/execute",
    "draft_linkedin_outreach": "http://127.0.0.1:8007/api/linkedin/execute",
    "optimize_linkedin_profile": "http://127.0.0.1:8007/api/linkedin/execute",
    "open_linkedin_drawer": "http://127.0.0.1:8007/api/linkedin/execute",
    "capture_learning_screenshot_post": "http://127.0.0.1:8007/api/linkedin/execute",
    "generate_ai_news_radar": "http://127.0.0.1:8007/api/linkedin/execute",

    # Port 8008 - Self-Healing Sentinel Agent
    "diagnose_and_heal_error": "http://127.0.0.1:8008/api/heal/execute",
    "auto_heal_cluster_health": "http://127.0.0.1:8008/api/heal/execute",
    "auto_heal_codebase_bug": "http://127.0.0.1:8008/api/heal/execute",
    "multi_agent_heal_code_bug": "http://127.0.0.1:8008/api/heal/execute",
    "get_predictive_watchdog_telemetry": "http://127.0.0.1:8008/api/heal/execute",
    "get_self_healing_history": "http://127.0.0.1:8008/api/heal/execute",
    "rollback_healing_action": "http://127.0.0.1:8008/api/heal/execute",
    "resurrect_microservice": "http://127.0.0.1:8008/api/heal/execute",
    "auto_heal_git_conflicts": "http://127.0.0.1:8008/api/heal/execute",
    "run_chaos_resilience_test": "http://127.0.0.1:8008/api/heal/execute",
    "get_healing_analytics": "http://127.0.0.1:8008/api/heal/execute",
    "run_preflight_ast_lint": "http://127.0.0.1:8008/api/heal/execute",

    # Port 8001 - Automation Agent Explicit Web & Tab Mappings
    "open_new_tab": "http://127.0.0.1:8001/api/automation/execute",
    "close_tab": "http://127.0.0.1:8001/api/automation/execute",
    "reopen_closed_tab": "http://127.0.0.1:8001/api/automation/execute",
    "switch_browser_tab": "http://127.0.0.1:8001/api/automation/execute",
    "open_youtube_search": "http://127.0.0.1:8001/api/automation/execute",
    "open_google_search": "http://127.0.0.1:8001/api/automation/execute",
    "open_website": "http://127.0.0.1:8001/api/automation/execute",
    "open_app": "http://127.0.0.1:8001/api/automation/execute",

    # Port 8010 - Master Cluster Orchestrator Agent
    "get_cluster_status": "http://127.0.0.1:8010/api/cluster/execute",
    "restart_agent_service": "http://127.0.0.1:8010/api/cluster/execute",
    "execute_multi_agent_workflow": "http://127.0.0.1:8010/api/cluster/execute",
    "get_workflow_status": "http://127.0.0.1:8010/api/cluster/execute",
    "auto_heal_cluster": "http://127.0.0.1:8010/api/cluster/execute",
    "broadcast_cluster_event": "http://127.0.0.1:8010/api/cluster/execute",
}

DEFAULT_AUTOMATION_AGENT_URL = "http://127.0.0.1:8001/api/automation/execute"

USER_SCOPED_TOOLS = {
    "create_memory",
    "search_memories",
    "list_memories",
    "update_memory",
    "mark_memory_outdated",
    "create_project",
    "get_projects",
    "remember_user_fact",
    "recall_user_facts",
    "remember_preference",
    "recall_memory",
    "list_preferences",
    "list_learned_facts",
    "recall_deep_conversation_memory",
    "delete_memory",
}

async def dispatch_tool_via_agent_cluster(name: str, args: dict, user_id: Optional[str] = None):
    """Route tool execution to target specialized microservice agent with server-owned user identity enforcement."""
    t_name = name or ""
    t_args = dict(args or {})
    if t_name == "run_self_tests":
        return None, diagnostic_service.run_self_tests()

    # RES-02: Server-owned user identity enforcement for tenant-scoped tools
    if t_name in USER_SCOPED_TOOLS:
        if not user_id:
            log.warning("Rejecting unauthenticated call to user-scoped tool '%s'", t_name)
            return None, {"error": "UNAUTHENTICATED", "message": f"Tool '{t_name}' requires an authenticated user identity."}
        # Unconditionally override any caller-supplied or hallucinated identity
        if isinstance(args, dict):
            args["user_id"] = user_id
            if t_name == "create_project" or "owner_user_id" in args:
                args["owner_user_id"] = user_id
        t_args["user_id"] = user_id
        if t_name == "create_project" or "owner_user_id" in t_args:
            t_args["owner_user_id"] = user_id

    target_url = AGENT_PORT_MAP.get(t_name, DEFAULT_AUTOMATION_AGENT_URL)

    def _call_ipc():
        try:
            req_data = json.dumps({"name": t_name, "args": t_args}).encode("utf-8")
            req = urllib.request.Request(
                target_url,
                data=req_data,
                headers={
                    "Content-Type": "application/json",
                    IPC_HEADER: FRIDAY_IPC_TOKEN
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if not data.get("success"):
                    log.warning(f"Microservice Agent returned failure for '{t_name}': {data.get('error')}. Falling back to local dispatch.")
                    return dispatch_tool(t_name, t_args)
                return data.get("play_command"), data.get("execution_result")
        except Exception as e:
            log.warning(f"Microservice Agent IPC call notice for '{t_name}' @ {target_url}: {e}")
            try:
                return dispatch_tool(t_name, t_args)
            except Exception as tool_err:
                log.error(f"Uncaught exception executing tool '{t_name}': {tool_err}")
                from backend.self_healing_service import self_healing_service
                heal_res = self_healing_service.heal_error(
                    f"Tool '{t_name}' crashed: {tool_err}",
                    auto_apply=True,
                    context={"source_component": f"tool:{t_name}"}
                )
                return None, {
                    "result": "error",
                    "error": str(tool_err),
                    "self_healing": heal_res,
                    "voice_summary": f"Tool '{t_name}' encountered an error, but self-healing was triggered: {heal_res.get('voice_summary')}"
                }

    return await asyncio.to_thread(_call_ipc)



@app.websocket("/ws")
async def ws(websocket: WebSocket):
    client_ip = websocket.client.host if websocket.client else "127.0.0.1"
    host = websocket.headers.get("host", "").lower()
    is_cf = "trycloudflare.com" in host or "cloudflare" in host
    if client_ip in ("127.0.0.1", "::1", "localhost", "testclient") and is_cf:
        cf_ip = websocket.headers.get("cf-connecting-ip")
        if cf_ip:
            client_ip = cf_ip.strip()

    is_locked, remaining = auth_limiter.is_locked(client_ip)
    if is_locked:
        log.warning("Rejecting WebSocket from locked IP %s (%ss remaining)", client_ip, remaining)
        await websocket.accept()
        await websocket.send_text(json.dumps({
            "type": "error",
            "code": "RATE_LIMITED",
            "message": f"Rate limited. Too many failed attempts. Try again in {remaining}s."
        }))
        await websocket.close(code=4008, reason="Rate limited")
        return

    is_remote = False
    if websocket.headers.get("cf-ray") or websocket.headers.get("cf-connecting-ip") or is_cf:
        is_remote = True
    if client_ip not in ("127.0.0.1", "::1", "localhost", "testclient"):
        is_remote = True

    # 1. Strict Origin Validation (SEC-01)
    origin = websocket.headers.get("origin")
    if origin:
        if not re.match(ALLOWED_ORIGIN_REGEX, origin):
            log.warning("Rejecting WebSocket from untrusted origin '%s' (ip=%s)", origin, client_ip)
            await websocket.accept()
            await websocket.send_text(json.dumps({
                "type": "error",
                "code": "INVALID_ORIGIN",
                "message": "Origin not permitted by Spidy Security policy."
            }))
            await websocket.close(code=4003, reason="Invalid Origin")
            return
    else:
        # Browser WebSockets provide an Origin header; remote connections without Origin are rejected
        if is_remote:
            log.warning("Rejecting remote WebSocket without Origin header (ip=%s)", client_ip)
            await websocket.accept()
            await websocket.send_text(json.dumps({
                "type": "error",
                "code": "ORIGIN_REQUIRED",
                "message": "Origin header required for remote WebSocket connections."
            }))
            await websocket.close(code=4003, reason="Origin Required")
            return

    # 2. Authentication Validation
    session_token = (
        websocket.cookies.get("spidy_session", "") or
        websocket.headers.get("x-spidy-session", "") or
        websocket.query_params.get("session", "")
    ).strip()
    client_key = (
        websocket.cookies.get("spidy_master_key", "") or
        websocket.cookies.get("spidy_pin", "") or
        websocket.headers.get("x-spidy-master-key", "") or
        websocket.headers.get("x-spidy-pin", "") or
        websocket.query_params.get("master_key", "") or
        websocket.query_params.get("pin", "")
    ).strip()

    is_valid_session = bool(session_token and session_mgr.validate_session(session_token))
    is_valid_key = bool(client_key and verify_client_credentials(client_key))
    authenticated = is_valid_session or is_valid_key

    if not authenticated:
        auth_limiter.record_failure(client_ip)
        log.warning("Rejecting unauthorized WebSocket (remote=%s, client=%s): Spidy Master Key required", is_remote, client_ip)
        await websocket.accept()
        await websocket.send_text(json.dumps({
            "type": "error",
            "code": "AUTH_REQUIRED",
            "security_type": "SPIDY_MASTER_KEY",
            "message": "AUTH_REQUIRED: Valid Spidy Master Key, Passcode, or Session required."
        }))
        await websocket.close(code=4003, reason="Unauthorized")
        return

    auth_limiter.record_success(client_ip)

    # 3. Derive user identity from authenticated session (SEC-04)
    if is_valid_session:
        active_user_id = session_mgr.get_session_user(session_token) or "usr_master"
    else:
        active_user_id = "usr_master"

    await websocket.accept()

    global active_live_holder
    if active_live_holder["lock"] is None:
        active_live_holder["lock"] = asyncio.Lock()

    async with active_live_holder["lock"]:
        if active_live_holder["ws"] and active_live_holder["ws"] != websocket:
            old_ws = active_live_holder["ws"]
            log.info("Closing previous active WebSocket to prevent Live API concurrency conflicts.")
            try:
                await old_ws.close(code=1000, reason="Replaced by new connection")
            except Exception:
                pass
            active_connections.discard(old_ws)
        if active_live_holder["session_ctx"]:
            old_ctx = active_live_holder["session_ctx"]
            log.info("Closing previous Gemini Live session context.")
            try:
                await old_ctx.__aexit__(None, None, None)
            except Exception:
                pass
            active_live_holder["session_ctx"] = None

        active_live_holder["ws"] = websocket

    active_connections.add(websocket)
    if session_token:
        session_active_websockets.setdefault(session_token, set()).add(websocket)

    lang_code = websocket.query_params.get("lang", "auto")
    lang_name = LANGUAGE_MAP.get(lang_code, "Auto-Detect")

    models_to_try = [MODEL]
    for alt in ["gemini-2.5-flash-native-audio-latest", "gemini-3.8-live", "gemini-3.1-flash-live-preview"]:
        if alt not in models_to_try:
            models_to_try.append(alt)

    session_ctx = None
    session = None
    connected_model = None
    last_conn_err = None

    for m in models_to_try:
        try:
            log.info("Connecting Live session with %s (voice=%s, lang=%s)...", m, VOICE, lang_name)
            cfg = build_live_config(lang_name)
            session_ctx = client.aio.live.connect(model=m, config=cfg)
            session = await session_ctx.__aenter__()
            connected_model = m
            active_live_holder["session_ctx"] = session_ctx
            log.info("Live session open with %s for user '%s'", m, active_user_id)
            break
        except Exception as ce:
            last_conn_err = ce
            log.warning("Failed to connect Live session with model %s: %s", m, ce)
            session_ctx = None
            session = None

    if not session_ctx or not session:
        err_msg = f"Failed to connect to Gemini Live: {last_conn_err}"
        log.error(err_msg)
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "code": "LIVE_CONNECTION_FAILED",
                "message": err_msg
            }))
            await websocket.close(code=1011, reason="Live connection failed")
        except Exception:
            pass
        return

    try:
        # Per-turn transcript buffers for zero-latency audio streaming without blocking on disk commits
            turn_user_text_chunks: list[str] = []
            turn_friday_text_chunks: list[str] = []
            is_model_speaking: bool = False
            turn_interrupted: bool = False

            def join_transcript_chunks(chunks: list[str]) -> str:
                res = ""
                for c in chunks:
                    if not c:
                        continue
                    if not res:
                        res = c
                    elif res.endswith(" ") or res.endswith("-") or c.startswith(" ") or c in ('.', ',', '?', '!', ':', ';'):
                        res += c
                    else:
                        res += " " + c
                return res.strip()

            def flush_accumulated_turn(role: str, chunks: list[str]):
                if not chunks:
                    return
                full_text = join_transcript_chunks(chunks)
                if full_text:
                    try:
                        memory.add_turn(role, full_text, user_id=active_user_id)
                    except Exception as me:
                        log.warning(f"Error persisting {role} turn to memory: {me}")

            async def upstream():
                nonlocal is_model_speaking, turn_interrupted
                chunk_counter = 0
                while True:
                    msg = await websocket.receive()
                    if msg.get("type") == "websocket.disconnect":
                        log.info("upstream: browser disconnected")
                        return
                    raw = msg.get("bytes")
                    if raw:
                        chunk_counter += 1
                        # Acoustic Echo Shield: While model is actively generating/speaking,
                        # drop incoming mic chunks to prevent speaker bleed from self-interrupting Gemini Live
                        if is_model_speaking and not turn_interrupted:
                            continue

                        try:
                            import array
                            samples = array.array('h')
                            samples.frombytes(raw)
                            peak = max(abs(s) for s in samples) if samples else 0
                        except Exception:
                            peak = 0

                        if peak > 3000:
                            log.info("🗣️ [Microphone Speech Detected] Frame %d (%dB) | Peak: %d (%.1f%% of full scale)", chunk_counter, len(raw), peak, (peak / 32768.0) * 100)
                        elif chunk_counter % 150 == 1:
                            log.info("🎤 [Microphone Ambient] Frame %d (%dB) | Peak: %d (%.1f%%)", chunk_counter, len(raw), peak, (peak / 32768.0) * 100)

                        if session:
                            try:
                                await session.send_realtime_input(
                                    audio=types.Blob(data=raw, mime_type="audio/pcm;rate=16000"))
                            except Exception as e:
                                log.warning(f"Error sending realtime audio input upstream: {e}")
                        else:
                            # Local Ollama / Offline Privacy Mode: Audio frames stream safely without dropping connection
                            pass
                    text_msg = msg.get("text")
                    if text_msg:
                        try:
                            data = json.loads(text_msg)
                            if data.get("type") == "interrupted":
                                log.info("User barge-in: client requested interruption.")
                                is_model_speaking = False
                                turn_interrupted = True
                            elif data.get("type") in ("turn_end", "audio_stream_end"):
                                log.info("🎙️ Client signaled end of speech / turn completion.")
                                if session:
                                    try:
                                        await session.send_realtime_input(audio_stream_end=True)
                                    except Exception as e_end:
                                        log.warning(f"Error sending audio_stream_end to Gemini Live: {e_end}")
                            elif data.get("type") == "video_frame" and data.get("data"):
                                if session:
                                    try:
                                        import base64
                                        frame_raw = base64.b64decode(data["data"])
                                        await session.send_realtime_input(
                                            video=types.Blob(data=frame_raw, mime_type="image/jpeg")
                                        )
                                    except Exception as e_vid:
                                        log.warning(f"Error sending video frame upstream: {e_vid}")
                            elif data.get("type") == "toggle_vision":
                                v_active = bool(data.get("active", False))
                                await websocket.send_text(json.dumps({"type": "vision_status", "active": v_active}))
                            elif data.get("type") == "text" and data.get("text"):
                                u_text = data["text"].strip()
                                memory.add_turn("user", u_text, user_id=active_user_id)
                                await websocket.send_text(json.dumps({"type": "transcript", "role": "user", "text": u_text}))
                                if session:
                                    await session.send_client_content(
                                        turns=[types.Content(role="user", parts=[types.Part.from_text(text=u_text)])],
                                        turn_complete=True
                                    )
                        except Exception as e:
                            log.warning(f"Error handling text/video input: {e}")

            async def handle(response):
                nonlocal is_model_speaking, turn_interrupted
                try:
                    sc = getattr(response, "server_content", None)
                    tc = getattr(response, "tool_call", None)
                    if sc is not None:
                        # If server detects interruption, immediately stop playback and clear client audio queue
                        if getattr(sc, "interrupted", None):
                            log.info("Gemini Live signaled turn interruption.")
                            is_model_speaking = False
                            turn_interrupted = False
                            await websocket.send_text(json.dumps({"type": "interrupted"}))
                            if turn_friday_text_chunks:
                                asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "friday", list(turn_friday_text_chunks)))
                                turn_friday_text_chunks.clear()
                            return

                        # If user interrupted this turn, discard all residual in-flight chunks until turn completes
                        if turn_interrupted:
                            if getattr(sc, "turn_complete", False):
                                is_model_speaking = False
                                turn_interrupted = False
                            return

                        mt = getattr(sc, "model_turn", None)
                        it = getattr(sc, "input_transcription", None)
                        ot = getattr(sc, "output_transcription", None)

                        # 1. Immediate priority send of 24k voice audio bytes (highest priority, 0ms lag)
                        if mt and getattr(mt, "parts", None):
                            for part in mt.parts:
                                idata = getattr(part, "inline_data", None)
                                if idata and getattr(idata, "data", None):
                                    if not is_model_speaking:
                                        is_model_speaking = True
                                        await websocket.send_text(json.dumps({"type": "speaking_started"}))
                                    await websocket.send_bytes(idata.data)  # 24k voice

                        # If model has started producing output, user's input turn is complete
                        if mt and turn_user_text_chunks:
                            asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "user", list(turn_user_text_chunks)))
                            turn_user_text_chunks.clear()

                        # 2. Send transcript text bound to active user for live HUD UI display
                        if it and getattr(it, "text", None):
                            log.info("🗣️ [User Voice Transcribed]: '%s'", it.text)
                            turn_user_text_chunks.append(it.text)
                            await websocket.send_text(json.dumps({"type": "transcript", "role": "user", "text": it.text}))
                        if ot and getattr(ot, "text", None):
                            log.info("🤖 [Friday Response Transcribed]: '%s'", ot.text)
                            turn_friday_text_chunks.append(ot.text)
                            await websocket.send_text(json.dumps({"type": "transcript", "role": "friday", "text": ot.text}))

                        # 3. When model turn finishes, flush complete utterance asynchronously to DB
                        if getattr(sc, "turn_complete", False):
                            is_model_speaking = False
                            turn_interrupted = False
                            await websocket.send_text(json.dumps({"type": "turn_complete"}))
                            if turn_user_text_chunks:
                                asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "user", list(turn_user_text_chunks)))
                                turn_user_text_chunks.clear()
                            if turn_friday_text_chunks:
                                asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "friday", list(turn_friday_text_chunks)))
                                turn_friday_text_chunks.clear()

                    if tc:
                        results = []
                        for fc in tc.function_calls:
                            f_args = dict(getattr(fc, "args", None) or {})
                            log.info("🛠️ [Gemini Live Tool Call]: '%s' with args: %s", fc.name, f_args)
                            # Ensure memory tools operate on authenticated tenant user_id (RES-02)
                            if fc.name in USER_SCOPED_TOOLS:
                                f_args["user_id"] = active_user_id
                                if fc.name == "create_project" or "owner_user_id" in f_args:
                                    f_args["owner_user_id"] = active_user_id
                            # Broadcast Live Task / Search Progress to Front-end HUD
                            try:
                                await websocket.send_text(json.dumps({
                                    "type": "task_progress",
                                    "tool": fc.name,
                                    "status": "in_progress",
                                    "args": {k: (str(v)[:120] if not isinstance(v, (dict, list)) else v) for k, v in f_args.items()}
                                }))
                            except Exception:
                                pass

                            cmd, result = await dispatch_tool_via_agent_cluster(fc.name, f_args, user_id=active_user_id)

                            try:
                                # Prepare sanitized payload for rich frontend HUD cards
                                safe_payload = None
                                if isinstance(result, (dict, list, int, float, bool, str)):
                                    try:
                                        json.dumps(result)
                                        safe_payload = result
                                    except Exception:
                                        safe_payload = str(result)[:500]
                                else:
                                    safe_payload = str(result)[:500]

                                await websocket.send_text(json.dumps({
                                    "type": "task_progress",
                                    "tool": fc.name,
                                    "status": "completed",
                                    "summary": str(result)[:250],
                                    "data": safe_payload
                                }))
                            except Exception:
                                pass
                            if cmd:
                                if cmd.get("action") == "start_vision":
                                    await websocket.send_text(json.dumps({"type": "vision_status", "active": True}))
                                elif cmd.get("action") == "stop_vision":
                                    await websocket.send_text(json.dumps({"type": "vision_status", "active": False}))
                                await websocket.send_text(json.dumps({"type": "play", **cmd}))
                            if isinstance(result, dict) and "self_healing" in result:
                                try:
                                    await websocket.send_text(json.dumps({"type": "self_healing_alert", "incident": result["self_healing"]}))
                                except Exception:
                                    pass
                            if isinstance(result, dict) and result.get("status") == "PENDING_USER_CONFIRMATION":
                                try:
                                    await websocket.send_text(json.dumps({
                                        "type": "typing_authorization_request",
                                        "action_id": result.get("action_id"),
                                        "target": result.get("target"),
                                        "text_preview": result.get("text_preview"),
                                        "prompt_for_user": result.get("prompt_for_user")
                                    }))
                                except Exception:
                                    pass
                            if isinstance(result, dict) and result.get("status") == "COMPLETED" and fc.name in ("type_anywhere_with_confirmation", "confirm_system_typing"):
                                try:
                                    await websocket.send_text(json.dumps({
                                        "type": "typing_completed",
                                        "action_id": result.get("action_id"),
                                        "target": result.get("target"),
                                        "chars_typed": result.get("chars_typed")
                                    }))
                                except Exception:
                                    pass
                            resp_payload = result if isinstance(result, dict) else {"result": str(result)}
                            results.append(types.FunctionResponse(id=fc.id, name=fc.name, response=resp_payload))
                        await session.send_tool_response(function_responses=results)
                except Exception as he:
                    log.warning(f"Error handling live response frame: {he}")

            async def downstream():
                # Continuous multi-turn receive loop — runs throughout entire session
                while True:
                    try:
                        async for response in session.receive():
                            await handle(response)
                        # Flush any remaining turn text at end of response stream
                        if turn_user_text_chunks:
                            asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "user", list(turn_user_text_chunks)))
                            turn_user_text_chunks.clear()
                        if turn_friday_text_chunks:
                            asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "friday", list(turn_friday_text_chunks)))
                            turn_friday_text_chunks.clear()
                    except Exception as ex:
                        log.info("downstream: session receive closed (%s)", ex)
                        return
                    await asyncio.sleep(0.01)

            up = asyncio.create_task(upstream(), name="upstream")
            down = asyncio.create_task(downstream(), name="downstream")
            done, pending = await asyncio.wait({up, down}, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                if t.cancelled():
                    log.info("%s task was cancelled", t.get_name())
                else:
                    exc = t.exception()
                    if exc:
                        log.info("%s task finished: %s", t.get_name(), exc)
                    else:
                        log.info("%s task ended -> tearing down", t.get_name())
            for t in pending:
                t.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
    except WebSocketDisconnect:
        log.info("ws disconnected")
    except (Exception, asyncio.CancelledError) as e:
        log.info("ws session completed: %s", e)
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": f"Session error: {e}"
            }))
        except Exception:
            pass
    finally:
        if active_live_holder.get("lock"):
            async with active_live_holder["lock"]:
                if active_live_holder.get("ws") == websocket:
                    active_live_holder["ws"] = None
                    active_live_holder["session_ctx"] = None
        if session_ctx:
            try:
                await session_ctx.__aexit__(None, None, None)
            except Exception:
                pass
        active_connections.discard(websocket)
        if session_token and session_token in session_active_websockets:
            session_active_websockets[session_token].discard(websocket)
            if not session_active_websockets[session_token]:
                session_active_websockets.pop(session_token, None)
        try:
            await websocket.close()
        except Exception:
            pass
    log.info("ws closed")



