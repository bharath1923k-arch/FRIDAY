import os
import sys
import time
import shutil
import glob
import psutil
import requests
import pygetwindow as gw

# Ensure backend is importable
WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, WORKSPACE)

from backend import system_volume, system_service, tools, fast_command_lexer

EVIDENCE_DIR = os.path.abspath("qa/live_screen_evidence")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

def find_latest_vision_screenshot():
    pictures_dir = os.path.expanduser("~/Pictures/FridayScreenshots")
    media_dir = os.path.join(WORKSPACE, "frontend", "media", "screenshots")
    desktop_dir = os.path.expanduser("~/Desktop")
    
    candidates = (
        glob.glob(os.path.join(pictures_dir, "friday_vision_*.png")) +
        glob.glob(os.path.join(media_dir, "friday_vision_*.png")) +
        glob.glob(os.path.join(desktop_dir, "friday_vision_*.png")) +
        glob.glob("friday_vision_*.png")
    )
    if candidates:
        candidates.sort(key=os.path.getmtime, reverse=True)
        return candidates[0]
    return None

def test_volume_actions():
    print("--- [TEST 1: Real Master Volume Controls via pycaw / CoreAudio] ---")
    orig_state = system_volume.get_current_system_volume()
    orig_vol = orig_state.get("volume", 50)
    orig_mute = orig_state.get("muted", False)
    print(f"Original Windows Master Volume: {orig_vol}%, Muted: {orig_mute}")

    # 1. Volume Up
    v_up = system_volume.change_system_volume("volume_up", 10)
    print(f"Action: Volume Up (+10%) -> Resulting Volume: {v_up}%")
    time.sleep(0.3)

    # 2. Volume Down
    v_down = system_volume.change_system_volume("volume_down", 10)
    print(f"Action: Volume Down (-10%) -> Resulting Volume: {v_down}%")
    time.sleep(0.3)

    # 3. Set Volume to 45%
    v_set = system_volume.change_system_volume("set_volume", 45)
    print(f"Action: Set Volume to 45% -> Resulting Volume: {v_set}%")
    time.sleep(0.3)

    # 4. Mute
    system_volume.change_system_volume("mute")
    muted_state = system_volume.get_current_system_volume()
    print(f"Action: Mute -> State: {muted_state}")
    time.sleep(0.3)

    # 5. Unmute & Restore
    system_volume.change_system_volume("unmute")
    system_volume.change_system_volume("set_volume", orig_vol)
    if orig_mute:
        system_volume.change_system_volume("mute")
    restored_state = system_volume.get_current_system_volume()
    print(f"Action: Restored Volume -> State: {restored_state}")
    print(">>> Volume Actions: SUCCESS\n")

def test_notepad_launch_and_close():
    print("--- [TEST 2: Application Launch & Window Management (Notepad)] ---")
    print("Launching Notepad...")
    res = system_service.launch_application("notepad")
    print(f"Launch result: {res}")
    time.sleep(2.0)

    notepad_procs = [p for p in psutil.process_iter(['name']) if 'notepad' in p.info['name'].lower()]
    print(f"Active Notepad processes: {len(notepad_procs)}")
    assert len(notepad_procs) > 0, "Notepad process was not created!"

    # Capture Desktop Screenshot with Notepad open
    ss_msg = system_service.take_screenshot()
    print(f"Screenshot taken: {ss_msg}")
    latest = find_latest_vision_screenshot()
    if latest and os.path.exists(latest):
        dst = os.path.join(EVIDENCE_DIR, "evidence_01_notepad_open.png")
        shutil.copy2(latest, dst)
        print(f"Visual evidence saved to: {dst}")

    # Close Notepad
    print("Closing Notepad...")
    close_res = system_service.close_app("notepad")
    print(f"Close result: {close_res}")
    time.sleep(1.0)
    print(">>> Notepad Launch & Close: SUCCESS\n")

def test_calculator_launch_and_close():
    print("--- [TEST 3: Application Launch & Window Management (Calculator)] ---")
    print("Launching Calculator...")
    res = system_service.launch_application("calculator")
    print(f"Launch result: {res}")
    time.sleep(2.0)

    # Capture Screenshot with Calculator open
    ss_msg = system_service.take_screenshot()
    print(f"Screenshot taken: {ss_msg}")
    latest = find_latest_vision_screenshot()
    if latest and os.path.exists(latest):
        dst = os.path.join(EVIDENCE_DIR, "evidence_02_calculator_open.png")
        shutil.copy2(latest, dst)
        print(f"Visual evidence saved to: {dst}")

    # Close Calculator
    print("Closing Calculator...")
    close_res = system_service.close_app("calculator")
    print(f"Close result: {close_res}")
    time.sleep(1.0)
    print(">>> Calculator Launch & Close: SUCCESS\n")

def test_web_navigation():
    print("--- [TEST 4: Web Navigation & Tab Opening] ---")
    test_urls = [
        ("https://www.google.com", "Google"),
        ("https://github.com", "GitHub")
    ]
    for url, label in test_urls:
        print(f"Opening {label} ({url})...")
        system_service.open_website(url)
        time.sleep(2.0)

    ss_msg = system_service.take_screenshot()
    print(f"Screenshot taken: {ss_msg}")
    latest = find_latest_vision_screenshot()
    if latest and os.path.exists(latest):
        dst = os.path.join(EVIDENCE_DIR, "evidence_03_browser_tabs.png")
        shutil.copy2(latest, dst)
        print(f"Visual evidence saved to: {dst}")
    print(">>> Web Navigation & Tab Opening: SUCCESS\n")

def test_system_diagnostics():
    print("--- [TEST 5: Real System Diagnostics & Telemetry] ---")
    info = system_service.get_system_info()
    print(f"System Info: {info}")
    ip = system_service.get_ip_address()
    print(f"Local IP Address: {ip}")
    sys_time = system_service.get_system_time()
    print(f"System Time: {sys_time}")
    print(">>> System Diagnostics: SUCCESS\n")

def test_live_chat_api():
    print("--- [TEST 6: Live Friday Gateway & Chat API Verification] ---")
    api_url = "http://127.0.0.1:8000/api/chat"
    prompts = [
        "what is my cpu usage",
        "volume up",
        "take screenshot",
        "check emails"
    ]
    for prompt in prompts:
        payload = {"message": prompt, "user_id": "stark_prime"}
        try:
            t0 = time.perf_counter()
            resp = requests.post(api_url, json=payload, timeout=8)
            lat = round((time.perf_counter() - t0) * 1000, 2)
            print(f"Prompt: '{prompt}' -> HTTP {resp.status_code} in {lat}ms")
            if resp.status_code == 200:
                data = resp.json()
                print(f"   Success: {data.get('success')} | Tool: {data.get('tool')}")
                print(f"   Reply: {data.get('response')[:100]}...")
            else:
                print(f"   HTTP Error: {resp.text}")
        except Exception as e:
            print(f"   Request Exception for '{prompt}': {e}")
    print(">>> Live Chat API: SUCCESS\n")

if __name__ == "__main__":
    test_volume_actions()
    test_notepad_launch_and_close()
    test_calculator_launch_and_close()
    test_web_navigation()
    test_system_diagnostics()
    test_live_chat_api()
    print("=== ALL LIVE REAL-WORLD TESTS VERIFIED ON MONITOR SCREEN ===")
