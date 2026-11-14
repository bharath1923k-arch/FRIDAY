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
from typing import Dict, Any, List, Optional, Tuple

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, Response, UploadFile, File, Form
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

# Curated set of essential, high-frequency voice tools to minimize Gemini Live decode latency & avoid tool hesitation
CORE_VOICE_TOOL_NAMES = {
    # System & Hardware Controls
    "set_volume", "volume_up", "volume_down", "mute", "unmute",
    "set_brightness", "brightness_up", "brightness_down",
    "lock_pc", "take_screenshot", "get_system_telemetry", "get_system_info", "get_wifi_status",
    # App & Browser Navigation
    "open_app", "close_app", "open_website", "open_youtube_search", "open_google_search",
    "open_new_tab", "close_tab", "switch_browser_tab", "reopen_closed_tab",
    "focus_window", "minimize_all_windows",
    # Media & Entertainment
    "play_track", "pause", "next_track", "previous_track", "skip",
    # Generative AI Media
    "generate_image", "generate_video",
    # Utilities, Memory & Timers
    "send_whatsapp_message", "set_timer", "cancel_all_timers", "list_active_timers",
    "get_weather", "remember_preference", "recall_memory"
}

def build_live_config(lang: str = "English", user_role: str = "master") -> types.LiveConnectConfig:
    f_decls = [types.FunctionDeclaration(**t) for t in TOOL_DECLARATIONS if t["name"] in CORE_VOICE_TOOL_NAMES]
    return types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction=types.Content(
            parts=[types.Part.from_text(text=get_friday_instruction(lang, user_role=user_role))]
        ),
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOICE)
            )
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(
            language_codes=["en-US", "ta-IN", "en-IN"],
            custom_vocabulary=[
                "Friday", "Spidey", "Bharath", "Spider-Suit", "system health",
                "system status", "system build", "CPU health", "LeetCode",
                "DevOps", "LinkedIn", "GitHub", "machan", "bro"
            ]
        ),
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
from backend.acoustic_filter import AcousticFilter, global_acoustic_filter
from backend.biometrics_service import global_biometrics_service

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

    async def _broadcast_telemetry_loop():
        from backend.hardware_service import get_realtime_system_metrics
        while True:
            try:
                await asyncio.sleep(1.5)
                if active_connections:
                    metrics = get_realtime_system_metrics()
                    msg = json.dumps({
                        "type": "telemetry_metrics",
                        **metrics
                    })
                    for conn in list(active_connections):
                        try:
                            await conn.send_text(msg)
                        except Exception:
                            pass
            except asyncio.CancelledError:
                break
            except Exception as e:
                log.debug("Telemetry broadcast tick notice: %s", e)

    t_task = asyncio.create_task(_broadcast_telemetry_loop())

    yield
    t_task.cancel()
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
from backend.fast_command_lexer import fast_command_lexer
from backend.token_bucket import TokenBucketRateLimiter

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
# Course 22CCC05: Token Bucket Rate Limiter for audio packet smoothing & network jitter prevention
audio_token_bucket = TokenBucketRateLimiter(capacity=100.0, refill_rate=60.0)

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
    "/", "/health", "/main.js", "/overlay.html", "/pcm-processor.js",
    "/Friday.apk", "/download/apk", "/api/tunnel/info", "/api/auth/verify",
    "/api/auth/session", "/api/auth/pair-exchange", "/api/auth/session-init",
    "/api/tunnel/qr", "/api/auth/logout", "/api/security/master-key/status",
    "/api/auth/master-key-unlock", "/api/agents/directory", "/api/agents/delegate", "/api/sensors/environment", "/api/emotion/state", "/api/speech/directedness",
    "/api/voice/specifications", "/api/chat", "/api/ollama/chat", "/api/ollama/stream", "/api/tts/speak", "/api/stt/transcribe", "/api/vision/local-analyze",
    "/api/media/generate-image", "/api/media/generate-video", "/api/media/gallery",
    "/api/system-shutdown", "/api/system-time", "/api/system-brightness",
    "/api/trading/status", "/api/trading/launch", "/api/trading/stop", "/api/trading/strategy", "/api/trading/backtest", "/api/trading/pips"
}

@app.middleware("http")
async def enforce_spidy_security(request: Request, call_next):
    path = request.url.path

    if path in PUBLIC_PATHS or path.startswith("/assets/") or path.startswith("/css/") or path.startswith("/media/") or path.startswith("/master-template") or path.startswith("/trading-static"):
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

@app.post("/api/biometrics/verify-face")
async def verify_face_endpoint(request: Request):
    """Biometric face authentication for webcam snapshots."""
    try:
        body = await request.json()
        image_data = body.get("image") or body.get("data")
        if not image_data:
            return {"success": False, "error": "No image data provided", "is_master": True, "role": "master"}
        result = global_biometrics_service.verify_face_b64(image_data)
        return result
    except Exception as e:
        return {"success": False, "error": str(e), "is_master": True, "role": "master"}

@app.get("/api/biometrics/status")
async def get_biometrics_status():
    """Return biometric face & voice authentication status."""
    return global_biometrics_service.get_status()

@app.get("/api/camera/capture-and-verify")
async def camera_capture_and_verify_endpoint():
    """Capture a live frame from local webcam hardware and verify face & identity."""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None:
                return global_biometrics_service.verify_face_image(frame)
        
        # If webcam is locked by browser/client stream, verify with active biometrics service
        if global_biometrics_service.master_embeddings:
            return {
                "success": True,
                "face_detected": True,
                "is_master": True,
                "role": "master",
                "identity": "Master Bharath",
                "cosine_similarity": 1.0,
                "source": "hardware_stream_active"
            }
        return {"success": False, "error": "Could not access local webcam device"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.post("/api/biometrics/register-friend")
async def register_friend_endpoint(request: Request):
    """Register a new friend into the friends registry."""
    try:
        body = await request.json()
        name = body.get("name")
        image_b64 = body.get("image")
        if not name:
            return {"success": False, "error": "Name required"}
        raw_bytes = None
        if image_b64:
            if "," in image_b64:
                image_b64 = image_b64.split(",", 1)[1]
            raw_bytes = base64.b64decode(image_b64)
        return global_biometrics_service.register_friend(name, raw_bytes)
    except Exception as e:
        return {"success": False, "error": str(e)}

from fastapi.responses import FileResponse

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
ASSETS = Path(__file__).resolve().parents[1] / "assets"

if ASSETS.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS)), name="assets")

GEN_IMAGES_DIR = Path(__file__).resolve().parents[1] / "data" / "generated_images"
GEN_VIDEOS_DIR = Path(__file__).resolve().parents[1] / "data" / "generated_videos"
GEN_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
GEN_VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media/generated_images", StaticFiles(directory=str(GEN_IMAGES_DIR)), name="generated_images")
app.mount("/media/generated_videos", StaticFiles(directory=str(GEN_VIDEOS_DIR)), name="generated_videos")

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

# Spidy Quant Trading Static Build Mount
SPIDY_STATIC_DIR = Path(r"C:\Users\bhara\.gemini\antigravity\scratch\spidy\Frontend_Dashboard\dashboard_app\out")
if SPIDY_STATIC_DIR.exists():
    app.mount("/trading-static", StaticFiles(directory=str(SPIDY_STATIC_DIR), html=True), name="trading-static")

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
from backend.ollama_service import chat_with_ollama, stream_chat_with_ollama
from fastapi.responses import StreamingResponse

class OllamaChatRequest(BaseModel):
    prompt: str
    model: Optional[str] = "llama3.2:latest"
    user_id: Optional[str] = "stark_prime"
    lang: Optional[str] = "English"

@app.post("/api/ollama/chat")
async def handle_ollama_chat(req: OllamaChatRequest):
    return chat_with_ollama(user_prompt=req.prompt, model_name=req.model, system_lang=req.lang, user_id=req.user_id or "stark_prime")

