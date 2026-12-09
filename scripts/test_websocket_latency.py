"""Tests WebSocket connection, telemetry streaming, and instant volume/brightness messages."""
import asyncio
import json
import time
import sys
from fastapi.testclient import TestClient

def test_ws_end_to_end():
    sys.path.insert(0, ".")
    from backend.raw_server import app
    
    print("Connecting to TestClient WebSocket...")
    client = TestClient(app)
    
    with client.websocket_connect("/ws?engine=gemini&lang=auto") as ws:
        # 1. First packet: connection greeting / model
        first_msg = ws.receive_json()
        print("Received initial packet:", first_msg.get("type"), first_msg.get("model"))
        
        # 2. Second packet: immediate zero-latency telemetry burst
        t_burst = ws.receive_json()
        print("Received immediate telemetry burst:", t_burst.get("type"), f"CPU={t_burst.get('cpu')}%")
        assert t_burst.get("type") == "telemetry_metrics"
        assert "cpu" in t_burst
        assert "ram" in t_burst
        
        # 3. Test instant volume message over WebSocket
        t0 = time.perf_counter()
        ws.send_json({"type": "set_volume", "volume": 72})
        vol_resp = ws.receive_json()
        dt_vol = (time.perf_counter() - t0) * 1000
        print(f"WebSocket set_volume response: {vol_resp} in {dt_vol:.2f}ms")
        assert vol_resp.get("type") == "volume_status"
        assert vol_resp.get("volume") == 72
        assert dt_vol < 100.0
        
        # 4. Test instant brightness message over WebSocket
        t0 = time.perf_counter()
        ws.send_json({"type": "set_brightness", "level": 88})
        bright_resp = ws.receive_json()
        dt_bright = (time.perf_counter() - t0) * 1000
        print(f"WebSocket set_brightness response: {bright_resp} in {dt_bright:.2f}ms")
        assert bright_resp.get("type") == "brightness_status"
        assert bright_resp.get("brightness") == 88
        assert dt_bright < 100.0
        
        print("\nWebSocket End-to-End Test PASSED with zero latency!")

if __name__ == "__main__":
    test_ws_end_to_end()
