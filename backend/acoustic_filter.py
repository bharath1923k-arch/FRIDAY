"""Anti-Transient Acoustic Filter & Vocal Harmonic Barge-In Engine for Friday AI.

Solves acoustic distraction issues where:
1. Impulsive physical transients (table tapping, keyboard clatter, door knocks, claps, Diwali firecrackers)
   falsely trigger voice activity detection (VAD) or cut off Friday's speech.
2. Background music playing in the room falsely prevents Friday from speaking or creates ghost transcripts.
3. Genuine human voice commands from Master Bharath reliably interrupt Friday's playback (0ms voice barge-in)
   and switch Friday to active listening.

Mathematical Principles:
1. Crest Factor = Peak / (RMS + epsilon).
   - Voiced speech: 2.2 to 5.5.
   - Physical table taps, clicks, claps, firecrackers: > 6.5 to 25.0+.
2. Rise-Time Dynamics (Attack / Onset):
   - Table taps & mechanical impacts rise to full peak within < 4ms (< 64 samples @ 16kHz).
   - Human speech vocal fold phonations build over 30ms - 100ms.
3. Pitch Harmonic Autocorrelation (R_xx):
   - Fundamental frequency of human voice is 80Hz - 360Hz (lags 44 to 200 samples @ 16kHz).
   - Voiced human speech has strong autocorrelation peak R_xx(tau) >= 0.30.
   - Non-vocal transients, room reverberation, and table knocks have R_xx(tau) < 0.22.
4. Spectral Flux & Zero-Crossing Rate (ZCR):
   - Mechanical clicks and taps have concentrated high-frequency bursts or delta decays.
"""
import numpy as np
from typing import Tuple, Dict, Any, Optional