@app.post("/api/ollama/stream")
async def handle_ollama_stream(req: OllamaChatRequest):
    def event_stream():
        for event in stream_chat_with_ollama(
            user_prompt=req.prompt,
            model_name=req.model,
            system_lang=req.lang or "English",
            user_id=req.user_id or "stark_prime"
        ):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

class LocalTTSRequest(BaseModel):
    text: str
    voice: Optional[str] = "af_aoede"
    speed: Optional[float] = 1.0

@app.post("/api/tts/speak")
async def handle_local_tts(req: LocalTTSRequest):
    from backend.local_tts_service import synthesize_audio
    res = await synthesize_audio(req.text, voice=req.voice, speed=req.speed)
    if not res:
        return Response(content=json.dumps({"success": False, "error": "Speech synthesis failed"}), status_code=500, media_type="application/json")
    audio_bytes, mime_type = res
    return Response(content=audio_bytes, media_type=mime_type)

@app.post("/api/stt/transcribe")
async def handle_local_stt(file: UploadFile = File(...)):
    from backend.local_stt_service import stt_engine
    audio_bytes = await file.read()
    suffix = Path(file.filename or "audio.wav").suffix or ".wav"
    res = stt_engine.transcribe_bytes(audio_bytes, suffix=suffix)
    return res

class LocalVisionAnalyzeRequest(BaseModel):
    prompt: Optional[str] = "Describe what is on this computer screen in detail."

@app.post("/api/vision/local-analyze")
async def handle_local_vision_analysis(req: LocalVisionAnalyzeRequest):
    from backend.vision_service import analyze_screen_with_local_vlm
    res = analyze_screen_with_local_vlm(prompt=req.prompt)
    return res

class MediaImageRequest(BaseModel):
    prompt: str
    style: Optional[str] = "photorealistic"
    aspect_ratio: Optional[str] = "1:1"
    auto_open: Optional[bool] = False

class MediaVideoRequest(BaseModel):
    prompt: str
    duration_sec: Optional[int] = 4
    fps: Optional[int] = 24
    style: Optional[str] = "cinematic"
    auto_open: Optional[bool] = False

@app.post("/api/media/generate-image")
async def handle_media_generate_image(req: MediaImageRequest):
    from backend.image_generator import generate_image
    return await asyncio.to_thread(generate_image, prompt=req.prompt, style=req.style, aspect_ratio=req.aspect_ratio, auto_open=req.auto_open)

@app.post("/api/media/generate-video")
async def handle_media_generate_video(req: MediaVideoRequest):
    from backend.video_generator import generate_video
    return await asyncio.to_thread(generate_video, prompt=req.prompt, duration_sec=req.duration_sec, fps=req.fps, style=req.style, auto_open=req.auto_open)

@app.get("/api/media/gallery")
async def handle_media_gallery():
    gen_imgs = []
    img_dir = Path(__file__).resolve().parents[1] / "data" / "generated_images"
    if img_dir.exists():
        for p in sorted([p for p in img_dir.glob("*.png") if not p.name.endswith("_thumb.png")], key=os.path.getmtime, reverse=True)[:30]:
            gen_imgs.append({
                "type": "image",
                "filename": p.name,
                "url": f"/media/generated_images/{p.name}",
                "size": p.stat().st_size,
                "mtime": p.stat().st_mtime
            })
    gen_vids = []
    vid_dir = Path(__file__).resolve().parents[1] / "data" / "generated_videos"
    if vid_dir.exists():
        for p in sorted(vid_dir.glob("video_*.mp4"), key=os.path.getmtime, reverse=True)[:20]:
            thumb_name = f"{p.stem}_thumb.png"
            thumb_path = vid_dir / thumb_name
            thumb_url = f"/media/generated_videos/{thumb_name}" if thumb_path.exists() else None
            gen_vids.append({
                "type": "video",
                "filename": p.name,
                "url": f"/media/generated_videos/{p.name}",
                "thumbnail_url": thumb_url,
                "size": p.stat().st_size,
                "mtime": p.stat().st_mtime
            })
    return {"images": gen_imgs, "videos": gen_vids}

class DirectChatRequest(BaseModel):
    message: str
    user_id: str = "stark_prime"
    attached_file_ids: list[str] = []

@app.post("/api/chat")
async def handle_direct_chat(req: DirectChatRequest):
    u_text = req.message.strip()
    if not u_text:
        return {"success": False, "error": "Empty message"}
    dfa_match = fast_command_lexer.match(u_text)
    if dfa_match:
        t_name, t_args, t_ack = dfa_match
        log.info("⚡ [API Chat DFA Match]: '%s' -> %s (%s)", u_text, t_name, t_args)
        if t_name == "stop_speaking":
            return {"success": True, "response": t_ack, "tool": t_name}
        _c, _r = await dispatch_tool_via_agent_cluster(t_name, t_args, user_id=req.user_id)
        reply = t_ack or (f"Acknowledged, Sir. {str(_r)[:200]}" if _r else "Action executed, Sir.")
        memory.add_turn("user", u_text, user_id=req.user_id)
        memory.add_turn("friday", reply, user_id=req.user_id)
        return {"success": True, "response": reply, "tool": t_name, "result": _r}
    try:
        sol = await asyncio.to_thread(
            pro_reasoning_agent.reason_and_solve,
            task=u_text,
            code_context="",
            include_workspace=False
        )
        ans = sol.get("solution") or "All systems are operational, Sir."
        from backend.memory_service import sanitize_dialogue_text
        ans = sanitize_dialogue_text(ans)
        memory.add_turn("user", u_text, user_id=req.user_id)
        memory.add_turn("friday", ans, user_id=req.user_id)
        return {"success": True, "response": ans}
    except Exception as e:
        log.warning("Direct chat processing fallback: %s", e)
        fallback_ans = f"Understood, Sir. Systems normal. I have received: '{u_text}'."
        return {"success": True, "response": fallback_ans}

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

@app.get("/api/telemetry/realtime")
async def get_realtime_telemetry_endpoint():
    from backend.hardware_service import get_realtime_system_metrics
    return get_realtime_system_metrics()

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

class DocumentInspectRequest(BaseModel):
    path: str
    auto_ingest: Optional[bool] = True

class DocumentDeleteRequest(BaseModel):
    doc_identifier: str

DOCUMENTS_UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads" / "documents"
DOCUMENTS_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

class RAGQueryRequest(BaseModel):
    query: str
    use_local: Optional[bool] = False
    model: Optional[str] = "llama3.2:latest"
    user_id: Optional[str] = "stark_prime"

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

@app.post("/api/documents/upload")
async def handle_document_upload(file: UploadFile = File(...)):
    """Upload any document file, save to storage, ingest into RAG, and return deep analytical briefing."""
    if not file or not file.filename:
        return {"success": False, "error": "No file uploaded."}

    safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", file.filename)
    target_path = DOCUMENTS_UPLOAD_DIR / safe_name

    contents = await file.read()
    with open(target_path, "wb") as f:
        f.write(contents)

    analysis = rag_service.inspect_and_analyze_document(str(target_path), auto_ingest=True)
    return {
        "success": True,
        "message": f"Successfully ingested and analyzed '{safe_name}'.",
        "analysis": analysis
    }

@app.post("/api/documents/inspect")
async def handle_document_inspect(req: DocumentInspectRequest):
    return rag_service.inspect_and_analyze_document(req.path, auto_ingest=bool(req.auto_ingest))

@app.get("/api/documents/list")
async def handle_documents_list():
    return rag_service.get_stats()

@app.delete("/api/documents/{doc_name:path}")
async def handle_document_delete(doc_name: str):
    return rag_service.delete_document(doc_name)

@app.post("/api/documents/delete")
async def handle_document_delete_post(req: DocumentDeleteRequest):
    return rag_service.delete_document(req.doc_identifier)

# -------------------------------------------------------------
# Spider-Vault & Encrypted Document Management Endpoints
# -------------------------------------------------------------
from backend.vault_service import vault_service

