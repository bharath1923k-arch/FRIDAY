"""Spidy Mobile Access Launcher & Tunnel Manager.

Starts a secure Cloudflare Tunnel with public HTTPS URL and ASCII QR code.
Allows you to access Spidy (Friday AI Voice Assistant) from your mobile phone from anywhere!
"""
import sys
import time
import socket
from pathlib import Path

# Fix Windows console UTF-8 output for QR code rendering
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.tunnel_service import start_tunnel, stop_tunnel, is_tunnel_running, get_local_ip

def is_port_open(host="127.0.0.1", port=8000, timeout=1.5) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        s.close()
        return True
    except Exception:
        return False

def main():
    print("=" * 65)
    print("📱 SPIDY MOBILE REMOTE ACCESS TUNNEL")
    print("=" * 65)

    if not is_port_open("127.0.0.1", 8000):
        print("⚠️  NOTICE: Friday Gateway (Port 8000) is NOT currently running.")
        print("   Please start Friday in another terminal using:")
        print("   👉 python run_friday.py\n")
        print("   Starting tunnel anyway so your public URL is ready...")
    else:
        print("✅ Friday Voice Gateway detected active on Port 8000!")

    url = start_tunnel(8000)
    if not url:
        print("❌ Failed to establish Cloudflare Tunnel. Check your internet connection.")
        sys.exit(1)

    print("🚀 Tunnel is LIVE and ready for mobile connections.")
    print("   Press Ctrl+C at any time to safely shut down the tunnel.\n")

    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down mobile access tunnel...")
        stop_tunnel()
        print("✨ Tunnel safely closed. Goodbye!")

if __name__ == "__main__":
    main()
