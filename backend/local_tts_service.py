"""Local Multi-Lingual Neural Text-to-Speech (TTS) Engine for Friday AI Voice Assistant.

Supports:
  - English: Edge Neural (en-US-AriaNeural) + Hugging Face Kokoro-82M ONNX (af_aoede/af_bella)
  - Tamil: Edge Neural (ta-IN-PallaviNeural / ta-IN-ValluvarNeural)
  - Hindi: Edge Neural (hi-IN-SwaraNeural / hi-IN-MadhurNeural)
"""
import os
import io
import time
import logging
import asyncio
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
import numpy as np
import soundfile as sf

log = logging.getLogger("local-tts-service")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
KOKORO_DIR = PROJECT_ROOT / "assets" / "models" / "kokoro"
MODEL_PATH = KOKORO_DIR / "kokoro-v0_19.onnx"
VOICES_PATH = KOKORO_DIR / "voices-v1.0.bin"

DEFAULT_VOICE = os.getenv("KOKORO_DEFAULT_VOICE", "af_aoede")
DEFAULT_SPEED = float(os.getenv("KOKORO_DEFAULT_SPEED", "1.0"))


class LocalTTSEngine:
    _instance: Optional["LocalTTSEngine"] = None

    def __init__(self):
        self._kokoro = None
        self._available_voices: List[str] = []
        self._initialized = False

    @classmethod
    def get_instance(cls) -> "LocalTTSEngine":
        if cls._instance is None:
            cls._instance = LocalTTSEngine()
        return cls._instance

    def initialize(self) -> bool:
        if self._initialized:
            return True

        if not MODEL_PATH.exists() or not VOICES_PATH.exists():
            log.warning("Kokoro model files not found at %s. Neural TTS disabled.", KOKORO_DIR)
            return False

        try:
            from kokoro_onnx import Kokoro
            log.info("Loading Kokoro-82M ONNX model from %s...", MODEL_PATH)
            t0 = time.time()
            self._kokoro = Kokoro(str(MODEL_PATH), str(VOICES_PATH))
            self._available_voices = self._kokoro.get_voices()
            self._initialized = True
            log.info("Kokoro-82M Neural TTS initialized successfully in %.2fs with %d voices.", time.time() - t0, len(self._available_voices))
            return True
        except Exception as e:
            log.error("Failed to initialize Kokoro Neural TTS: %s", e)
            return False

    def is_available(self) -> bool:
        return self._initialized or (MODEL_PATH.exists() and VOICES_PATH.exists())

    def get_voices(self) -> List[str]:
        if not self._initialized:
            self.initialize()
        return self._available_voices or [DEFAULT_VOICE]

    def synthesize_to_wav_bytes(
        self,
        text: str,
        voice: Optional[str] = None,
        speed: Optional[float] = None,
        lang: str = "en-us"
    ) -> Optional[bytes]:
        """Synthesize text into WAV audio bytes at 24kHz using Kokoro-82M."""
        if not self._initialized and not self.initialize():
            return None

        clean_text = (text or "").strip()
        if not clean_text:
            return None

        chosen_voice = voice or DEFAULT_VOICE
        if chosen_voice not in self._available_voices:
            chosen_voice = "af_bella" if "af_bella" in self._available_voices else (self._available_voices[0] if self._available_voices else "af_heart")

        actual_speed = speed if speed is not None else DEFAULT_SPEED

        try:
            samples, sample_rate = self._kokoro.create(
                clean_text,
                voice=chosen_voice,
                speed=actual_speed,
                lang=lang
            )
            buffer = io.BytesIO()
            sf.write(buffer, samples, sample_rate, format="WAV", subtype="PCM_16")
            buffer.seek(0)
            return buffer.read()
        except Exception as e:
            log.error("Kokoro speech synthesis error: %s", e)
            return None

    def synthesize_to_pcm16_bytes(
        self,
        text: str,
        voice: Optional[str] = None,
        speed: Optional[float] = None,
        lang: str = "en-us"
    ) -> Optional[bytes]:
        """Synthesize text into raw PCM16 audio bytes at native 24kHz for direct WebSocket streaming."""
        clean_text = (text or "").strip()
        if not clean_text:
            return None

        # 1. Tamil script detection -> Studio Edge Neural ta-IN-PallaviNeural (Female, studio quality)
        if any('\u0b80' <= c <= '\u0bff' for c in clean_text):
            tamil_pcm = _synthesize_edge_tts_sync(clean_text, "ta-IN-PallaviNeural")
            if tamil_pcm:
                return tamil_pcm

        # 2. Hindi script detection -> Studio Edge Neural hi-IN-SwaraNeural
        if any('\u0900' <= c <= '\u097f' for c in clean_text):
            hindi_pcm = _synthesize_edge_tts_sync(clean_text, "hi-IN-SwaraNeural")
            if hindi_pcm:
                return hindi_pcm

        # 3. English: Try local Kokoro-82M ONNX first
        if self._initialized or self.initialize():
            chosen_voice = voice or DEFAULT_VOICE
            if chosen_voice not in self._available_voices:
                chosen_voice = "af_bella" if "af_bella" in self._available_voices else (self._available_voices[0] if self._available_voices else "af_heart")

            actual_speed = speed if speed is not None else DEFAULT_SPEED

            try:
                samples, sample_rate = self._kokoro.create(
                    clean_text,
                    voice=chosen_voice,
                    speed=actual_speed,
                    lang=lang
                )
                i16 = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
                return i16.tobytes()
            except Exception as e:
                log.warning("Kokoro PCM16 speech synthesis notice: %s. Falling back to Edge Neural.", e)

        # 4. Fallback for English to Edge Neural (Ava Multilingual provides natural, caring conversational timbre matching Aoede)
        return _synthesize_edge_tts_sync(clean_text, "en-US-AvaMultilingualNeural")


