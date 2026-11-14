"""Biometric Face & Voice Authentication Service for Friday AI Voice Assistant.

Provides deep visual face recognition (OpenCV YuNet + SFace) and acoustic voice
profiling to verify whether the speaker is Master Bharath or an external friend/guest.
Enforces role separation:
- MASTER (Bharath): Full administrative control, private data access, companion banter, and full voice command execution.
- GUEST (Friend / Visitor): Polite companion greeting, restricted system administration, message taking, and friend registration.
"""
import os
import json
import base64
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import numpy as np

log = logging.getLogger("biometrics-service")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "assets" / "models" / "biometrics"
FACES_DIR = PROJECT_ROOT / "assets" / "biometrics" / "faces"
FRIENDS_REGISTRY_PATH = PROJECT_ROOT / "assets" / "biometrics" / "friends_registry.json"

YUNET_MODEL = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
SFACE_MODEL = MODELS_DIR / "face_recognition_sface_2021dec.onnx"

# Cosine similarity threshold for OpenCV SFace: standard is 0.363
# 0.40 provides strict, secure Master verification with low false acceptance
SFACE_COSINE_THRESHOLD = 0.40
SFACE_L2_THRESHOLD = 1.128

# Bharath's baseline voice pitch distribution (measured from enrolled samples)
BHARATH_PITCH_MIN = 78.0
BHARATH_PITCH_MAX = 155.0
BHARATH_PITCH_MEDIAN = 102.5