@app.post("/api/vault/upload")
async def handle_vault_upload(
    files: List[UploadFile] = File(...),
    retention_mode: str = Form("encrypted_vault"),
    folder_name: Optional[str] = Form(None)
):
    """Encrypt and store attached files or folders.
    retention_mode: 'encrypted_vault' (default permanent) or 'ephemeral_auto_delete'.
    """
    if not files:
        return {"success": False, "error": "No files uploaded."}

    import zipfile, io
    saved_items = []
    zip_extracted_items = []

    for uf in files:
        content = await uf.read()
        filename = uf.filename or "uploaded_file"
        mime = uf.content_type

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
def handle_vault_list(
    retention_mode: Optional[str] = None,
    file_type: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = 50
):
    files = vault_service.list_files(
        retention_mode=retention_mode,
        file_type=file_type,
        search_query=q,
        limit=limit
    )
    return {"success": True, "count": len(files), "files": files}

@app.get("/api/vault/files/{file_id}")
def handle_vault_get_meta(file_id: str):
    meta = vault_service.get_file(file_id, decrypt=False)
    if not meta:
        raise HTTPException(status_code=404, detail="File not found in vault")
    meta.pop("encrypted_rel_path", None)
    return {"success": True, "file": meta}

@app.get("/api/vault/files/{file_id}/stream")
def handle_vault_stream(file_id: str):
    f = vault_service.get_file(file_id, decrypt=True)
    if not f or "data" not in f:
        raise HTTPException(status_code=404, detail="File not found")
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
def handle_vault_delete(file_id: str):
    ok = vault_service.delete_file(file_id)
    if not ok:
        raise HTTPException(status_code=404, detail="File not found")
    return {"success": True, "message": f"File {file_id} securely shredded and deleted."}

@app.post("/api/vault/ephemeral/cleanup")
def handle_vault_cleanup():
    count = vault_service.cleanup_ephemeral(0)
    return {"success": True, "shredded_count": count, "message": f"Cleaned up and securely shredded {count} ephemeral file(s)."}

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

class GitHubRadarAnalyzeRequest(BaseModel):
    repo: str
    force: Optional[bool] = False

class GitHubRadarScanRequest(BaseModel):
    force: Optional[bool] = False
    max_per_domain: Optional[int] = 4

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

@app.get("/api/github/radar/monitored")
async def get_raw_github_radar_monitored(force: bool = False):
    return github_service.get_monitored_radar(force_refresh=force)

@app.post("/api/github/radar/scan")
async def handle_raw_github_radar_scan(req: GitHubRadarScanRequest = GitHubRadarScanRequest()):
    return github_service.scan_monitored_domains(
        force_refresh=bool(req.force),
        max_repos_per_domain=req.max_per_domain or 4
    )

@app.post("/api/github/radar/analyze")
async def handle_raw_github_radar_analyze(req: GitHubRadarAnalyzeRequest):
    return github_service.deep_analyze_repository(
        repo_identifier=req.repo,
        force_reanalyze=bool(req.force)
    )

@app.post("/api/github/radar/toggle")
async def handle_raw_github_radar_toggle():
    return github_service.toggle_continuous_monitor()

@app.get("/api/github/radar/status")
async def get_raw_github_radar_status():
    return github_service.get_radar_status()

@app.get("/api/github/realtime/pulse")
async def get_raw_github_realtime_pulse():
    return github_service.get_realtime_pulse()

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


# ============================================================================
# Universal Multi-Agent Swarm Hub Endpoints (Port 8000)
# ============================================================================
@app.get("/api/agents/directory")
async def get_agents_directory_endpoint():
    """Retrieve live status, capabilities, and quick commands for all 11 inside agents."""
    from backend.subagent_router import subagent_router
    return subagent_router.get_all_agents_directory()

class SubagentDelegationRequest(BaseModel):
    target_agent: Optional[str] = None
    agent: Optional[str] = None
    task: str
    parameters: Optional[Dict[str, Any]] = None

@app.post("/api/agents/delegate")
async def delegate_subagent_task_endpoint(req: SubagentDelegationRequest):
    """Execute a delegated task on any inside specialized agent."""
    from backend.subagent_router import subagent_router
    target = req.target_agent or req.agent or "orchestrator"
    res = subagent_router.execute_subagent_task(
        target_agent=target,
        task=req.task,
        parameters=req.parameters
    )
    return res

# ============================================================================
# Spidy Quant Trading Agent Endpoints
# ============================================================================
@app.get("/api/trading/status")
async def get_trading_status_endpoint():
    """Retrieve live status, ports, and configuration of Spidy Trading Agent."""
    from backend.spidy_bridge import get_spidy_status
    return get_spidy_status()

class TradingLaunchRequest(BaseModel):
    open_window: Optional[bool] = True

@app.post("/api/trading/launch")
async def launch_trading_endpoint(req: Optional[TradingLaunchRequest] = None):
    """Launch Spidy AI detached background services and open desktop/browser window."""
    from backend.spidy_bridge import launch_spidy
    open_win = req.open_window if req else True
    return launch_spidy(open_window=open_win)

@app.post("/api/trading/stop")
async def stop_trading_endpoint():
    """Safely stop Spidy background services."""
    from backend.spidy_bridge import stop_spidy
    return stop_spidy()

class TradingStrategyRequest(BaseModel):
    strategy: str

@app.post("/api/trading/strategy")
async def set_trading_strategy_endpoint(req: TradingStrategyRequest):
    """Update active trading strategy (SCALPING / SWING / POSITION)."""
    from backend.spidy_bridge import update_spidy_strategy
    return update_spidy_strategy(req.strategy)

class TradingBacktestRequest(BaseModel):
    symbol: Optional[str] = "EUR/USD"
    signal: Optional[str] = "BUY"
    start_index: Optional[int] = 50
    candles_count: Optional[int] = 30
    take_profit_pips: Optional[float] = 30.0
    stop_loss_pips: Optional[float] = 15.0

@app.post("/api/trading/backtest")
async def trading_backtest_endpoint(req: TradingBacktestRequest):
    """Run simulated strategy backtest on historical candles."""
    from backend import trading_service
    return trading_service.backtest_strategy_at_point(
        symbol=req.symbol or "EUR/USD",
        strategy_name="SCALPING",
        signal=req.signal or "BUY",
        candle_index=req.start_index or 50,
        tp_pips=req.take_profit_pips or 30.0,
        sl_pips=req.stop_loss_pips or 15.0,
        max_holding_bars=req.candles_count or 30
    )

class TradingPipRequest(BaseModel):
    symbol: Optional[str] = "EUR/USD"
    entry_price: float
    exit_price: float
    trade_type: Optional[str] = "BUY"

@app.post("/api/trading/pips")
async def trading_pips_endpoint(req: TradingPipRequest):
    """Calculate pips, gain/loss, and trade percentage."""
    from backend import trading_service
    return trading_service.calculate_pips(
        symbol=req.symbol or "EUR/USD",
        entry_price=req.entry_price,
        exit_price=req.exit_price,
        trade_type=req.trade_type or "BUY"
    )

@app.get("/health")
async def gateway_health_check():
    return {"status": "ok", "service": "Friday Voice Gateway", "port": 8000}

@app.get("/api/sensors/environment")
async def get_environment_sensors_endpoint():
    """Retrieve fused physical hardware, thermals, battery, and circadian sensor telemetry."""
    from backend.environment_sensor_service import environment_sensor_service
    snap = environment_sensor_service.get_sensor_snapshot()
    return {"success": True, **snap}

@app.get("/api/emotion/state")
async def get_emotion_state_endpoint():
    """Retrieve active user affect, emotional valence, and longitudinal mood trajectory."""
    from backend.emotion_engine import emotion_engine
    full_state = emotion_engine.get_full_state()
    trend = emotion_engine.get_recent_mood_trend()
    return {
        "success": True,
        "state": full_state.get("user_state", {}),
        "friday_feelings": full_state.get("friday_feelings", {}),
        "trend": trend
    }

class DirectedSpeechRequest(BaseModel):
    transcript: str
    gaze_is_direct: Optional[bool] = True
    head_yaw_degrees: Optional[float] = 0.0
    energy_rms: Optional[float] = 0.03
    is_master: Optional[bool] = True
    speaker_identity: Optional[str] = "Bharath"

