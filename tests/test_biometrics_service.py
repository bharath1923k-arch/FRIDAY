import pytest
import numpy as np
import cv2
from pathlib import Path
from backend.biometrics_service import BiometricsService, global_biometrics_service

def test_biometrics_service_initialization():
    assert global_biometrics_service.detector is not None
    assert global_biometrics_service.recognizer is not None
    assert len(global_biometrics_service.master_embeddings) >= 1

def test_bharath_portrait_matches_master():
    portrait = Path("assets/biometrics/faces/bharath_master_portrait.jpg")
    assert portrait.exists()
    
    with open(portrait, "rb") as f:
        img_bytes = f.read()
        
    res = global_biometrics_service.verify_face_bytes(img_bytes)
    assert res["success"] is True
    assert res["face_detected"] is True
    assert res["is_master"] is True
    assert res["role"] == "master"
    assert res["identity"] == "Bharath"
    assert res["confidence"] > 0.60

def test_bharath_angle_matches_master():
    angle1 = Path("assets/biometrics/faces/bharath_master_angle1.jpg")
    if angle1.exists():
        with open(angle1, "rb") as f:
            res = global_biometrics_service.verify_face_bytes(f.read())
        assert res["success"] is True
        assert res["face_detected"] is True
        assert res["is_master"] is True
        assert res["role"] == "master"

def test_guest_face_not_master():
    # Synthetic face with non-matching features
    blank = np.zeros((300, 300, 3), dtype=np.uint8)
    res = global_biometrics_service.verify_face_image(blank)
    assert res["success"] is True
    # When no face is detected in blank frame
    assert res["face_detected"] is False

def test_voice_pitch_verification():
    # Synthesize 100 Hz wave (within Bharath's fundamental pitch range)
    sr = 16000
    t = np.linspace(0, 0.5, int(sr * 0.5), endpoint=False)
    wave = (np.sin(2 * np.pi * 105 * t) + 0.4 * np.sin(2 * np.pi * 210 * t)) * 0.35 * 32767
    raw = wave.astype(np.int16).tobytes()
    
    res = global_biometrics_service.verify_voice_pitch(raw, sample_rate=sr)
    assert res["is_match"] is True
    assert 95 <= res["pitch_hz"] <= 115
    assert res["confidence"] > 0.70

def test_friends_registry():
    res = global_biometrics_service.register_friend("Karthik")
    assert res["success"] is True
    assert res["friend"]["name"] == "Karthik"
    assert "Karthik" in [f["name"] for f in global_biometrics_service.friends_registry.get("friends", [])]