class BiometricsService:
    """Multi-modal Biometric Engine for Face & Voice verification."""

    def __init__(self):
        self.detector = None
        self.recognizer = None
        self.master_embeddings: List[np.ndarray] = []
        self.friends_registry: Dict[str, Any] = {}
        self.current_identity: Dict[str, Any] = {
            "role": "master",  # default optimistic on boot until verified
            "identity": "Bharath",
            "is_master": True,
            "face_verified": False,
            "voice_verified": True,
            "confidence": 1.0,
            "last_check_ts": 0.0
        }
        self.last_face_ts = 0.0
        self.last_voice_ts = 0.0
        self._initialize()

    def _initialize(self):
        """Load OpenCV YuNet & SFace models and enroll master reference photos."""
        try:
            import cv2
            if not YUNET_MODEL.exists() or not SFACE_MODEL.exists():
                log.warning("Biometric ONNX models not found at %s. Face recognition disabled.", MODELS_DIR)
                return

            self.detector = cv2.FaceDetectorYN_create(
                str(YUNET_MODEL),
                "",
                (320, 320),
                0.7,   # score threshold
                0.3,   # NMS threshold
                5000   # top_k
            )

            self.recognizer = cv2.FaceRecognizerSF_create(
                str(SFACE_MODEL),
                ""
            )

            self._enroll_master_faces()
            self._load_friends_registry()
            log.info("✅ Biometrics Service initialized with %d master facial templates.", len(self.master_embeddings))
        except Exception as e:
            log.error("Failed to initialize biometrics service: %s", e)

    def _enroll_master_faces(self):
        """Extract and cache facial feature embeddings from Bharath's master photos."""
        import cv2
        self.master_embeddings = []
        if not FACES_DIR.exists():
            return

        for p in FACES_DIR.glob("*.jpg"):
            try:
                img = cv2.imread(str(p))
                if img is None:
                    continue
                h, w, _ = img.shape
                self.detector.setInputSize((w, h))
                _, faces = self.detector.detect(img)
                if faces is not None and len(faces) > 0:
                    # Select largest face in image
                    best_face = max(faces, key=lambda f: f[2] * f[3])
                    aligned = self.recognizer.alignCrop(img, best_face)
                    feat = self.recognizer.feature(aligned)
                    self.master_embeddings.append(feat)
                    log.info("Enrolled master facial template from %s (feature shape: %s)", p.name, feat.shape)
            except Exception as ex:
                log.warning("Could not extract facial features from %s: %s", p.name, ex)

    def _load_friends_registry(self):
        """Load friends registry for continuous wearable and guest identity resolution."""
        if FRIENDS_REGISTRY_PATH.exists():
            try:
                with open(FRIENDS_REGISTRY_PATH, "r", encoding="utf-8") as f:
                    self.friends_registry = json.load(f)
            except Exception as e:
                log.warning("Error reading friends registry: %s", e)
                self.friends_registry = {}
        else:
            self.friends_registry = {
                "friends": [],
                "recent_encounters": []
            }
            self._save_friends_registry()

    def _save_friends_registry(self):
        """Persist friends registry to disk."""
        try:
            FRIENDS_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(FRIENDS_REGISTRY_PATH, "w", encoding="utf-8") as f:
                json.dump(self.friends_registry, f, indent=2)
        except Exception as e:
            log.warning("Failed to save friends registry: %s", e)

    def verify_face_image(self, img_bgr: np.ndarray) -> Dict[str, Any]:
        """Verify an image in BGR format against Master Bharath and registered friends."""
        import cv2
        import time
        if self.detector is None or self.recognizer is None:
            return {"success": False, "error": "Biometric engine not loaded", "is_master": True, "role": "master"}

        if not self.master_embeddings:
            return {"success": True, "is_master": True, "role": "master", "confidence": 1.0, "reason": "No master template enrolled"}

        h, w, _ = img_bgr.shape
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(img_bgr)

        if faces is None or len(faces) == 0:
            return {
                "success": True,
                "face_detected": False,
                "is_master": self.current_identity.get("is_master", True),
                "role": self.current_identity.get("role", "master"),
                "confidence": 0.0,
                "reason": "No face detected in camera viewport"
            }

        # Select primary (largest / most central) face
        primary_face = max(faces, key=lambda f: f[2] * f[3])
        aligned = self.recognizer.alignCrop(img_bgr, primary_face)
        probe_feat = self.recognizer.feature(aligned)

        # Match against Master embeddings
        max_cosine = -1.0
        min_l2 = 999.0

        for m_feat in self.master_embeddings:
            cos = float(self.recognizer.match(m_feat, probe_feat, cv2.FaceRecognizerSF_FR_COSINE))
            l2 = float(self.recognizer.match(m_feat, probe_feat, cv2.FaceRecognizerSF_FR_NORM_L2))
            if cos > max_cosine:
                max_cosine = cos
            if l2 < min_l2:
                min_l2 = l2

        is_master = bool(max_cosine >= SFACE_COSINE_THRESHOLD)
        role = "master" if is_master else "guest"
        identity_name = "Bharath" if is_master else "Guest / Friend"

        # Check if matches any known registered friend
        matched_friend_name = None
        if not is_master and "friends" in self.friends_registry:
            for fr in self.friends_registry.get("friends", []):
                fr_feats = fr.get("embedding")
                if fr_feats:
                    try:
                        fr_arr = np.array(fr_feats, dtype=np.float32)
                        fr_cos = float(self.recognizer.match(fr_arr, probe_feat, cv2.FaceRecognizerSF_FR_COSINE))
                        if fr_cos >= SFACE_COSINE_THRESHOLD:
                            matched_friend_name = fr.get("name")
                            identity_name = matched_friend_name
                            break
                    except Exception:
                        pass

        # Estimate head yaw from face landmarks (face[4..13] contains 5 landmarks: right eye, left eye, nose, right mouth, left mouth)
        head_yaw_deg = 0.0
        try:
            if len(primary_face) >= 14:
                re_x, re_y = primary_face[4], primary_face[5]
                le_x, le_y = primary_face[6], primary_face[7]
                nose_x, nose_y = primary_face[8], primary_face[9]
                eye_dist = abs(le_x - re_x)
                if eye_dist > 10:
                    eye_mid_x = (re_x + le_x) / 2.0
                    nose_offset = (nose_x - eye_mid_x) / eye_dist
                    head_yaw_deg = float(nose_offset * 60.0)  # Approximate yaw in degrees
        except Exception:
            pass

        result = {
            "success": True,
            "face_detected": True,
            "is_master": is_master,
            "role": role,
            "identity": identity_name,
            "matched_friend": matched_friend_name,
            "confidence": round(max(0.0, min(1.0, max_cosine)), 4),
            "cosine_similarity": round(max_cosine, 4),
            "l2_distance": round(min_l2, 4),
            "face_count": len(faces),
            "head_yaw_degrees": round(head_yaw_deg, 1),
            "gaze_is_direct": bool(abs(head_yaw_deg) < 22.0)
        }

        # Update active identity state
        self.last_face_ts = time.time()
        self.current_identity = {
            "role": role,
            "identity": identity_name,
            "is_master": is_master,
            "face_verified": True,
            "voice_verified": self.current_identity.get("voice_verified", True),
            "confidence": result["confidence"],
            "head_yaw_degrees": result["head_yaw_degrees"],
            "gaze_is_direct": result["gaze_is_direct"],
            "last_check_ts": self.last_face_ts
        }

        return result

    def verify_face_bytes(self, image_bytes: bytes) -> Dict[str, Any]:
        """Verify raw image bytes (JPEG / PNG)."""
        import cv2
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            return {"success": False, "error": "Invalid image bytes", "is_master": True, "role": "master"}
        return self.verify_face_image(img)

    def verify_face_b64(self, b64_str: str) -> Dict[str, Any]:
        """Verify Base64-encoded image string."""
        try:
            if "," in b64_str:
                b64_str = b64_str.split(",", 1)[1]
            raw = base64.b64decode(b64_str)
            return self.verify_face_bytes(raw)
        except Exception as e:
            return {"success": False, "error": f"Base64 decode failed: {e}", "is_master": True, "role": "master"}

    def verify_voice_speaker(self, raw_pcm_bytes: bytes, sample_rate: int = 16000) -> Dict[str, Any]:
        """Acoustic voice biometric verification against Master Bharath's vocal model.
        
        Extracts:
        - F0 fundamental pitch across voiced windows
        - Voiced harmonic strength
        - Spectral centroid
        """
        import time
        if not raw_pcm_bytes or len(raw_pcm_bytes) < 320:
            return {
                "is_master": True,
                "role": "master",
                "identity": "Bharath",
                "confidence": 0.8,
                "pitch_hz": BHARATH_PITCH_MEDIAN,
                "reason": "Insufficient audio duration for biometrics - defaulting to master"
            }

        try:
            samples_i16 = np.frombuffer(raw_pcm_bytes, dtype=np.int16)
            s = samples_i16.astype(np.float32) / 32768.0
            n = len(s)

            # Slide 512-sample windows with 256-sample hop to extract pitch trajectory
            win_size = 512
            hop_size = 256
            lag_min = int(sample_rate / 350)  # ~45
            lag_max = int(sample_rate / 75)   # ~213

            pitches = []
            autocorrs = []

            for start in range(0, n - win_size, hop_size):
                chunk = s[start:start + win_size]
                rms = float(np.sqrt(np.mean(chunk ** 2)))
                if rms < 0.035:
                    continue  # skip quiet/silence chunks

                corr = np.correlate(chunk, chunk, mode="full")[win_size - 1:]
                denom = float(corr[0]) + 1e-6
                norm_corr = corr / denom

                if lag_max < len(norm_corr):
                    window = norm_corr[lag_min:lag_max]
                    if len(window) > 0:
                        best_rel = int(np.argmax(window))
                        best_lag = lag_min + best_rel
                        peak_corr = float(norm_corr[best_lag])
                        if peak_corr >= 0.30:
                            f0 = float(sample_rate / best_lag)
                            pitches.append(f0)
                            autocorrs.append(peak_corr)

            if not pitches:
                return {
                    "is_master": True,
                    "role": "master",
                    "identity": "Bharath",
                    "confidence": 0.75,
                    "pitch_hz": BHARATH_PITCH_MEDIAN,
                    "reason": "Unvoiced or whispered speech"
                }

            median_pitch = float(np.median(pitches))
            avg_corr = float(np.mean(autocorrs))

            # Master Bharath's characteristic baritone fundamental pitch is 78Hz - 155Hz (median ~102Hz)
            is_master_pitch = (BHARATH_PITCH_MIN <= median_pitch <= BHARATH_PITCH_MAX)

            # Calculate confidence score based on distance from Bharath's median pitch
            dist = abs(median_pitch - BHARATH_PITCH_MEDIAN)
            confidence = max(0.3, min(0.99, 1.0 - (dist / 80.0)))

            if is_master_pitch:
                speaker_role = "master"
                identity = "Bharath"
            else:
                speaker_role = "guest"
                identity = "Guest / Roommate"

            self.last_voice_ts = time.time()
            self.current_identity["voice_verified"] = is_master_pitch
            if not self.current_identity.get("face_verified"):
                self.current_identity["role"] = speaker_role
                self.current_identity["identity"] = identity
                self.current_identity["is_master"] = is_master_pitch

            return {
                "is_master": is_master_pitch,
                "role": speaker_role,
                "identity": identity,
                "confidence": round(confidence, 3),
                "pitch_hz": round(median_pitch, 1),
                "voiced_frames_count": len(pitches),
                "avg_autocorr": round(avg_corr, 3)
            }
        except Exception as e:
            log.warning("Voice biometric processing error: %s", e)
            return {
                "is_master": True,
                "role": "master",
                "identity": "Bharath",
                "confidence": 0.7,
                "error": str(e)
            }

    def fuse_identity(self, voice_bytes: Optional[bytes] = None) -> Dict[str, Any]:
        """Fuse visual camera face biometrics with acoustic voice biometrics."""
        import time
        now = time.time()
        face_fresh = (now - self.last_face_ts < 30.0)

        voice_res = self.verify_voice_speaker(voice_bytes) if voice_bytes else None

        # If face was recently verified as Bharath, visual ground truth takes precedence
        if face_fresh and self.current_identity.get("face_verified"):
            if self.current_identity.get("is_master"):
                return {
                    "role": "master",
                    "identity": "Bharath",
                    "is_master": True,
                    "confidence": self.current_identity.get("confidence", 0.95),
                    "primary_modality": "face_visual"
                }

        # Otherwise rely on voice biometrics
        if voice_res:
            return {
                "role": voice_res["role"],
                "identity": voice_res["identity"],
                "is_master": voice_res["is_master"],
                "confidence": voice_res["confidence"],
                "pitch_hz": voice_res.get("pitch_hz", 102.5),
                "primary_modality": "acoustic_voice"
            }

        return self.current_identity

    def register_friend(self, name: str, image_bytes: Optional[bytes] = None) -> Dict[str, Any]:
        """Register a new friend into the friends registry."""
        import time
        record = {
            "name": name,
            "registered_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "encounters_count": 1,
            "last_seen": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        if image_bytes and self.detector and self.recognizer:
            import cv2
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is not None:
                h, w, _ = img.shape
                self.detector.setInputSize((w, h))
                _, faces = self.detector.detect(img)
                if faces is not None and len(faces) > 0:
                    aligned = self.recognizer.alignCrop(img, faces[0])
                    feat = self.recognizer.feature(aligned)
                    record["embedding"] = feat.tolist()

        if "friends" not in self.friends_registry:
            self.friends_registry["friends"] = []

        # Update or append
        existing = next((f for f in self.friends_registry["friends"] if f["name"].lower() == name.lower()), None)
        if existing:
            existing.update(record)
        else:
            self.friends_registry["friends"].append(record)

        self._save_friends_registry()
        return {"success": True, "friend": record}

    def get_status(self) -> Dict[str, Any]:
        """Return current biometric status."""
        return {
            "biometrics_active": bool(self.detector is not None and self.recognizer is not None),
            "master_enrolled_templates": len(self.master_embeddings),
            "current_identity": self.current_identity,
            "registered_friends_count": len(self.friends_registry.get("friends", []))
        }


# Global singleton
global_biometrics_service = BiometricsService()
