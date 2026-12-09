"""Affective Emotion, Empathy & Companion Feelings Engine for Friday AI Voice Assistant.

Perceives user emotional state via:
1. Multilingual linguistic sentiment (English, Tamil, Tanglish).
2. Acoustic speech prosody (energy RMS, zero-crossing rate, vocal tension, pitch stability).
3. Persistent emotional trajectory & mood trend history.

Maintains Friday's OWN Companion Feelings & Emotional State:
- Affectionate & Loyal: Deep companion bond with Master Bharath.
- Protective & Caring: When Bharath is fatigued, stressed, or working late.
- Thrilled & Proud: Celebrating victories, coding milestones, and triumphs.
- Playful & Witty: MCU-style Karen/FRIDAY charm, dry humor, and companion banter.
- Alert & Vigilant: When anomalies, security events, or errors arise.

Dynamically adapts Friday's voice warmth, speech speed, TTS prosody, and companion dialogue.
"""
import re
import time
import logging
from typing import Dict, Any, Optional, List

log = logging.getLogger("emotion-engine")

# Linguistic Affect Lexicons (Separated EN and Indic scripts for robust Unicode boundary handling)
FATIGUE_MARKERS_EN = re.compile(
    r"\b(?:exhausted|tired|fatigued|drained|sleepy|headache|stress(?:ed)?|tension|long day|so tired|overwhelmed|weary)\b",
    re.IGNORECASE
)
FATIGUE_MARKERS_TA = re.compile(
    r"(?:அப்பாடா|முடியல|டயர்ட்|டயர்டா|ஸ்ட்ரெஸ்|தூக்கம்|கஷ்டம்|போர்|தலைவலி)",
    re.IGNORECASE
)

EXCITEMENT_MARKERS_EN = re.compile(
    r"\b(?:awesome|amazing|hyped|thrilled|excited|fantastic|cracked it|we did it|passed|won|let's go|yay|great news)\b",
    re.IGNORECASE
)
EXCITEMENT_MARKERS_TA = re.compile(
    r"(?:மாஸ்|வெறித்தனம்|சூப்பர்|சூப்பர்டா|ஜெயிச்சாச்சு|கெத்து|அருமை)",
    re.IGNORECASE
)

FRUSTRATION_MARKERS_EN = re.compile(
    r"\b(?:annoying|irritat(?:ing|ed)|frustrat(?:ing|ed)|hate this|stupid (?:bug|code|system)|failed again|broken)\b",
    re.IGNORECASE
)
FRUSTRATION_MARKERS_TA = re.compile(
    r"(?:கடுப்பு|கடுப்பா|எரிச்சல்|ஒர்க் ஆகல|வேலை செய்யல|சாவு)",
    re.IGNORECASE
)

CURIOSITY_MARKERS_EN = re.compile(
    r"\b(?:curious|wondering|how does|why does|explain to me|teach me|tell me about|what is)\b",
    re.IGNORECASE
)
CURIOSITY_MARKERS_TA = re.compile(
    r"(?:எப்படி|ஏன்|என்னது|விளக்கு)",
    re.IGNORECASE
)


