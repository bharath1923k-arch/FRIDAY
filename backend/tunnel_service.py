"""Cloudflare Tunnel & Remote Access Orchestrator for Friday Voice Assistant.

Enables secure, zero-config HTTPS public access to Spidy from any smartphone
worldwide without port forwarding or router configuration.
"""
import os
import sys
import time
import json
import socket
import logging
import re
import urllib.request
import subprocess
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BIN_DIR = PROJECT_ROOT / "bin"
CLOUDFLARED_EXE = BIN_DIR / "cloudflared.exe"
TUNNEL_STATE_FILE = PROJECT_ROOT / ".tunnel_state.json"

log = logging.getLogger("spidy-tunnel")
logging.basicConfig(level=logging.INFO)

tunnel_process = None
_active_tunnel_url = None


def get_local_ip() -> str:
    """Detect LAN IP address of this machine."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_active_tunnel_url() -> str:
    """Return currently running tunnel URL or None."""
    global _active_tunnel_url
    if _active_tunnel_url:
        return _active_tunnel_url
    if TUNNEL_STATE_FILE.exists():
        try:
            with open(TUNNEL_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("url")
        except Exception:
            pass
    return None


def is_tunnel_running() -> bool:
    """Check if tunnel subprocess is alive."""
    global tunnel_process
    if tunnel_process and tunnel_process.poll() is None:
        return True
    return False


def ensure_cloudflared_binary() -> Path:
    """Ensure cloudflared executable exists, auto-downloading if necessary."""
    BIN_DIR.mkdir(exist_ok=True)
    if CLOUDFLARED_EXE.exists() and CLOUDFLARED_EXE.stat().st_size > 10_000_000:
        return CLOUDFLARED_EXE

    # Check if cloudflared is on system PATH
    import shutil
    path_bin = shutil.which("cloudflared")
    if path_bin:
        return Path(path_bin)

    print("⚡ cloudflared.exe not found. Downloading standalone binary...")
    url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    temp_target = BIN_DIR / "cloudflared_download.tmp"
    with urllib.request.urlopen(req, timeout=60) as resp, open(temp_target, "wb") as f:
        total = int(resp.headers.get("content-length", 0))
        downloaded = 0
        while True:
            chunk = resp.read(1024 * 512)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if total > 0:
                pct = int(downloaded / total * 100)
                sys.stdout.write(f"\rDownloading Cloudflare Tunnel: {pct}% ({downloaded // (1024*1024)}MB / {total // (1024*1024)}MB)")
                sys.stdout.flush()
    print("\nDownload finished.")
    if CLOUDFLARED_EXE.exists():
        try:
            CLOUDFLARED_EXE.unlink()
        except Exception:
            pass
    temp_target.rename(CLOUDFLARED_EXE)
    return CLOUDFLARED_EXE


def print_terminal_qr(url: str):
    """Render terminal QR code."""
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.print_ascii(invert=True)
    except Exception as e:
        log.debug(f"QR code rendering notice: {e}")


def start_tunnel(local_port: int = 8000, wait_for_url_timeout: int = 25) -> str:
    """Start Cloudflare Tunnel pointing to local_port, return public HTTPS URL."""
    global tunnel_process, _active_tunnel_url

    exe_path = ensure_cloudflared_binary()
    log.info(f"Using cloudflared binary at: {exe_path}")

    cmd = [
        str(exe_path),
        "tunnel",
        "--url", f"http://127.0.0.1:{local_port}",
        "--no-autoupdate"
    ]

    log.info(f"🚀 Spawning Cloudflare Tunnel to http://127.0.0.1:{local_port}...")
    tunnel_process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        encoding="utf-8",
        errors="replace"
    )

    tunnel_url = None
    start_time = time.time()
    url_pattern = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")

    # Read stderr/stdout for generated URL
    while time.time() - start_time < wait_for_url_timeout:
        line = tunnel_process.stderr.readline()
        if not line and tunnel_process.poll() is not None:
            break
        if line:
            match = url_pattern.search(line)
            if match:
                tunnel_url = match.group(0)
                break
        time.sleep(0.1)

    if not tunnel_url:
        # Check stdout as fallback
        try:
            out_sample, _ = tunnel_process.communicate(timeout=1)
            match = url_pattern.search(out_sample)
            if match:
                tunnel_url = match.group(0)
        except Exception:
            pass

    if tunnel_url:
        _active_tunnel_url = tunnel_url

        # Continuous background pipe drain to prevent Windows 4KB buffer deadlock
        def _drain_stream(stream):
            try:
                for _ in stream:
                    pass
            except Exception:
                pass
        import threading
        threading.Thread(target=_drain_stream, args=(tunnel_process.stderr,), daemon=True).start()
        threading.Thread(target=_drain_stream, args=(tunnel_process.stdout,), daemon=True).start()

        with open(TUNNEL_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "url": tunnel_url,
                "created_at": time.time(),
                "local_port": local_port
            }, f, indent=2)

        local_ip = get_local_ip()
        qr_tunnel_url = tunnel_url

        try:
            import urllib.request
            req = urllib.request.Request(
                f"http://127.0.0.1:{local_port}/api/auth/pair-token",
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=1.5) as r:
                pair_res = json.loads(r.read().decode("utf-8"))
                pair_tok = pair_res.get("pair_token")
                if pair_tok:
                    qr_tunnel_url = f"{tunnel_url}?pair={pair_tok}"
        except Exception:
            qr_tunnel_url = tunnel_url

        print("\n" + "=" * 62)
        print("🕷️  SPIDY MOBILE REMOTE ACCESS ACTIVATED!")
        print("=" * 62)
        print(f"🌍 PUBLIC SECURE HTTPS URL:\n   👉 {tunnel_url}\n")
        print(f"🏠 LOCAL WI-FI URL:\n   👉 http://{local_ip}:{local_port}\n")
        print("🔒 SECURITY: Protected by SPIDY MASTER KEY hardware presence & cryptographic sessions.")
        print("   (Ephemeral pairing token encoded into QR code below for instant zero-leak mobile connection)\n")
        print("📲 SCAN QR CODE WITH YOUR PHONE'S CAMERA TO CONNECT INSTANTLY:")
        print_terminal_qr(qr_tunnel_url)
        print("=" * 62 + "\n")
        return tunnel_url
    else:
        log.error("Could not extract Cloudflare Tunnel URL within timeout.")
        return None


def stop_tunnel():
    """Safely terminate tunnel process."""
    global tunnel_process, _active_tunnel_url
    if tunnel_process:
        try:
            log.info("Terminating Cloudflare Tunnel...")
            tunnel_process.terminate()
            tunnel_process.wait(timeout=3)
        except Exception:
            try:
                tunnel_process.kill()
            except Exception:
                pass
        tunnel_process = None
    _active_tunnel_url = None
    if TUNNEL_STATE_FILE.exists():
        try:
            TUNNEL_STATE_FILE.unlink()
        except Exception:
            pass


if __name__ == "__main__":
    url = start_tunnel(8000)
    if url:
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            stop_tunnel()