import concurrent.futures

_EDGE_TTS_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=2, thread_name_prefix="edge_tts")


def _synthesize_edge_tts_sync(text: str, voice: str) -> Optional[bytes]:
    """Helper to synchronously stream Edge TTS neural audio converted into 24kHz PCM16 bytes."""
    import edge_tts

    async def _fetch():
        communicate = edge_tts.Communicate(text, voice, rate="+5%")
        chunks = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                chunks.append(chunk["data"])
        return b"".join(chunks)

    try:
        raw_mp3 = _EDGE_TTS_POOL.submit(asyncio.run, _fetch()).result(timeout=6.0)
        if not raw_mp3:
            return None
        data, sr = sf.read(io.BytesIO(raw_mp3))
        if sr != 24000:
            import scipy.signal
            num_samples = int(len(data) * 24000 / sr)
            data = scipy.signal.resample(data, num_samples)
        return (np.clip(data, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()
    except Exception as e:
        log.warning("Edge TTS sync PCM16 error: %s", e)
        return None


tts_engine = LocalTTSEngine.get_instance()


async def synthesize_audio(
    text: str,
    voice: Optional[str] = None,
    speed: Optional[float] = None
) -> Optional[Tuple[bytes, str]]:
    """Synthesize text into audio bytes (MP3 or WAV) and return (bytes, mime_type).

    Intelligently routes:
      - Tamil script -> Edge Neural ta-IN-PallaviNeural (Female, studio quality)
      - Hindi script -> Edge Neural hi-IN-SwaraNeural
      - English script -> Edge Neural en-US-AriaNeural (with Kokoro-82M offline fallback)
    """
    clean_text = (text or "").strip()
    if not clean_text:
        return None

    actual_speed = speed if speed is not None else 1.0

    # 1. Tamil detection
    if any('\u0b80' <= c <= '\u0bff' for c in clean_text):
        try:
            import edge_tts
            communicate = edge_tts.Communicate(clean_text, "ta-IN-PallaviNeural")
            chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    chunks.append(chunk["data"])
            audio_data = b"".join(chunks)
            if audio_data:
                log.info("Synthesized Tamil speech via Edge TTS (%d bytes)", len(audio_data))
                return audio_data, "audio/mpeg"
        except Exception as e_ta:
            log.warning("Edge TTS Tamil synthesis error: %s", e_ta)

    # 2. Hindi detection
    if any('\u0900' <= c <= '\u097f' for c in clean_text):
        try:
            import edge_tts
            communicate = edge_tts.Communicate(clean_text, "hi-IN-SwaraNeural")
            chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    chunks.append(chunk["data"])
            audio_data = b"".join(chunks)
            if audio_data:
                log.info("Synthesized Hindi speech via Edge TTS (%d bytes)", len(audio_data))
                return audio_data, "audio/mpeg"
        except Exception as e_hi:
            log.warning("Edge TTS Hindi synthesis error: %s", e_hi)

    # 3. English / General
    try:
        import edge_tts
        communicate = edge_tts.Communicate(clean_text, "en-US-AvaMultilingualNeural", rate="+5%")
        chunks = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                chunks.append(chunk["data"])
        audio_data = b"".join(chunks)
        if audio_data:
            return audio_data, "audio/mpeg"
    except Exception as e_en:
        log.warning("Edge TTS English synthesis notice: %s. Using Kokoro fallback.", e_en)

    # 4. Kokoro-82M offline fallback for English
    try:
        loop = asyncio.get_running_loop()
        wav_bytes = await loop.run_in_executor(
            None,
            lambda: tts_engine.synthesize_to_wav_bytes(clean_text, voice=voice, speed=actual_speed)
        )
        if wav_bytes:
            return wav_bytes, "audio/wav"
    except Exception as e_kokoro:
        log.error("Kokoro fallback synthesis error: %s", e_kokoro)

    return None
