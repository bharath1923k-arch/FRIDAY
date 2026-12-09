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
VOICEPRINTS_DIR = PROJECT_ROOT / "assets" / "biometrics" / "voiceprints"
MASTER_VOICEPRINT_PATH = VOICEPRINTS_DIR / "bharath_master_voiceprint.json"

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
        self.master_voiceprint: Optional[Dict[str, Any]] = None
        self.master_voice_lock: bool = False  # Master-Only Voice Lock / Guest Shield (disabled until explicitly enabled)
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
        """Load OpenCV YuNet & SFace models, master voiceprints, and friends registry."""
        self._load_master_voiceprint()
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

    def _load_master_voiceprint(self):
        """Load Master Bharath's acoustic MFCC and pitch voiceprint."""
        try:
            if MASTER_VOICEPRINT_PATH.exists():
                with open(MASTER_VOICEPRINT_PATH, "r", encoding="utf-8") as f:
                    self.master_voiceprint = json.load(f)
                log.info("✅ Master Bharath voiceprint loaded: %s (Pitch: %.1fHz, Centroid: %.1fHz)",
                         self.master_voiceprint.get("speaker"),
                         self.master_voiceprint.get("pitch_median", 0.0),
                         self.master_voiceprint.get("centroid_median", 0.0))
            else:
                log.warning("Master voiceprint file not found at %s. Will enroll on first authentic sample.", MASTER_VOICEPRINT_PATH)
        except Exception as e:
            log.error("Failed to load master voiceprint: %s", e)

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

    @staticmethod
    def extract_acoustic_features(samples: np.ndarray, sr: int = 16000) -> Optional[Dict[str, Any]]:
        """Extract acoustic voice biometric features: 13-D normalized MFCCs, F0 pitch, and spectral centroid."""
        import scipy.fftpack

        if samples is None or len(samples) < 480:
            return None

        peak = float(np.max(np.abs(samples)))
        if peak > 0:
            norm_samples = samples / peak
        else:
            norm_samples = samples

        frame_len = 512
        hop_len = 256
        window = np.hamming(frame_len)
        n_fft = 512
        n_mels = 20
        num_ceps = 13

        # Construct Mel filterbank
        low_freq_mel = 0
        high_freq_mel = (2595 * np.log10(1 + (sr / 2) / 700))
        mel_points = np.linspace(low_freq_mel, high_freq_mel, n_mels + 2)
        hz_points = (700 * (10**(mel_points / 2595) - 1))
        bin_points = np.floor((n_fft + 1) * hz_points / sr).astype(int)

        fbank = np.zeros((n_mels, int(np.floor(n_fft / 2 + 1))))
        for m in range(1, n_mels + 1):
            f_m_minus = bin_points[m - 1]
            f_m = bin_points[m]
            f_m_plus = bin_points[m + 1]
            for k in range(f_m_minus, f_m):
                fbank[m - 1, k] = (k - bin_points[m - 1]) / max(1, (bin_points[m] - bin_points[m - 1]))
            for k in range(f_m, f_m_plus):
                fbank[m - 1, k] = (bin_points[m + 1] - k) / max(1, (bin_points[m + 1] - bin_points[m]))

        mfcc_frames = []
        centroids = []
        pitches = []
        autocorrs = []

        num_frames = 1 + int((len(norm_samples) - frame_len) / hop_len)
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)

        for i in range(num_frames):
            idx = i * hop_len
            frame = norm_samples[idx:idx + frame_len]
            if len(frame) < frame_len:
                break

            rms = float(np.sqrt(np.mean(frame ** 2)))
            if rms < 0.035:
                continue

            w_frame = frame * window
            mag = np.abs(np.fft.rfft(w_frame, n=n_fft))
            pow_frames = ((1.0 / n_fft) * (mag ** 2))
            filter_banks = np.dot(pow_frames, fbank.T)
            filter_banks = np.where(filter_banks <= 0, np.finfo(float).eps, filter_banks)
            filter_banks = 20 * np.log10(filter_banks)

            mfcc = scipy.fftpack.dct(filter_banks, type=2, axis=-1, norm="ortho")[:num_ceps]
            mfcc_frames.append(mfcc)

            denom = float(np.sum(mag))
            if denom > 1e-6:
                centroids.append(float(np.sum(freqs * mag) / denom))

            corr = np.correlate(frame, frame, mode="full")[frame_len - 1:]
            denom_corr = float(corr[0]) + 1e-6
            norm_corr = corr / denom_corr
            lag_min = int(sr / 300)
            lag_max = int(sr / 70)
            if lag_max < len(norm_corr):
                window_corr = norm_corr[lag_min:lag_max]
                if len(window_corr) > 0:
                    best_rel = int(np.argmax(window_corr))
                    peak_corr = float(window_corr[best_rel])
                    if peak_corr >= 0.32:
                        f0 = float(sr / (lag_min + best_rel))
                        pitches.append(f0)
                        autocorrs.append(peak_corr)

        if not mfcc_frames:
            return None

        arr = np.array(mfcc_frames)
        mean_mfcc = np.mean(arr, axis=0)
        norm = float(np.linalg.norm(mean_mfcc))
        norm_mfcc = (mean_mfcc / norm).tolist() if norm > 0 else mean_mfcc.tolist()

        return {
            "voiced_frames_count": len(mfcc_frames),
            "pitch_median": float(np.median(pitches)) if pitches else BHARATH_PITCH_MEDIAN,
            "centroid_median": float(np.median(centroids)) if centroids else 888.8,
            "mfcc_norm": norm_mfcc,
            "avg_autocorr": float(np.mean(autocorrs)) if autocorrs else 0.5
        }

    def enroll_master_voice(self, audio_data: Any, sr: int = 16000) -> Dict[str, Any]:
        """Enroll Master Bharath's authentic vocal profile and persist to disk."""
        import time
        import wave
        if isinstance(audio_data, (str, Path)):
            with wave.open(str(audio_data), "rb") as w:
                raw_bytes = w.readframes(w.getnframes())
                sr = w.getframerate()
            samples = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        elif isinstance(audio_data, bytes):
            if audio_data.startswith(b"RIFF"):
                import io
                with wave.open(io.BytesIO(audio_data), "rb") as w:
                    raw_bytes = w.readframes(w.getnframes())
                    sr = w.getframerate()
                samples = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            else:
                samples = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            samples = np.asarray(audio_data, dtype=np.float32)

        feat = self.extract_acoustic_features(samples, sr=sr)
        if not feat:
            return {"success": False, "error": "Insufficient voiced audio frames for enrollment"}

        profile = {
            "speaker": "Bharath",
            "role": "master",
            "enrolled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "sample_rate": sr,
            "voiced_frames_count": feat["voiced_frames_count"],
            "pitch_median": feat["pitch_median"],
            "centroid_median": feat["centroid_median"],
            "mfcc_norm": feat["mfcc_norm"],
            "avg_autocorr": feat.get("avg_autocorr", 0.5)
        }

        VOICEPRINTS_DIR.mkdir(parents=True, exist_ok=True)
        with open(MASTER_VOICEPRINT_PATH, "w", encoding="utf-8") as f:
            json.dump(profile, f, indent=2)

        self.master_voiceprint = profile
        log.info("Enrolled Master Bharath voice profile successfully (%d voiced frames)", feat["voiced_frames_count"])
        return {"success": True, "profile": profile}

    def verify_voice_speaker(self, raw_pcm_bytes: bytes, sample_rate: int = 16000) -> Dict[str, Any]:
        """Acoustic voice biometric verification against Master Bharath's vocal model.
        
        Extracts multi-feature acoustic vectors:
        - 13-D normalized Mel-Frequency Cepstral Coefficients (MFCCs)
        - Fundamental frequency (F0 pitch)
        - Spectral Centroid
        Calculates weighted composite similarity score and discriminates Master from Guest.
        """
        import time
        if not raw_pcm_bytes or len(raw_pcm_bytes) < 320:
            return {
                "is_master": True,
                "role": "master",
                "identity": "Bharath",
                "confidence": 0.85,
                "pitch_hz": BHARATH_PITCH_MEDIAN,
                "reason": "Insufficient audio duration for biometrics - defaulting to master"
            }

        try:
            # Handle WAV header if present
            if raw_pcm_bytes.startswith(b"RIFF"):
                import io
                import wave
                with wave.open(io.BytesIO(raw_pcm_bytes), "rb") as w:
                    sample_rate = w.getframerate()
                    raw_pcm_bytes = w.readframes(w.getnframes())

            samples_i16 = np.frombuffer(raw_pcm_bytes, dtype=np.int16)
            samples = samples_i16.astype(np.float32) / 32768.0

            feat = self.extract_acoustic_features(samples, sr=sample_rate)
            if not feat:
                return {
                    "is_master": True,
                    "role": "master",
                    "identity": "Bharath",
                    "confidence": 0.75,
                    "pitch_hz": BHARATH_PITCH_MEDIAN,
                    "reason": "Unvoiced or whispered speech"
                }

            # Check if master voiceprint is enrolled
            if not self.master_voiceprint:
                self._load_master_voiceprint()

            if not self.master_voiceprint:
                # Default baseline pitch fallback if no enrollment template exists
                test_pitch = feat["pitch_median"]
                is_master = (BHARATH_PITCH_MIN <= test_pitch <= BHARATH_PITCH_MAX)
                confidence = max(0.5, min(0.95, 1.0 - abs(test_pitch - BHARATH_PITCH_MEDIAN) / 80.0))
                return {
                    "is_master": is_master,
                    "role": "master" if is_master else "guest",
                    "identity": "Bharath" if is_master else "Guest / Roommate",
                    "confidence": round(confidence, 3),
                    "pitch_hz": round(test_pitch, 1)
                }

            # Multi-Feature Composite Scoring against Enrolled Master Bharath Voiceprint
            ref_mfcc = np.array(self.master_voiceprint.get("mfcc_norm", []))
            test_mfcc = np.array(feat["mfcc_norm"])
            ref_pitch = float(self.master_voiceprint.get("pitch_median", 122.1))
            ref_centroid = float(self.master_voiceprint.get("centroid_median", 888.8))

            test_pitch = float(feat["pitch_median"])
            test_centroid = float(feat["centroid_median"])

            # 1. MFCC Cosine Similarity (Weight: 0.60)
            if len(ref_mfcc) > 0 and len(test_mfcc) > 0 and len(ref_mfcc) == len(test_mfcc):
                cosine_sim = float(np.dot(ref_mfcc, test_mfcc))
                mfcc_sim = max(0.0, min(1.0, (cosine_sim + 1.0) / 2.0 if cosine_sim < 0 else cosine_sim))
            else:
                mfcc_sim = 0.85

            # 2. Pitch Delta Similarity (Weight: 0.25)
            pitch_delta = abs(test_pitch - ref_pitch)
            pitch_sim = max(0.0, min(1.0, 1.0 - (pitch_delta / 60.0)))

            # 3. Spectral Centroid Similarity (Weight: 0.15)
            centroid_delta = abs(test_centroid - ref_centroid)
            centroid_sim = max(0.0, min(1.0, 1.0 - (centroid_delta / 600.0)))

            composite_score = (0.60 * mfcc_sim) + (0.25 * pitch_sim) + (0.15 * centroid_sim)

            # Verification Threshold: >= 0.70 is Master Bharath
            is_master = bool(composite_score >= 0.70)
            speaker_role = "master" if is_master else "guest"
            speaker_id = "Bharath" if is_master else "Guest / Roommate"

            self.last_voice_ts = time.time()
            self.current_identity["voice_verified"] = is_master
            if not self.current_identity.get("face_verified"):
                self.current_identity["role"] = speaker_role
                self.current_identity["identity"] = speaker_id
                self.current_identity["is_master"] = is_master
                self.current_identity["confidence"] = round(composite_score, 3)

            return {
                "is_master": is_master,
                "role": speaker_role,
                "identity": speaker_id,
                "confidence": round(composite_score, 3),
                "mfcc_similarity": round(mfcc_sim, 3),
                "pitch_hz": round(test_pitch, 1),
                "spectral_centroid": round(test_centroid, 1),
                "voiced_frames_count": feat["voiced_frames_count"],
                "master_voice_lock": self.master_voice_lock,
                "execution_permitted": is_master or not self.master_voice_lock
            }
        except Exception as e:
            log.warning("Voice biometric processing error: %s", e)
            return {
                "is_master": True,
                "role": "master",
                "identity": "Bharath",
                "confidence": 0.75,
                "error": str(e)
            }

    def verify_voice_pitch(self, raw_pcm_bytes: bytes, sample_rate: int = 16000) -> Dict[str, Any]:
        """Acoustic voice pitch and fundamental frequency verification."""
        res = self.verify_voice_speaker(raw_pcm_bytes, sample_rate)
        res["is_match"] = res.get("is_master", False)
        return res

    def set_voice_lock(self, active: bool) -> bool:
        """Enable or disable the Master-Only Voice Lock (Guest Shield)."""
        self.master_voice_lock = bool(active)
        log.info("Master-Only Voice Lock set to: %s", self.master_voice_lock)
        return self.master_voice_lock

    def get_voice_lock_status(self) -> Dict[str, Any]:
        """Get the current Master-Only Voice Lock & Biometric security status."""
        return {
            "master_voice_lock": self.master_voice_lock,
            "master_enrolled": bool(self.master_voiceprint is not None),
            "enrolled_speaker": self.master_voiceprint.get("speaker") if self.master_voiceprint else None,
            "current_identity": self.current_identity
        }

    def is_execution_permitted(self, is_master: bool, action_type: str = "general") -> bool:
        """Enforce Master-Only execution guard when voice lock is enabled."""
        if not self.master_voice_lock:
            return True
        # If voice lock is on, system modifications, power actions, app closures and shell commands are strictly Master-Only
        sensitive_actions = {
            "shutdown", "restart", "sleep", "hibernate", "lock", "close_app",
            "system_typing", "file_delete", "settings", "admin"
        }
        if any(sa in action_type.lower() for sa in sensitive_actions):
            return is_master
        # General browsing, music, search, and informational tools are always accessible
        return True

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
            "master_voice_enrolled": bool(self.master_voiceprint is not None),
            "master_voice_lock": self.master_voice_lock,
            "current_identity": self.current_identity,
            "registered_friends_count": len(self.friends_registry.get("friends", []))
        }


# Global singleton
global_biometrics_service = BiometricsService()