class AcousticFilter:
    """Acoustic filter for separating genuine human voice commands from table tapping, transients, and music."""

    def __init__(self, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        # For 16kHz, human vocal range 75Hz - 380Hz corresponds to lags:
        self.lag_min = int(sample_rate / 380)  # ~42 samples
        self.lag_max = int(sample_rate / 75)   # ~213 samples
        self.consecutive_voice_frames = 0
        self.suppressed_transients_count = 0
        self.suppressed_taps_count = 0
        self.ambient_noise_floor = 0.015

    def analyze_frame(self, raw_pcm_bytes: bytes, min_rms: float = 0.030) -> Dict[str, Any]:
        """Analyze a PCM16 audio frame to determine if it is genuine human speech or transient/ambient noise."""
        if not raw_pcm_bytes or len(raw_pcm_bytes) < 64:
            return {
                "is_voice": False,
                "is_transient": False,
                "is_table_tap": False,
                "classification": "SILENCE",
                "rms": 0.0,
                "crest_factor": 0.0,
                "pitch_autocorr": 0.0,
                "pitch_hz": 0.0
            }

        try:
            samples_i16 = np.frombuffer(raw_pcm_bytes, dtype=np.int16)
            s = samples_i16.astype(np.float32) / 32768.0
        except Exception:
            return {
                "is_voice": False,
                "is_transient": False,
                "is_table_tap": False,
                "classification": "CORRUPT_BUFFER",
                "rms": 0.0,
                "crest_factor": 0.0,
                "pitch_autocorr": 0.0,
                "pitch_hz": 0.0
            }

        n = len(s)
        rms = float(np.sqrt(np.mean(s ** 2)))
        peak = float(np.max(np.abs(s)))
        crest_factor = float(peak / (rms + 1e-6))

        # Dynamic ambient noise floor tracking (exponential moving average on quiet frames)
        if rms < 0.025:
            self.ambient_noise_floor = 0.95 * self.ambient_noise_floor + 0.05 * rms

        # 1. Silence or ambient room floor
        effective_min_rms = max(min_rms, self.ambient_noise_floor * 1.5)
        if rms < effective_min_rms:
            return {
                "is_voice": False,
                "is_transient": False,
                "is_table_tap": False,
                "classification": "BELOW_THRESHOLD",
                "rms": rms,
                "crest_factor": crest_factor,
                "pitch_autocorr": 0.0,
                "pitch_hz": 0.0
            }

        # 2. Table Tapping, Keyboard Clicks & Mechanical Knock Detection
        # Table taps have sharp rise-time (< 4ms / 60 samples), high crest factor (> 6.2), and low decay persistence
        is_tap = False
        peak_idx = int(np.argmax(np.abs(s)))
        # Check rise-time: if peak occurs within 4ms from a quiet start
        if peak_idx < min(64, n // 4) and crest_factor > 6.0:
            is_tap = True
        elif crest_factor > 7.0:
            is_tap = True

        # 3. Pitch Autocorrelation in Human Speech Band (75Hz - 380Hz)
        corr = np.correlate(s, s, mode="full")[n - 1:]
        denom = float(corr[0]) + 1e-6
        norm_corr = corr / denom

        max_lag = min(self.lag_max, n - 1)
        if max_lag > self.lag_min:
            pitch_window = norm_corr[self.lag_min:max_lag]
            best_relative_lag = int(np.argmax(pitch_window))
            best_lag = self.lag_min + best_relative_lag
            max_pitch_corr = float(norm_corr[best_lag]) if len(pitch_window) > 0 else 0.0
            pitch_hz = float(self.sample_rate / best_lag) if best_lag > 0 else 0.0
        else:
            max_pitch_corr = 0.0
            pitch_hz = 0.0

        # Zero-Crossing Rate validation
        zcr = float(np.mean(np.abs(np.diff(np.sign(s)))) / 2.0)

        # 4. Explosive Acoustic Transients (Diwali firecrackers, claps, slams)
        if crest_factor > 8.5:
            self.suppressed_transients_count += 1
            return {
                "is_voice": False,
                "is_transient": True,
                "is_table_tap": False,
                "classification": "ACOUSTIC_TRANSIENT_IMPULSE",
                "reason": f"Extreme crest factor ({crest_factor:.2f} > 8.5) characteristic of explosion/clap",
                "rms": rms,
                "crest_factor": crest_factor,
                "pitch_autocorr": max_pitch_corr,
                "pitch_hz": 0.0,
                "zcr": zcr
            }

        # 5. Table tap confirmation: sharp impulse with no vocal harmonic periodicity
        if (is_tap or crest_factor > 6.5) and max_pitch_corr < 0.28:
            self.suppressed_taps_count += 1
            return {
                "is_voice": False,
                "is_transient": True,
                "is_table_tap": True,
                "classification": "TABLE_TAP_OR_MECHANICAL_CLICK",
                "reason": f"Impulsive percussive transient (Crest: {crest_factor:.2f}, Pitch Corr: {max_pitch_corr:.2f} < 0.28)",
                "rms": rms,
                "crest_factor": crest_factor,
                "pitch_autocorr": max_pitch_corr,
                "pitch_hz": 0.0,
                "zcr": zcr
            }

        # 6. Non-harmonic wideband noise check (fans, AC, outside traffic, hiss)
        if max_pitch_corr < 0.28:
            return {
                "is_voice": False,
                "is_transient": False,
                "is_table_tap": False,
                "classification": "NON_HARMONIC_NOISE",
                "reason": f"Lacks human speech pitch periodicity (autocorr: {max_pitch_corr:.2f} < 0.28)",
                "rms": rms,
                "crest_factor": crest_factor,
                "pitch_autocorr": max_pitch_corr,
                "pitch_hz": 0.0,
                "zcr": zcr
            }

        # 7. Excessively high zero-crossing indicates hiss or cymbal/shaker from music
        if zcr > 0.44:
            return {
                "is_voice": False,
                "is_transient": False,
                "is_table_tap": False,
                "classification": "HIGH_FREQ_NOISE_OR_MUSIC_CYMBAL",
                "reason": f"Excessive zero-crossing rate ({zcr:.2f})",
                "rms": rms,
                "crest_factor": crest_factor,
                "pitch_autocorr": max_pitch_corr,
                "pitch_hz": pitch_hz,
                "zcr": zcr
            }

        # 8. Genuine Human Speech Formant Pass!
        return {
            "is_voice": True,
            "is_transient": False,
            "is_table_tap": False,
            "classification": "VALID_HUMAN_VOICE",
            "rms": rms,
            "crest_factor": crest_factor,
            "pitch_autocorr": max_pitch_corr,
            "pitch_hz": round(pitch_hz, 1),
            "zcr": zcr
        }

    def evaluate_barge_in(
        self,
        raw_pcm_bytes: bytes,
        required_consecutive_frames: int = 2,
        master_pitch_check: bool = False
    ) -> Dict[str, Any]:
        """Stateful multi-frame barge-in evaluator.
        
        Returns barge_in=True ONLY when sustained, verified human speech is detected.
        Completely rejects table tapping, keyboard clicks, background music, or outside transients.
        """
        analysis = self.analyze_frame(raw_pcm_bytes)
        is_voice = analysis.get("is_voice", False)
        is_transient = analysis.get("is_transient", False)

        if is_voice:
            # Optional pitch check against Master Bharath vocal fundamental range (78Hz - 185Hz)
            p_hz = analysis.get("pitch_hz", 0.0)
            is_master_pitch = (75.0 <= p_hz <= 190.0) if p_hz > 0 else True

            self.consecutive_voice_frames += 1
            if self.consecutive_voice_frames >= required_consecutive_frames:
                self.consecutive_voice_frames = 0
                return {
                    "barge_in": True,
                    "is_voice": True,
                    "is_master_pitch": is_master_pitch,
                    "pitch_hz": p_hz,
                    "classification": "VOICE_BARGE_IN_TRIGGERED",
                    "analysis": analysis
                }
            return {
                "barge_in": False,
                "is_voice": True,
                "consecutive_frames": self.consecutive_voice_frames,
                "classification": "VOICE_ACCUMULATING",
                "analysis": analysis
            }
        else:
            if is_transient:
                # Table tap / explosion: immediately zero out counter so echo doesn't trigger barge
                self.consecutive_voice_frames = 0
            else:
                self.consecutive_voice_frames = max(0, self.consecutive_voice_frames - 1)

            return {
                "barge_in": False,
                "is_voice": False,
                "consecutive_frames": self.consecutive_voice_frames,
                "classification": analysis.get("classification", "IGNORED_NOISE"),
                "analysis": analysis
            }


# Global singleton
global_acoustic_filter = AcousticFilter()
