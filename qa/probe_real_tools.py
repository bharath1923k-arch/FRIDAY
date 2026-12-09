import sys
import os
import traceback
from pathlib import Path

WORKSPACE = Path(r"D:\Voice Assisstant")
sys.path.insert(0, str(WORKSPACE))

VENV_PYTHON = WORKSPACE / ".venv" / "Scripts" / "python.exe"

results = {}

def test_func(name, fn, *args, **kwargs):
    try:
        res = fn(*args, **kwargs)
        results[name] = {"status": "SUCCESS", "result": str(res)[:100]}
        print(f"✅ {name}: SUCCESS")
    except Exception as e:
        results[name] = {"status": "FAIL", "error": str(e), "traceback": traceback.format_exc()}
        print(f"❌ {name}: FAIL -> {e}")

print("--- Testing Real Tools Execution ---")

# 1. Volume & Audio
try:
    from backend.system_volume import change_system_volume
    test_func("volume_set_50", change_system_volume, "set", 50)
    test_func("volume_up_10", change_system_volume, "up", 10)
    test_func("volume_down_20", change_system_volume, "down", 20)
    test_func("volume_mute", change_system_volume, "mute")
    test_func("volume_unmute", change_system_volume, "unmute")
    test_func("volume_get", change_system_volume, "get")
except Exception as e:
    print("Failed importing system_volume:", e)

# 2. Hardware & Telemetry
try:
    from backend.hardware_service import get_detailed_hardware_specs, get_wifi_status
    from backend.system_controls import get_system_telemetry
    test_func("get_detailed_hardware_specs", get_detailed_hardware_specs)
    test_func("get_wifi_status", get_wifi_status)
    test_func("get_system_telemetry", get_system_telemetry)
except Exception as e:
    print("Failed importing hardware_service/controls:", e)

# 3. Web Navigation & Browser Controller
try:
    from backend.web_controller import open_google_search, open_youtube_search
    test_func("open_google_search", open_google_search, "ethical hacking")
    test_func("open_youtube_search", open_youtube_search, "networking tutorials")
except Exception as e:
    print("Failed importing web_controller:", e)

# 4. Fast Command Lexer DFA
try:
    from backend.fast_command_lexer import fast_command_lexer
    test_func("lexer_open_chrome", fast_command_lexer.match, "open chrome")
    test_func("lexer_volume_up", fast_command_lexer.match, "volume up")
    test_func("lexer_mute", fast_command_lexer.match, "mute system")
    test_func("lexer_tamil_volume", fast_command_lexer.match, "volume konjam increase pannu")
    test_func("lexer_tamil_shutdown", fast_command_lexer.match, "சிஸ்டமை ஷட் டவுன் பண்ணு")
    test_func("lexer_negation", fast_command_lexer.match, "do not open chrome")
except Exception as e:
    print("Failed importing fast_command_lexer:", e)

# 5. Trading
try:
    from backend.trading_service import calculate_pips, backtest_strategy_at_point, generate_sample_candles
    test_func("calculate_pips_eurusd", calculate_pips, "EUR/USD", 1.1000, 1.1050)
    test_func("calculate_pips_sell", calculate_pips, "EUR/USD", 1.1000, 1.0950, "SELL")
    test_func("generate_sample_candles", generate_sample_candles, "EUR/USD", "15m", 10)
except Exception as e:
    print("Failed importing trading_service:", e)

# 6. LeetCode
try:
    from backend.leetcode_service import leetcode_service
    test_func("leetcode_solve", leetcode_service.solve_problem, "Two Sum", "java")
except Exception as e:
    print("Failed importing leetcode_service:", e)

# 7. Knowledge & Memory
try:
    from backend.memory_service import memory
    test_func("remember_preference", memory.set_preference, "qa_test_key", "FRIDAY-4821")
    test_func("recall_preference", memory.get_preference, "qa_test_key")
except Exception as e:
    print("Failed importing memory_service:", e)

# 8. Secret Shield
try:
    from backend.security.secret_shield import SecretShieldScanner
    scanner = SecretShieldScanner(WORKSPACE)
    test_func("secret_shield_scan", scanner.scan_content, "API_KEY = '" + "AIzaSy" + "D-1234567890abcdefghijklmnopqrstuvwxyz'")
except Exception as e:
    print("Failed importing secret_shield:", e)

# 9. Career & LinkedIn
try:
    from backend.career_service import career_service
    test_func("career_generate_resume", career_service.generate_ats_resume, target_role="Penetration Tester", experience_level="Entry")
except Exception as e:
    print("Failed importing career_service:", e)

print("\n--- Summary ---")
failed = [k for k, v in results.items() if v["status"] == "FAIL"]
print(f"Total tested: {len(results)}, Succeeded: {len(results) - len(failed)}, Failed: {len(failed)}")
if failed:
    print("Failed tests:")
    for f in failed:
        print(f"  {f}: {results[f]['error']}")
