import pytest
import numpy as np
from backend.acoustic_filter import AcousticFilter

def test_transient_cracker_rejection():
    filter_engine = AcousticFilter(sample_rate=16000)
    
    # 1. Simulate a severe impulse spike (e.g. Diwali firecracker or sharp clap)
    # High peak (near saturation), fast transient, low sustained rms -> extreme crest factor
    cracker = np.zeros(512, dtype=np.int16)
    cracker[15:20] = [32000, -29000, 22000, -18000, 11000]
    raw = cracker.tobytes()
    
    res = filter_engine.analyze_frame(raw)
    assert res["is_transient"] is True
    assert res["is_voice"] is False
    assert res["classification"] == "ACOUSTIC_TRANSIENT_IMPULSE"
    assert res["crest_factor"] > 7.2
    
    # Verify that evaluate_barge_in will NOT trigger on cracker
    for _ in range(5):
        assert filter_engine.evaluate_barge_in(raw)["barge_in"] is False

def test_sustained_human_voice_acceptance():
    filter_engine = AcousticFilter(sample_rate=16000)
    
    # 2. Simulate voiced vowel: fundamental frequency F0 = 125 Hz (typical male speech) + harmonics
    t = np.linspace(0, 512 / 16000, 512, endpoint=False)
    # Voiced harmonic structure
    signal = (
        np.sin(2 * np.pi * 125 * t) +
        0.5 * np.sin(2 * np.pi * 250 * t) +
        0.3 * np.sin(2 * np.pi * 375 * t)
    ) * 0.35 * 32767
    raw = signal.astype(np.int16).tobytes()
    
    res = filter_engine.analyze_frame(raw)
    assert res["is_transient"] is False
    assert res["is_voice"] is True
    assert res["classification"] == "VALID_HUMAN_VOICE"
    assert res["crest_factor"] < 5.5
    assert res["pitch_autocorr"] > 0.40
    
    # After consecutive speech frames, barge-in should trigger
    triggered = False
    for _ in range(3):
        if filter_engine.evaluate_barge_in(raw, required_consecutive_frames=3)["barge_in"]:
            triggered = True
            break
    assert triggered is True

def test_white_noise_rejection():
    filter_engine = AcousticFilter(sample_rate=16000)
    
    # Random white noise (e.g. fan hiss, distant traffic)
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 0.08, 512) * 32767
    raw = noise.astype(np.int16).tobytes()
    
    res = filter_engine.analyze_frame(raw)
    # White noise lacks harmonic pitch correlation
    assert res["is_voice"] is False
    assert res["classification"] in ("NON_HARMONIC_NOISE", "HIGH_FREQ_NOISE")