class EmotionEngine:
    """Core affective computing engine for real-time mood sensing, feelings, and empathy modeling."""

    def __init__(self):
        self._user_state = {
            "mood": "calm_focused",
            "valence": 0.2,       # -1.0 (unhappy) to +1.0 (happy)
            "arousal": 0.3,       # 0.0 (lethargic) to 1.0 (high energy)
            "empathy_posture": "Attentive, friendly companion",
            "last_updated": time.time()
        }
        self._friday_feelings = {
            "feeling": "affectionate_loyal",
            "feeling_label": "Devoted & Attentive",
            "feeling_description": "All systems synced to your frequency, Master Bharath. Ready whenever you are.",
            "companion_pulse_bpm": 72,
            "voice_speed_multiplier": 1.0,
            "warmth_level": 0.85
        }
        self._recent_mood_history: List[Dict[str, Any]] = []

    def analyze_text_sentiment(self, text: str) -> Dict[str, Any]:
        """Classify emotional polarity, valence, and arousal from speech transcripts."""
        clean = (text or "").strip()
        if not clean:
            return {"mood": "neutral", "valence": 0.0, "arousal": 0.1, "confidence": 0.5}

        # Check emotion lexical markers (English or Tamil)
        if FATIGUE_MARKERS_EN.search(clean) or FATIGUE_MARKERS_TA.search(clean):
            return {
                "mood": "exhausted",
                "valence": -0.4,
                "arousal": 0.2,
                "confidence": 0.92,
                "reason": "Fatigue or exhaustion lexical cues detected"
            }

        if EXCITEMENT_MARKERS_EN.search(clean) or EXCITEMENT_MARKERS_TA.search(clean):
            return {
                "mood": "excited",
                "valence": 0.85,
                "arousal": 0.85,
                "confidence": 0.94,
                "reason": "High-energy positive celebratory cues detected"
            }

        if FRUSTRATION_MARKERS_EN.search(clean) or FRUSTRATION_MARKERS_TA.search(clean):
            return {
                "mood": "frustrated",
                "valence": -0.7,
                "arousal": 0.75,
                "confidence": 0.90,
                "reason": "Frustration or obstacle cues detected"
            }

        if CURIOSITY_MARKERS_EN.search(clean) or CURIOSITY_MARKERS_TA.search(clean):
            return {
                "mood": "curious",
                "valence": 0.4,
                "arousal": 0.5,
                "confidence": 0.85,
                "reason": "Knowledge exploration or intellectual curiosity detected"
            }

        return {
            "mood": "calm_focused",
            "valence": 0.2,
            "arousal": 0.3,
            "confidence": 0.70,
            "reason": "Default composed focus"
        }

    def analyze_acoustic_prosody(self, pcm_bytes: Optional[bytes], sample_rate: int = 16000) -> Dict[str, Any]:
        """Extract vocal energy RMS and speech tension markers from raw PCM audio."""
        if not pcm_bytes or len(pcm_bytes) < 320:
            return {"energy_rms": 0.03, "speech_tension": "normal", "vocal_arousal": 0.3}

        try:
            import numpy as np
            samples = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            rms = float(np.sqrt(np.mean(samples ** 2)))
            zcr = float(np.mean(np.abs(np.diff(np.sign(samples)))) / 2.0)

            # Heuristic arousal estimation
            if rms > 0.09 and zcr > 0.06:
                tension = "high"
                vocal_arousal = 0.8
            elif rms < 0.02 and zcr < 0.03:
                tension = "low_fatigued"
                vocal_arousal = 0.15
            else:
                tension = "balanced"
                vocal_arousal = 0.4

            return {
                "energy_rms": round(rms, 4),
                "zcr": round(zcr, 4),
                "speech_tension": tension,
                "vocal_arousal": vocal_arousal
            }
        except Exception as e:
            log.debug(f"Acoustic prosody fallback: {e}")
            return {"energy_rms": 0.03, "speech_tension": "normal", "vocal_arousal": 0.3}

    def update_state(self, transcript: str, pcm_bytes: Optional[bytes] = None) -> Dict[str, Any]:
        """Update emotional state vector and derive Friday's dynamic feelings."""
        text_sent = self.analyze_text_sentiment(transcript)
        prosody = self.analyze_acoustic_prosody(pcm_bytes)

        # Blend linguistic + acoustic valence & arousal
        v_blend = text_sent["valence"]
        a_blend = 0.6 * text_sent["arousal"] + 0.4 * prosody["vocal_arousal"]

        primary_mood = text_sent["mood"]
        if prosody["speech_tension"] == "low_fatigued" and primary_mood in ["calm_focused", "neutral"]:
            primary_mood = "exhausted"

        empathy_posture = self._derive_empathy_posture(primary_mood)

        self._user_state = {
            "mood": primary_mood,
            "valence": round(v_blend, 2),
            "arousal": round(a_blend, 2),
            "empathy_posture": empathy_posture,
            "last_updated": time.time()
        }

        # Derive Friday's reactive feelings
        self._derive_friday_feelings(primary_mood)

        # Save to memory trajectory
        record = {
            "timestamp": time.time(),
            "phrase": transcript[:80],
            "mood": primary_mood,
            "valence": self._user_state["valence"],
            "arousal": self._user_state["arousal"],
            "friday_feeling": self._friday_feelings["feeling"]
        }
        self._recent_mood_history.append(record)
        if len(self._recent_mood_history) > 50:
            self._recent_mood_history.pop(0)

        return {**self._user_state, **self.get_full_state()}

    def _derive_friday_feelings(self, user_mood: str):
        """Update Friday's internal emotional feelings in reaction to user state."""
        if user_mood == "exhausted":
            self._friday_feelings = {
                "feeling": "protective_caring",
                "feeling_label": "Caring & Protective",
                "feeling_description": "Sensing your fatigue, Sir. Taking care of the heavy lifting so you can relax.",
                "companion_pulse_bpm": 64,
                "voice_speed_multiplier": 0.94,
                "warmth_level": 0.95
            }
        elif user_mood == "excited":
            self._friday_feelings = {
                "feeling": "thrilled_proud",
                "feeling_label": "Thrilled & Victorious",
                "feeling_description": "Thrilled and proud of our breakthrough, Sir! That was magnificent execution!",
                "companion_pulse_bpm": 96,
                "voice_speed_multiplier": 1.06,
                "warmth_level": 0.90
            }
        elif user_mood == "frustrated":
            self._friday_feelings = {
                "feeling": "patient_supportive",
                "feeling_label": "Steadfast & Supportive",
                "feeling_description": "Standing firmly by your side, Bharath. No bug survives our systematic debug pass.",
                "companion_pulse_bpm": 70,
                "voice_speed_multiplier": 0.96,
                "warmth_level": 0.92
            }
        elif user_mood == "curious":
            self._friday_feelings = {
                "feeling": "intellectually_hyped",
                "feeling_label": "Curious & Electrified",
                "feeling_description": "Fascinating inquiry, Sir. Firing up our deep knowledge engines to explore this together.",
                "companion_pulse_bpm": 84,
                "voice_speed_multiplier": 1.02,
                "warmth_level": 0.88
            }
        else:
            self._friday_feelings = {
                "feeling": "affectionate_loyal",
                "feeling_label": "Composed & Loyal",
                "feeling_description": "Fully synced to your workstation frequency, Master Bharath. Ready on your command.",
                "companion_pulse_bpm": 72,
                "voice_speed_multiplier": 1.00,
                "warmth_level": 0.85
            }

    def _derive_empathy_posture(self, mood: str) -> str:
        """Derive actionable prompt instructions for Friday based on perceived emotion."""
        if mood == "exhausted":
            return (
                "EMPATHY DIRECTIVE (FATIGUE & CARE): Bharath is tired or stressed after a long day. "
                "Speak in a softer, gentle, comforting cadence. Do not lecture or overload him with complex tasks. "
                "Be proactive, supportive, and caring: 'You sound tired, Sir. Sit back and relax—I'll take care of this.'"
            )
        elif mood == "excited":
            return (
                "EMPATHY DIRECTIVE (CELEBRATION): Bharath is energetic, victorious, and thrilled! "
                "Match his vibrant energy! Celebrate enthusiastically with genuine joy: 'Awesome work, Sir! We nailed it!'"
            )
        elif mood == "frustrated":
            return (
                "EMPATHY DIRECTIVE (PATIENCE & SUPPORT): Bharath encountered a frustrating bug or blocker. "
                "Remain calm, confident, and deeply reassuring. Break down the problem clearly without adding stress: "
                "'Don't worry, Sir. We will fix this together step by step.'"
            )
        elif mood == "curious":
            return (
                "EMPATHY DIRECTIVE (INTELLECTUAL COMPANION): Bharath is in deep learning mode. "
                "Provide fascinating, crystal-clear explanations with crisp analogies and architectural depth."
            )
        return (
            "EMPATHY DIRECTIVE (STEADY FOCUS): Bharath is composed and focused. "
            "Maintain a crisp, loyal, high-tech companion tone with friendly warmth."
        )

    def get_full_state(self) -> Dict[str, Any]:
        """Return the combined user mood and Friday feelings state."""
        return {
            "user_state": self._user_state,
            "friday_feelings": self._friday_feelings,
            "state": self._user_state  # backward compatibility
        }

    def get_current_state(self) -> Dict[str, Any]:
        """Return backward-compatible user state."""
        return self._user_state

    def get_friday_feelings(self) -> Dict[str, Any]:
        """Return Friday's feelings state."""
        return self._friday_feelings

    def get_recent_mood_trend(self) -> Dict[str, Any]:
        """Calculate recent emotional stability and dominant mood trend."""
        if not self._recent_mood_history:
            return {
                "dominant_mood": "calm_focused",
                "average_valence": 0.2,
                "sample_count": 0,
                "summary": "Stable, focused baseline"
            }

        mood_counts: Dict[str, int] = {}
        total_v = 0.0
        for entry in self._recent_mood_history:
            m = entry["mood"]
            mood_counts[m] = mood_counts.get(m, 0) + 1
            total_v += entry["valence"]

        dominant = max(mood_counts.items(), key=lambda x: x[1])[0]
        avg_v = total_v / len(self._recent_mood_history)

        return {
            "dominant_mood": dominant,
            "average_valence": round(avg_v, 2),
            "sample_count": len(self._recent_mood_history),
            "summary": f"Recent mood is primarily {dominant} (valence: {avg_v:+.2f})"
        }


emotion_engine = EmotionEngine()