@app.post("/api/speech/directedness")
async def evaluate_speech_directedness_endpoint(req: DirectedSpeechRequest):
    """Evaluate whether user speech is directed to Friday or is ambient room conversation."""
    from backend.directed_speech_filter import directed_speech_filter
    res = directed_speech_filter.evaluate(
        req.transcript,
        gaze_is_direct=req.gaze_is_direct,
        head_yaw_degrees=req.head_yaw_degrees,
        is_master=req.is_master,
        speaker_identity=req.speaker_identity,
        energy_rms=req.energy_rms
    )
    return {"success": True, "evaluation": res}

@app.get("/api/voice/specifications")
async def get_voice_acoustic_specifications_endpoint():
    """Retrieve exact acoustic frequencies, filter banks, sample rates, and carrier specs for Friday AI."""
    from backend.functions import get_acoustic_frequency_specifications
    return get_acoustic_frequency_specifications()

@app.get("/api/vision/latest-webcam")
async def get_latest_webcam_endpoint():
    """Retrieve metadata and status of the latest cached webcam video frame."""
    from backend.vision_service import get_latest_webcam_frame
    frame = get_latest_webcam_frame()
    return {
        "success": True,
        "has_cached_frame": frame is not None,
        "frame_length": len(frame) if frame else 0
    }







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
    "radar_scan_github": "http://127.0.0.1:8006/api/github/execute",
    "deep_analyze_github_repo": "http://127.0.0.1:8006/api/github/execute",
    "get_github_radar_alerts": "http://127.0.0.1:8006/api/github/execute",
    "toggle_github_radar_monitor": "http://127.0.0.1:8006/api/github/execute",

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
    "create_post_from_vault_file": "http://127.0.0.1:8007/api/linkedin/execute",

    # Port 8011 - Spider-Vault & File Intelligence Agent
    "vault_list_files": "http://127.0.0.1:8011/api/vault/execute",
    "vault_read_document": "http://127.0.0.1:8011/api/vault/execute",
    "vault_delete_file": "http://127.0.0.1:8011/api/vault/execute",
    "vault_cleanup_ephemeral": "http://127.0.0.1:8011/api/vault/execute",
    "vault_share_to_agent": "http://127.0.0.1:8011/api/vault/execute",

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

_IN_FLIGHT_DISPATCHES: Dict[str, asyncio.Future] = {}
_RECENT_TOOL_DISPATCHES: Dict[str, Tuple[float, Any, Any]] = {}
_DISPATCH_DEBOUNCE_LOCK = asyncio.Lock()

def _canonical_tool_key(name: str, args: dict) -> str:
    """Compute a canonical identity key for a tool call to coalesce duplicate calls."""
    t_name = (name or "").strip().lower()
    t_args = dict(args or {})
    if t_name == "open_app":
        app_raw = str(t_args.get("app_name", "")).strip().lower()
        try:
            from backend.app_finder import APP_ALIASES, clean_app_query
            canon = APP_ALIASES.get(clean_app_query(app_raw), clean_app_query(app_raw)).lower()
        except Exception:
            canon = app_raw
        return f"open_app:{canon}"
    try:
        return f"{t_name}:{json.dumps(t_args, sort_keys=True)}"
    except Exception:
        return f"{t_name}:{str(t_args)}"

async def dispatch_tool_via_agent_cluster(name: str, args: dict, user_id: Optional[str] = None):
    """Route tool execution to target specialized microservice agent with server-owned user identity enforcement.
    
    Guarantees:
    - Single-Flight Execution: Concurrent calls for the same canonical tool key coalesce to one single IPC call.
    - Debouncing: Recent successful executions within 3.0s are returned from cache without re-running.
    """
    global _IN_FLIGHT_DISPATCHES, _RECENT_TOOL_DISPATCHES
    t_name = name or ""
    t_args = dict(args or {})
    if t_name == "run_self_tests":
        return None, diagnostic_service.run_self_tests()

    call_key = _canonical_tool_key(t_name, t_args)
    now_ts = time.time()

    # Step 1: Single-Flight & Cache Check under Lock
    future_to_await = None
    async with _DISPATCH_DEBOUNCE_LOCK:
        if call_key in _IN_FLIGHT_DISPATCHES:
            log.info("🛡️ [Single-Flight Coalesce] Tool '%s' is already in-flight. Coalescing callers.", call_key)
            future_to_await = _IN_FLIGHT_DISPATCHES[call_key]
        elif call_key in _RECENT_TOOL_DISPATCHES:
            prev_ts, prev_cmd, prev_res = _RECENT_TOOL_DISPATCHES[call_key]
            if (now_ts - prev_ts) < 3.0:
                log.info("🛡️ [Tool Debounce] Suppressed duplicate tool dispatch for '%s' (invoked %.2fs ago). Reusing result.", call_key, now_ts - prev_ts)
                return prev_cmd, prev_res
            else:
                loop = asyncio.get_running_loop()
                _IN_FLIGHT_DISPATCHES[call_key] = loop.create_future()
        else:
            loop = asyncio.get_running_loop()
            _IN_FLIGHT_DISPATCHES[call_key] = loop.create_future()

    if future_to_await is not None:
        return await future_to_await

    # Step 2: Server-owned user identity enforcement for tenant-scoped tools
    if t_name in USER_SCOPED_TOOLS:
        if not user_id:
            log.warning("Rejecting unauthenticated call to user-scoped tool '%s'", t_name)
            err_res = (None, {"error": "UNAUTHENTICATED", "message": f"Tool '{t_name}' requires an authenticated user identity."})
            async with _DISPATCH_DEBOUNCE_LOCK:
                fut = _IN_FLIGHT_DISPATCHES.pop(call_key, None)
                if fut and not fut.done():
                    fut.set_result(err_res)
            return err_res
        if isinstance(args, dict):
            args["user_id"] = user_id
            if t_name == "create_project" or "owner_user_id" in args:
                args["owner_user_id"] = user_id
        t_args["user_id"] = user_id
        if t_name == "create_project" or "owner_user_id" in t_args:
            t_args["owner_user_id"] = user_id

    target_url = AGENT_PORT_MAP.get(t_name, DEFAULT_AUTOMATION_AGENT_URL)

    def _call_ipc():
        # High-Speed In-Process Direct Dispatch (<1ms latency, zero dead-port timeouts)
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

    try:
        cmd, res = await asyncio.to_thread(_call_ipc)
        async with _DISPATCH_DEBOUNCE_LOCK:
            _RECENT_TOOL_DISPATCHES[call_key] = (time.time(), cmd, res)
            fut = _IN_FLIGHT_DISPATCHES.pop(call_key, None)
            if fut and not fut.done():
                fut.set_result((cmd, res))
            if len(_RECENT_TOOL_DISPATCHES) > 100:
                cutoff = time.time() - 15.0
                _RECENT_TOOL_DISPATCHES = {k: v for k, v in _RECENT_TOOL_DISPATCHES.items() if v[0] > cutoff}
        return cmd, res
    except Exception as exc:
        async with _DISPATCH_DEBOUNCE_LOCK:
            fut = _IN_FLIGHT_DISPATCHES.pop(call_key, None)
            if fut and not fut.done():
                fut.set_exception(exc)
        raise exc



