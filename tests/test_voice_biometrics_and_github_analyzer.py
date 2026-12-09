"""Comprehensive test suite for Voice Biometrics, Guest Shield, and GitHub Analyzer."""
import pytest
import numpy as np
import wave
from pathlib import Path
from backend.biometrics_service import global_biometrics_service
from backend.github_analyzer_service import global_github_analyzer
from backend.spotify_service import search_track
from backend.fast_command_lexer import fast_command_lexer

MASTER_WAV = Path(r"C:/Users/bhara/.gemini/antigravity/brain/199ae10b-0858-4616-972b-ffd6af2e01e1/.user_uploaded/uploaded_media_1794934966688.wav")

def test_master_voice_biometrics_authentic():
    """Verify Master Bharath's real recorded voice audio produces is_master=True."""
    assert MASTER_WAV.exists(), "Master authentic WAV file must exist"
    with wave.open(str(MASTER_WAV), "rb") as w:
        raw = w.readframes(w.getnframes())

    res = global_biometrics_service.verify_voice_speaker(raw)
    assert res["is_master"] is True
    assert res["role"] == "master"
    assert res["identity"] == "Bharath"
    assert res["confidence"] >= 0.85
    assert res["execution_permitted"] is True

def test_guest_voice_shielding():
    """Verify guest voice with different pitch/timbre produces is_master=False and blocks execution."""
    t = np.arange(16000) / 16000.0
    guest_samples = (0.5 * np.sin(2 * np.pi * 230 * t) + 0.3 * np.sin(2 * np.pi * 460 * t)) * 32767.0
    guest_raw = guest_samples.astype(np.int16).tobytes()

    global_biometrics_service.set_voice_lock(True)
    res = global_biometrics_service.verify_voice_speaker(guest_raw)
    assert res["is_master"] is False
    assert res["role"] == "guest"
    assert "Guest" in res["identity"]
    assert res["confidence"] < 0.70
    assert res["execution_permitted"] is False

def test_voice_lock_toggle():
    """Verify Voice Lock status toggle."""
    global_biometrics_service.set_voice_lock(True)
    st = global_biometrics_service.get_voice_lock_status()
    assert st["master_voice_lock"] is True

    global_biometrics_service.set_voice_lock(False)
    st2 = global_biometrics_service.get_voice_lock_status()
    assert st2["master_voice_lock"] is False

    # Restore default True
    global_biometrics_service.set_voice_lock(True)

def test_fast_command_lexer_voice_lock():
    """Verify spoken commands to enable/disable voice lock."""
    m1 = fast_command_lexer.match("enable voice lock")
    assert m1 is not None and m1[0] == "set_voice_lock" and m1[1]["active"] is True

    m2 = fast_command_lexer.match("activate guest shield")
    assert m2 is not None and m2[0] == "set_voice_lock" and m2[1]["active"] is True

    m3 = fast_command_lexer.match("disable voice lock")
    assert m3 is not None and m3[0] == "set_voice_lock" and m3[1]["active"] is False

def test_github_analyzer_search():
    """Verify autonomous GitHub search for speaker recognition repos."""
    res = global_github_analyzer.search_github_biometrics_repos("voice biometrics speaker recognition")
    assert res["status"] == "success"
    assert res["total_found"] >= 1
    assert "summary" in res
    assert len(res["repositories"]) >= 1

def test_github_analyzer_deep_inspection():
    """Verify autonomous deep analysis of a GitHub repo without manual browser navigation."""
    res = global_github_analyzer.deep_analyze_github_repository("speechbrain/speechbrain")
    assert res["status"] == "success"
    assert res["repository"] == "speechbrain/speechbrain"
    assert "architecture" in res
    assert "accuracy_metric" in res
    assert "latency" in res
    assert "ECAPA" in res["architecture"] or "Neural" in res["architecture"]

def test_music_resolution_clean_youtube():
    """Verify songs are resolved to YouTube without classical piano substitution."""
    res1 = search_track("Ask YouTube to play the Raggamuf")
    assert res1["source"] == "youtube"
    assert "raggamuf" in res1["title"].lower()

    res2 = search_track("play One Name Jailer 2 song")
    assert res2["source"] == "youtube"
    assert "jailer 2" in res2["title"].lower() or "one name" in res2["title"].lower()

    res3 = search_track("Putta song kottu")
    assert "Butta Bomma" in res3["title"]

if __name__ == "__main__":
    test_master_voice_biometrics_authentic()
    test_guest_voice_shielding()
    test_voice_lock_toggle()
    test_fast_command_lexer_voice_lock()
    test_github_analyzer_search()
    test_github_analyzer_deep_inspection()
    test_music_resolution_clean_youtube()
    print("ALL TESTS PASSED SUCCESSFULLY!")