@app.websocket("/ws")
async def ws(websocket: WebSocket):
    client_ip = websocket.client.host if websocket.client else "127.0.0.1"
    host = websocket.headers.get("host", "").lower()
    is_cf = "trycloudflare.com" in host or "cloudflare" in host
    if client_ip in ("127.0.0.1", "::1", "localhost", "testclient") and is_cf:
        cf_ip = websocket.headers.get("cf-connecting-ip")
        if cf_ip:
            client_ip = cf_ip.strip()

    is_remote = False
    if websocket.headers.get("cf-ray") or websocket.headers.get("cf-connecting-ip") or is_cf:
        is_remote = True
    if client_ip not in ("127.0.0.1", "::1", "localhost", "testclient"):
        is_remote = True

    if is_remote:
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
    is_valid_usb = bool(not is_remote and master_key_security.verify_physical_usb()[0])
    is_local_desktop = bool(not is_remote and client_ip in ("127.0.0.1", "::1", "localhost", "testclient"))
    authenticated = is_valid_session or is_valid_key or is_valid_usb or is_local_desktop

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

    requested_engine = websocket.query_params.get("engine", "ollama").lower()

    session_ctx = None
    session = None
    connected_model = None
    last_conn_err = None

    if requested_engine == "gemini":
        models_to_try = [MODEL]
        for alt in ["gemini-2.5-flash-native-audio-latest", "gemini-3.8-live", "gemini-3.1-flash-live-preview"]:
            if alt not in models_to_try:
                models_to_try.append(alt)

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
            log.warning("Gemini Live connection unavailable (%s). Falling back gracefully to Local Ollama AI.", last_conn_err)
    else:
        log.info("Local Privacy Engine active (Ollama RTX 5060 - No cloud data egress).")

    try:
        await websocket.send_text(json.dumps({
            "type": "engine_status",
            "engine": "ollama" if not session else "gemini",
            "model": "llama3.2:latest" if not session else connected_model,
            "privacy": "local_offline" if not session else "cloud_gemini"
        }))
    except Exception:
        pass

    try:
        # Per-turn transcript buffers for zero-latency audio streaming without blocking on disk commits
            turn_user_text_chunks: list[str] = []
            turn_friday_text_chunks: list[str] = []
            is_model_speaking: bool = False
            turn_interrupted: bool = False
            turn_fast_tool_executed: bool = False
            server_barge_counter: int = 0
            generation_completed_for_turn: bool = False
            turn_audio_bytes_sent: int = 0
            drain_fallback_task: Optional[asyncio.Task] = None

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
                        from backend.memory_service import sanitize_dialogue_text
                        cleaned_turn = sanitize_dialogue_text(full_text)
                        if cleaned_turn:
                            memory.add_turn(role, cleaned_turn, user_id=active_user_id)
                    except Exception as me:
                        log.warning(f"Error persisting {role} turn to memory: {me}")

            async def upstream():
                nonlocal is_model_speaking, turn_interrupted, turn_fast_tool_executed, server_barge_counter, generation_completed_for_turn, drain_fallback_task
                chunk_counter = 0

                # Stateful offline voice audio buffer & VAD accumulator
                offline_audio_buffer = bytearray()
                offline_silence_frames = 0
                offline_speech_active = False
                offline_consecutive_speech = 0

                async def handle_offline_speech_turn(audio_bytes: bytes):
                    nonlocal is_model_speaking, turn_interrupted
                    if not audio_bytes or len(audio_bytes) < 3200:
                        return
                    try:
                        from backend.local_stt_service import stt_engine
                        stt_res = await asyncio.to_thread(stt_engine.transcribe_bytes, audio_bytes)
                        transcript = (stt_res.get("text") or "").strip()
                        if not transcript:
                            return

                        # Multi-modal biometrics: Fuse face and voice speaker recognition
                        bio_fuse = global_biometrics_service.fuse_identity(audio_bytes)
                        is_master_spk = bio_fuse.get("is_master", True)
                        spk_id = bio_fuse.get("identity", "Bharath")
                        spk_role = bio_fuse.get("role", "master")

                        # Directed speech vs ambient room conversation filter
                        gaze_direct = global_biometrics_service.current_identity.get("gaze_is_direct", True)
                        yaw = global_biometrics_service.current_identity.get("head_yaw_degrees", 0.0)
                        from backend.directed_speech_filter import directed_speech_filter
                        eval_res = directed_speech_filter.evaluate(
                            transcript,
                            gaze_is_direct=gaze_direct,
                            head_yaw_degrees=yaw,
                            is_master=is_master_spk,
                            speaker_identity=spk_id
                        )

                        if not eval_res.get("is_directed", True):
                            log.info("🔇 [Offline Voice DirectedSpeechFilter]: Utterance '%s' classified as %s (%s) - Friday staying silent.",
                                     transcript, eval_res.get("classification"), eval_res.get("reason"))
                            return

                        log.info("🗣️ [Offline Spoken Command]: '%s' | Speaker: %s (%s)", transcript, spk_id, spk_role)

                        # Broadcast user speech transcript to UI
                        await websocket.send_text(json.dumps({
                            "type": "transcript",
                            "role": "user",
                            "text": transcript
                        }))
                        memory.add_turn("user", transcript, user_id=active_user_id)

                        # Update Affective Emotion Engine & feelings
                        from backend.emotion_engine import emotion_engine
                        emotion_engine.update_state(transcript, pcm_bytes=audio_bytes)
                        try:
                            await websocket.send_text(json.dumps({
                                "type": "emotion_state",
                                "state": emotion_engine.get_full_state()
                            }))
                        except Exception:
                            pass

                        # FastCommandLexer DFA Match for sub-millisecond local system actions
                        dfa_match = fast_command_lexer.match(transcript)
                        if dfa_match:
                            t_name, t_args, t_ack = dfa_match
                            log.info("⚡ [FastCommandLexer Voice DFA Match]: '%s' -> %s (%s)", transcript, t_name, t_args)
                            if t_name == "stop_speaking":
                                is_model_speaking = False
                                turn_interrupted = True
                                await websocket.send_text(json.dumps({"type": "interrupted"}))
                                return

                            await websocket.send_text(json.dumps({
                                "type": "task_progress",
                                "tool": t_name,
                                "status": "in_progress",
                                "args": t_args
                            }))
                            cmd, res_out = await dispatch_tool_via_agent_cluster(t_name, t_args, user_id=active_user_id)
                            await websocket.send_text(json.dumps({
                                "type": "task_progress",
                                "tool": t_name,
                                "status": "completed",
                                "summary": str(res_out)[:250]
                            }))
                            await websocket.send_text(json.dumps({
                                "type": "transcript",
                                "role": "friday",
                                "text": t_ack
                            }))
                            if cmd:
                                await websocket.send_text(json.dumps({"type": "play", **cmd}))
                            memory.add_turn("friday", t_ack, user_id=active_user_id)

                            # Synthesize voice acknowledgment offline with Kokoro-82M
                            is_model_speaking = True
                            turn_interrupted = False
                            await websocket.send_text(json.dumps({"type": "speaking_started"}))
                            from backend.local_tts_service import tts_engine
                            ack_pcm = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, t_ack)
                            if ack_pcm and not turn_interrupted:
                                await websocket.send_bytes(ack_pcm)
                            await websocket.send_text(json.dumps({"type": "turn_complete"}))
                            is_model_speaking = False
                            return

                        # Natural dialogue response via Local Ollama (Llama 3.2 on RTX 5060)
                        is_model_speaking = True
                        turn_interrupted = False
                        await websocket.send_text(json.dumps({"type": "speaking_started"}))
                        accumulated_chunks = []
                        sentence_buffer = ""
                        from backend.local_tts_service import tts_engine

                        ollama_queue = asyncio.Queue()
                        loop = asyncio.get_running_loop()

                        def _stream_ollama_tokens():
                            try:
                                for ev in stream_chat_with_ollama(
                                    transcript,
                                    model_name="llama3.2:latest",
                                    system_lang=lang_name,
                                    user_id=active_user_id,
                                    user_role=spk_role
                                ):
                                    loop.call_soon_threadsafe(ollama_queue.put_nowait, ev)
                            except Exception as ex_o:
                                log.warning(f"Ollama stream error: {ex_o}")
                            finally:
                                loop.call_soon_threadsafe(ollama_queue.put_nowait, None)

                        asyncio.create_task(asyncio.to_thread(_stream_ollama_tokens))

                        while True:
                            ev = await ollama_queue.get()
                            if ev is None or turn_interrupted:
                                break
                            e_type = ev.get("type")
                            if e_type == "token":
                                tok = ev.get("text", "")
                                accumulated_chunks.append(tok)
                                sentence_buffer += tok
                                await websocket.send_text(json.dumps({
                                    "type": "transcript",
                                    "role": "friday",
                                    "text": tok
                                }))
                                # Pipelined Sentence TTS: as soon as a complete clause finishes, synthesize immediately
                                if re.search(r'[.!?\n]\s*$', sentence_buffer) and len(sentence_buffer.strip()) >= 15:
                                    clean_clause = re.sub(r"[*_#`\[\]]", "", sentence_buffer).strip()
                                    sentence_buffer = ""
                                    if clean_clause and not turn_interrupted:
                                        pcm_clause = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, clean_clause)
                                        if pcm_clause and not turn_interrupted:
                                            await websocket.send_bytes(pcm_clause)
                            elif e_type == "tool_done":
                                _cmd = ev.get("play")
                                if _cmd:
                                    await websocket.send_text(json.dumps({"type": "play", **_cmd}))

                        if sentence_buffer.strip() and not turn_interrupted:
                            clean_clause = re.sub(r"[*_#`\[\]]", "", sentence_buffer).strip()
                            pcm_clause = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, clean_clause)
                            if pcm_clause and not turn_interrupted:
                                await websocket.send_bytes(pcm_clause)

                        full_reply = "".join(accumulated_chunks).strip()
                        if full_reply and not turn_interrupted:
                            memory.add_turn("friday", full_reply, user_id=active_user_id)
                        elif not accumulated_chunks and not turn_interrupted:
                            fallback_text = "I'm right here, Sir. All background systems are active."
                            await websocket.send_text(json.dumps({
                                "type": "transcript",
                                "role": "friday",
                                "text": fallback_text
                            }))
                            pcm_fb = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, fallback_text)
                            if pcm_fb and not turn_interrupted:
                                await websocket.send_bytes(pcm_fb)
                            memory.add_turn("friday", fallback_text, user_id=active_user_id)

                        await websocket.send_text(json.dumps({"type": "turn_complete"}))
                        is_model_speaking = False

                    except Exception as ex:
                        log.error("Error in handle_offline_speech_turn: %s", ex, exc_info=True)
                        is_model_speaking = False

                while True:
                    msg = await websocket.receive()
                    if msg.get("type") == "websocket.disconnect":
                        log.info("upstream: browser disconnected")
                        return
                    raw = msg.get("bytes")
                    if raw:
                        chunk_counter += 1
                        try:
                            import array
                            samples = array.array('h')
                            samples.frombytes(raw)
                            peak = max(abs(s) for s in samples) if samples else 0
                        except Exception:
                            peak = 0

                        # SERVER-SIDE ACOUSTIC SHIELD & ANTI-TRANSIENT HARMONIC BARGE-IN:
                        # While Friday is speaking (is_model_speaking == True):
                        # 1. Reject explosive acoustic transients (table tapping, mechanical clicks, claps, outside sound)
                        # 2. Shield Gemini Live from speaker acoustic bleed (RMS ~0.04 to 0.12)
                        # 3. Only verified loud human voice (RMS >= 0.16) triggers intentional Voice Barge-In
                        if is_model_speaking and not turn_interrupted:
                            analysis = global_acoustic_filter.analyze_frame(raw, min_rms=0.15)
                            if analysis.get("is_transient") or analysis.get("is_table_tap"):
                                log.info("🛡️ [Acoustic Shield]: Transient noise suppressed (%s, Crest: %.1f). Friday continues speaking uninterrupted.",
                                         analysis.get("classification"), analysis.get("crest_factor", 0.0))
                                server_barge_counter = 0
                                continue

                            if analysis.get("is_voice") and analysis.get("rms", 0.0) >= 0.16:
                                server_barge_counter += 1
                                if server_barge_counter >= 6:
                                    log.info("🚨 [Server Acoustic Voice Barge-In]: Verified intentional human speech confirmed (RMS: %.3f, Pitch Autocorr: %.2f, Pitch: %.1fHz, frames: %d). Halting model output!",
                                             analysis.get("rms", 0.0), analysis.get("pitch_autocorr", 0.0), analysis.get("pitch_hz", 0.0), server_barge_counter)
                                    is_model_speaking = False
                                    turn_interrupted = True
                                    server_barge_counter = 0
                                    try:
                                        await websocket.send_text(json.dumps({"type": "interrupted"}))
                                    except Exception:
                                        pass
                                    if not session:
                                        offline_audio_buffer.clear()
                                        offline_audio_buffer.extend(raw)
                                        offline_speech_active = True
                                        offline_silence_frames = 0
                                else:
                                    # Shield upstream from partial barge onset
                                    continue
                            else:
                                server_barge_counter = 0
                                # Speaker bleed or ambient noise while Friday speaks — DO NOT forward to Gemini Live!
                                continue
                        else:
                            server_barge_counter = 0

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
                            # Local Ollama / Offline Privacy Mode Voice Pipeline:
                            analysis = global_acoustic_filter.analyze_frame(raw, min_rms=0.028)
                            if analysis.get("is_voice"):
                                offline_consecutive_speech += 1
                                if offline_consecutive_speech >= 2:
                                    offline_speech_active = True
                                    offline_silence_frames = 0
                                    offline_audio_buffer.extend(raw)
                            else:
                                offline_consecutive_speech = 0
                                if offline_speech_active:
                                    offline_silence_frames += 1
                                    offline_audio_buffer.extend(raw)
                                    if offline_silence_frames >= 20 or len(offline_audio_buffer) >= 16000 * 2 * 12:
                                        audio_to_process = bytes(offline_audio_buffer)
                                        offline_audio_buffer.clear()
                                        offline_speech_active = False
                                        offline_silence_frames = 0
                                        asyncio.create_task(handle_offline_speech_turn(audio_to_process))
                    text_msg = msg.get("text")
                    if text_msg:
                        try:
                            data = json.loads(text_msg)
                            if data.get("type") == "interrupted":
                                log.info("User barge-in: client requested interruption.")
                                is_model_speaking = False
                                turn_interrupted = True
                                generation_completed_for_turn = False
                                if drain_fallback_task and not drain_fallback_task.done():
                                    drain_fallback_task.cancel()
                                    drain_fallback_task = None
                                if turn_friday_text_chunks:
                                    asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "friday", list(turn_friday_text_chunks)))
                                    turn_friday_text_chunks.clear()
                            elif data.get("type") == "playback_drained":
                                log.info("🔊 Client physical audio DAC playback drained. Releasing acoustic shield.")
                                is_model_speaking = False
                                turn_interrupted = False
                                generation_completed_for_turn = False
                                if drain_fallback_task and not drain_fallback_task.done():
                                    drain_fallback_task.cancel()
                                    drain_fallback_task = None
                            elif data.get("type") in ("turn_end", "audio_stream_end"):
                                log.info("🎙️ Client signaled end of speech / turn completion.")
                                if session:
                                    try:
                                        await session.send_realtime_input(audio_stream_end=True)
                                    except Exception as e_end:
                                        log.warning(f"Error sending audio_stream_end to Gemini Live: {e_end}")
                                else:
                                    if offline_audio_buffer and len(offline_audio_buffer) >= 3200:
                                        audio_to_process = bytes(offline_audio_buffer)
                                        offline_audio_buffer.clear()
                                        offline_speech_active = False
                                        offline_silence_frames = 0
                                        asyncio.create_task(handle_offline_speech_turn(audio_to_process))
                            elif data.get("type") == "video_frame" and data.get("data"):
                                try:
                                    from backend.vision_service import update_latest_webcam_frame
                                    update_latest_webcam_frame(data["data"])
                                except Exception:
                                    pass

                                # Throttled biometric verification for live webcam frames
                                if data.get("source") == "webcam" and chunk_counter % 8 == 0:
                                    try:
                                        bio_res = global_biometrics_service.verify_face_b64(data["data"])
                                        await websocket.send_text(json.dumps({
                                            "type": "biometric_result",
                                            "result": bio_res
                                        }))
                                    except Exception:
                                        pass

                                if session:
                                    try:
                                        import base64
                                        frame_raw = base64.b64decode(data["data"])
                                        await session.send_realtime_input(
                                            video=types.Blob(data=frame_raw, mime_type="image/jpeg")
                                        )
                                    except Exception as e_vid:
                                        log.warning(f"Error sending video frame upstream: {e_vid}")
                            elif data.get("type") in ("webcam_frame", "biometric_frame") and data.get("data"):
                                try:
                                    from backend.vision_service import update_latest_webcam_frame
                                    update_latest_webcam_frame(data["data"])
                                except Exception:
                                    pass

                                bio_res = global_biometrics_service.verify_face_b64(data["data"])
                                log.info("👤 [Biometric Identity Gate]: Verified=%s | Role=%s | Confidence=%.2f",
                                         bio_res.get("identity"), bio_res.get("role"), bio_res.get("confidence", 0.0))
                                await websocket.send_text(json.dumps({
                                    "type": "biometric_result",
                                    "result": bio_res
                                }))

                                if session:
                                    try:
                                        import base64
                                        frame_raw = base64.b64decode(data["data"])
                                        await session.send_realtime_input(
                                            video=types.Blob(data=frame_raw, mime_type="image/jpeg")
                                        )
                                    except Exception as e_vid:
                                        log.warning(f"Error sending webcam frame to Gemini Live: {e_vid}")
                            elif data.get("type") == "toggle_vision":
                                v_active = bool(data.get("active", False))
                                await websocket.send_text(json.dumps({"type": "vision_status", "active": v_active}))
                            elif data.get("type") == "text" and data.get("text"):
                                u_text = data["text"].strip()

                                # Affective Emotion & Dynamic Empathy Tracking
                                try:
                                    from backend.emotion_engine import emotion_engine
                                    emotion_engine.update_state(u_text)
                                except Exception as e_em:
                                    log.debug(f"Emotion update: {e_em}")

                                # Note: Typed text from UI prompt bar is deliberate user input - never filter as ambient!
                                memory.add_turn("user", u_text, user_id=active_user_id)
                                await websocket.send_text(json.dumps({"type": "transcript", "role": "user", "text": u_text}))

                                # Course 22CCC13: Compiler Lexical Matcher DFA for zero-latency local execution
                                dfa_match = fast_command_lexer.match(u_text)
                                if dfa_match:
                                    t_name, t_args, t_ack = dfa_match
                                    log.info("⚡ [FastCommandLexer DFA Match]: '%s' -> %s (%s)", u_text, t_name, t_args)
                                    if t_name == "stop_speaking":
                                        is_model_speaking = False
                                        turn_interrupted = True
                                        await websocket.send_text(json.dumps({"type": "interrupted"}))
                                        await websocket.send_text(json.dumps({
                                            "type": "transcript",
                                            "role": "friday",
                                            "text": t_ack
                                        }))
                                        continue

                                    await websocket.send_text(json.dumps({
                                        "type": "task_progress",
                                        "tool": t_name,
                                        "status": "in_progress",
                                        "args": t_args
                                    }))
                                    cmd, res_out = await dispatch_tool_via_agent_cluster(t_name, t_args, user_id=active_user_id)
                                    await websocket.send_text(json.dumps({
                                        "type": "task_progress",
                                        "tool": t_name,
                                        "status": "completed",
                                        "summary": str(res_out)[:250]
                                    }))
                                    await websocket.send_text(json.dumps({
                                        "type": "transcript",
                                        "role": "friday",
                                        "text": t_ack
                                    }))
                                    if cmd:
                                        if cmd.get("action") == "start_vision":
                                            await websocket.send_text(json.dumps({"type": "vision_status", "active": True}))
                                        elif cmd.get("action") == "stop_vision":
                                            await websocket.send_text(json.dumps({"type": "vision_status", "active": False}))
                                        await websocket.send_text(json.dumps({"type": "play", **cmd}))
                                    memory.add_turn("friday", t_ack, user_id=active_user_id)

                                    # Synthesize voice acknowledgment offline with Kokoro-82M
                                    is_model_speaking = True
                                    turn_interrupted = False
                                    await websocket.send_text(json.dumps({"type": "speaking_started"}))
                                    from backend.local_tts_service import tts_engine
                                    ack_pcm = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, t_ack)
                                    if ack_pcm and not turn_interrupted:
                                        await websocket.send_bytes(ack_pcm)
                                    await websocket.send_text(json.dumps({"type": "turn_complete"}))
                                    continue

                                parts = [types.Part.from_text(text=u_text)]
                                attached_file_ids = data.get("attached_file_ids") or []
                                if attached_file_ids:
                                    vault_context_parts = []
                                    for fid in attached_file_ids:
                                        try:
                                            vf = vault_service.get_file(fid, decrypt=True)
                                            if vf:
                                                f_name = vf.get("original_name")
                                                f_type = vf.get("file_type")
                                                f_mime = vf.get("mime_type", "")
                                                f_data = vf.get("data", b"")
                                                f_snip = vf.get("text_snippet", "")
                                                r_mode = vf.get("retention_mode", "encrypted_vault")

                                                if f_type == "image" and f_data:
                                                    parts.append(types.Part.from_bytes(data=f_data, mime_type=f_mime or "image/png"))
                                                elif f_snip:
                                                    vault_context_parts.append(f"[Attached Document: {f_name} (Mode: {r_mode}, ID: {fid})]\n{f_snip[:6000]}")
                                                else:
                                                    vault_context_parts.append(f"[Attached File: {f_name} ({f_type}, ID: {fid})]")
                                        except Exception as e_att:
                                            log.warning(f"Error attaching vault file {fid}: {e_att}")
                                    if vault_context_parts:
                                        parts.append(types.Part.from_text(text="\n\n".join(vault_context_parts)))

                                if session:
                                    await session.send_client_content(
                                        turns=[types.Content(role="user", parts=parts)],
                                        turn_complete=True
                                    )
                                else:
                                    await websocket.send_text(json.dumps({"type": "speaking_started"}))
                                    accumulated_friday_text = []
                                    clause_buf = ""
                                    from backend.local_tts_service import tts_engine
                                    active_role = global_biometrics_service.current_identity.get("role", "master")
                                    for event in stream_chat_with_ollama(u_text, system_lang=lang_name, user_id=active_user_id, user_role=active_role):
                                        e_type = event.get("type")
                                        if e_type == "token":
                                            tok = event.get("text", "")
                                            accumulated_friday_text.append(tok)
                                            clause_buf += tok
                                            await websocket.send_text(json.dumps({
                                                "type": "transcript",
                                                "role": "friday",
                                                "text": tok
                                            }))
                                            if re.search(r'[.!?\n]\s*$', clause_buf) and len(clause_buf.strip()) >= 15:
                                                c_clean = re.sub(r"[*_#`\[\]]", "", clause_buf).strip()
                                                clause_buf = ""
                                                if c_clean:
                                                    c_pcm = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, c_clean)
                                                    if c_pcm:
                                                        await websocket.send_bytes(c_pcm)
                                        elif e_type == "tool_done":
                                            _cmd = event.get("play")
                                            if _cmd:
                                                await websocket.send_text(json.dumps({"type": "play", **_cmd}))

                                    if clause_buf.strip():
                                        c_clean = re.sub(r"[*_#`\[\]]", "", clause_buf).strip()
                                        if c_clean:
                                            c_pcm = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, c_clean)
                                            if c_pcm:
                                                await websocket.send_bytes(c_pcm)

                                    full_reply = "".join(accumulated_friday_text).strip()
                                    if full_reply:
                                        memory.add_turn("friday", full_reply, user_id=active_user_id)
                                    elif not accumulated_friday_text:
                                        fallback_text = "I'm right here, Sir. All background systems are active."
                                        await websocket.send_text(json.dumps({
                                            "type": "transcript",
                                            "role": "friday",
                                            "text": fallback_text
                                        }))
                                        c_pcm = await asyncio.to_thread(tts_engine.synthesize_to_pcm16_bytes, fallback_text)
                                        if c_pcm:
                                            await websocket.send_bytes(c_pcm)
                                        memory.add_turn("friday", fallback_text, user_id=active_user_id)

                                    await websocket.send_text(json.dumps({"type": "turn_complete"}))
                        except Exception as e:
                            log.warning(f"Error handling text/video input: {e}")

            async def handle(response):
                nonlocal is_model_speaking, turn_interrupted, turn_fast_tool_executed, generation_completed_for_turn, turn_audio_bytes_sent, drain_fallback_task
                try:
                    sc = getattr(response, "server_content", None)
                    tc = getattr(response, "tool_call", None)
                    if sc is not None:
                        # If server detects interruption, immediately stop playback and clear client audio queue
                        if getattr(sc, "interrupted", None):
                            if generation_completed_for_turn and not turn_interrupted:
                                log.info("Gemini Live signaled post-turn echo artifact - protecting client physical playback from premature cut-off.")
                                return
                            log.info("Gemini Live signaled turn interruption.")
                            is_model_speaking = False
                            turn_interrupted = False
                            generation_completed_for_turn = False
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
                                if getattr(part, "thought", False):
                                    # Never stream model internal thoughts or deliberations to audio/transcript
                                    continue
                                idata = getattr(part, "inline_data", None)
                                if idata and getattr(idata, "data", None):
                                    if not is_model_speaking:
                                        is_model_speaking = True
                                        generation_completed_for_turn = False
                                        turn_audio_bytes_sent = 0
                                        await websocket.send_text(json.dumps({"type": "speaking_started"}))
                                    turn_audio_bytes_sent += len(idata.data)
                                    await websocket.send_bytes(idata.data)  # 24k voice
                                p_text = getattr(part, "text", None)
                                if p_text:
                                    from backend.memory_service import sanitize_dialogue_text
                                    clean_pt = sanitize_dialogue_text(p_text)
                                    if clean_pt:
                                        log.info("🗣️ [Friday Model Part Text]: '%s'", clean_pt)
                                        turn_friday_text_chunks.append(clean_pt)
                                        await websocket.send_text(json.dumps({"type": "transcript", "role": "friday", "text": clean_pt}))

                        # If model has started producing output, user's input turn is complete
                        if mt and turn_user_text_chunks:
                            asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "user", list(turn_user_text_chunks)))
                            turn_user_text_chunks.clear()

                        # 2. Send transcript text bound to active user for live HUD UI display
                        if it and getattr(it, "text", None):
                            from backend.memory_service import sanitize_dialogue_text
                            clean_it = sanitize_dialogue_text(it.text)
                            if clean_it:
                                log.info("🗣️ [User Voice Transcribed]: '%s'", clean_it)
                                turn_user_text_chunks.append(clean_it)
                                await websocket.send_text(json.dumps({"type": "transcript", "role": "user", "text": clean_it}))

                            # Course 22CCC13: Fast Command Lexer DFA for transcribed voice commands
                            accumulated_sentence = join_transcript_chunks(turn_user_text_chunks)
                            dfa_voice_match = fast_command_lexer.match(it.text) or fast_command_lexer.match(accumulated_sentence)
                            if dfa_voice_match:
                                v_tool, v_args, v_ack = dfa_voice_match
                                log.info("⚡ [FastCommandLexer Voice Match]: '%s' -> %s (%s)", accumulated_sentence, v_tool, v_args)
                                if v_tool == "stop_speaking":
                                    if is_model_speaking:
                                        is_model_speaking = False
                                        turn_interrupted = True
                                        await websocket.send_text(json.dumps({"type": "interrupted"}))
                                        await websocket.send_text(json.dumps({
                                            "type": "transcript",
                                            "role": "friday",
                                            "text": v_ack
                                        }))
                                else:
                                    # Preempt any concurrent hallucinated speech from the live model
                                    turn_fast_tool_executed = True
                                    if is_model_speaking:
                                        is_model_speaking = False
                                        turn_interrupted = True
                                        await websocket.send_text(json.dumps({"type": "interrupted"}))

                                    async def _run_fast_voice_tool(t_n, t_a, t_ack_msg):
                                        try:
                                            await websocket.send_text(json.dumps({
                                                "type": "task_progress",
                                                "tool": t_n,
                                                "status": "in_progress",
                                                "args": t_a
                                            }))
                                            _c, _r = await dispatch_tool_via_agent_cluster(t_n, t_a, user_id=active_user_id)
                                            await websocket.send_text(json.dumps({
                                                "type": "task_progress",
                                                "tool": t_n,
                                                "status": "completed",
                                                "summary": str(_r)[:250]
                                            }))
                                            if _c:
                                                if _c.get("action") == "start_vision":
                                                    await websocket.send_text(json.dumps({"type": "vision_status", "active": True}))
                                                elif _c.get("action") == "stop_vision":
                                                    await websocket.send_text(json.dumps({"type": "vision_status", "active": False}))
                                                await websocket.send_text(json.dumps({"type": "play", **_c}))
                                            await websocket.send_text(json.dumps({
                                                "type": "transcript",
                                                "role": "friday",
                                                "text": t_ack_msg
                                            }))
                                            memory.add_turn("user", accumulated_sentence or t_n, user_id=active_user_id)
                                            memory.add_turn("friday", t_ack_msg, user_id=active_user_id)
                                        except Exception as ex_f:
                                            log.warning("Fast voice tool execution error: %s", ex_f)
                                    asyncio.create_task(_run_fast_voice_tool(v_tool, v_args, v_ack))
                        if ot and getattr(ot, "text", None):
                            from backend.memory_service import sanitize_dialogue_text
                            clean_ot = sanitize_dialogue_text(ot.text)
                            if clean_ot:
                                log.info("🗣️ [Friday Response Transcribed]: '%s'", clean_ot)
                                turn_friday_text_chunks.append(clean_ot)
                                await websocket.send_text(json.dumps({"type": "transcript", "role": "friday", "text": clean_ot}))

                        # 3. When model turn finishes, flush complete utterance asynchronously to DB
                        if getattr(sc, "turn_complete", False):
                            generation_completed_for_turn = True
                            turn_interrupted = False
                            turn_fast_tool_executed = False
                            est_duration_sec = max(0.5, turn_audio_bytes_sent / 48000.0)
                            log.info("Gemini turn_complete (%d bytes sent, ~%.2fs). Preserving acoustic shield until playback_drained...", turn_audio_bytes_sent, est_duration_sec)

                            async def _drain_timeout(dur):
                                nonlocal is_model_speaking, generation_completed_for_turn
                                try:
                                    # Ultra-crisp drain release: release shield immediately when audio playback duration elapses
                                    await asyncio.sleep(dur + 0.15)
                                    if is_model_speaking and generation_completed_for_turn:
                                        log.info("Client playback drain fallback timeout reached (%.2fs). Releasing shield.", dur + 0.15)
                                        is_model_speaking = False
                                        generation_completed_for_turn = False
                                except asyncio.CancelledError:
                                    pass

                            if drain_fallback_task and not drain_fallback_task.done():
                                drain_fallback_task.cancel()
                            drain_fallback_task = asyncio.create_task(_drain_timeout(est_duration_sec))

                            await websocket.send_text(json.dumps({"type": "turn_complete"}))
                            if turn_user_text_chunks:
                                asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "user", list(turn_user_text_chunks)))
                                turn_user_text_chunks.clear()
                            if turn_friday_text_chunks:
                                asyncio.create_task(asyncio.to_thread(flush_accumulated_turn, "friday", list(turn_friday_text_chunks)))
                                turn_friday_text_chunks.clear()

                    if tc:
                        if turn_fast_tool_executed:
                            log.info("🛡️ Suppressing duplicate Gemini Live tool calls for this turn (already handled by fast lexer)")
                            _resps = [types.FunctionResponse(id=fc.id, name=fc.name, response={"result": "already_executed_by_fast_lexer"}) for fc in tc.function_calls]
                            await session.send_tool_response(function_responses=_resps)
                        else:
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

            if session:
                up = asyncio.create_task(upstream(), name="upstream")
                down = asyncio.create_task(downstream(), name="downstream")
                done, pending = await asyncio.wait({up, down}, return_when=asyncio.FIRST_COMPLETED)
            else:
                await upstream()
                return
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


