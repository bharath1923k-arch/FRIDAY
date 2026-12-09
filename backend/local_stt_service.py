"""Local Speech-to-Text (STT) Transcription Service for Friday AI Voice Assistant.

Powered by Hugging Face Systran/faster-whisper via CTranslate2.
Transcribes microphone speech audio completely offline with sub-second latency and zero cloud data leaks.
"""
import os
import io
import time
import tempfile
import logging
from pathlib import Path
from typing import Optional, Dict, Any, Union

log = logging.getLogger("local-stt-service")

MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base.en")
CPU_THREADS = int(os.getenv("WHISPER_CPU_THREADS", "4"))


class LocalSTTEngine:
    _instance: Optional["LocalSTTEngine"] = None

    def __init__(self):
        self._model = None
        self._initialized = False

    @classmethod
    def get_instance(cls) -> "LocalSTTEngine":
        if cls._instance is None:
            cls._instance = LocalSTTEngine()
        return cls._instance

    def initialize(self) -> bool:
        if self._initialized:
            return True

        try:
            from faster_whisper import WhisperModel
            log.info("Loading Faster-Whisper (%s on CPU int8, %d threads)...", MODEL_SIZE, CPU_THREADS)
            t0 = time.time()
            self._model = WhisperModel(
                MODEL_SIZE,
                device="cpu",
                compute_type="int8",
                cpu_threads=CPU_THREADS
            )
            self._initialized = True
            log.info("Faster-Whisper STT initialized successfully in %.2fs.", time.time() - t0)
            return True
        except Exception as e:
            log.error("Failed to initialize Faster-Whisper STT: %s", e)
            return False

    def is_available(self) -> bool:
        return self._initialized or self.initialize()

    def transcribe_file(self, audio_filepath: Union[str, Path]) -> Dict[str, Any]:
        """Transcribe an audio file from disk."""
        if not self._initialized and not self.initialize():
            return {"success": False, "error": "STT Engine not initialized"}

        path = Path(audio_filepath).resolve()
        if not path.exists():
            return {"success": False, "error": f"Audio file not found: {path}"}

        try:
            t0 = time.time()
            segments, info = self._model.transcribe(str(path), beam_size=5)
            text_parts = [seg.text.strip() for seg in segments]
            full_text = " ".join(text_parts).strip()
            elapsed = time.time() - t0

            return {
                "success": True,
                "text": full_text,
                "language": getattr(info, "language", "en"),
                "duration": getattr(info, "duration", 0.0),
                "latency_sec": round(elapsed, 3),
                "model": f"faster-whisper-{MODEL_SIZE}"
            }
        except Exception as e:
            log.error("Transcription error on file %s: %s", path, e)
            return {"success": False, "error": str(e)}

    def transcribe_bytes(self, audio_bytes: bytes, suffix: str = ".wav", sample_rate: int = 16000) -> Dict[str, Any]:
        """Transcribe audio bytes (raw PCM16 or WAV container) in-memory with sub-second latency."""
        if not audio_bytes:
            return {"success": False, "error": "Empty audio buffer"}

        if not self._initialized and not self.initialize():
            return {"success": False, "error": "STT Engine not initialized"}

        try:
            import numpy as np
            t0 = time.time()

            # If input is a standard RIFF/WAVE file with header
            if audio_bytes.startswith(b"RIFF") and len(audio_bytes) > 44:
                import io, wave
                try:
                    with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
                        channels = wf.getnchannels()
                        sampwidth = wf.getsampwidth()
                        framerate = wf.getframerate()
                        frames = wf.readframes(wf.getnframes())

                        if sampwidth == 2:
                            audio_np = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
                        elif sampwidth == 4:
                            audio_np = np.frombuffer(frames, dtype=np.int32).astype(np.float32) / 2147483648.0
                        else:
                            audio_np = np.frombuffer(frames, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0

                        if channels > 1:
                            audio_np = audio_np.reshape(-1, channels).mean(axis=1)

                        if framerate != 16000:
                            from scipy.signal import resample_poly
                            from math import gcd
                            g = gcd(framerate, 16000)
                            audio_np = resample_poly(audio_np, 16000 // g, framerate // g)
                except Exception:
                    # Fallback to file staging if wave module can't parse
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
                        tf.write(audio_bytes)
                        temp_path = tf.name
                    try:
                        return self.transcribe_file(temp_path)
                    finally:
                        try:
                            os.unlink(temp_path)
                        except Exception:
                            pass
            else:
                # Raw PCM16 Mono 16kHz from browser AudioWorklet
                audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0

            if len(audio_np) == 0:
                return {"success": False, "error": "Decoded audio buffer is empty"}

            segments, info = self._model.transcribe(
                audio_np,
                beam_size=1,
                best_of=1,
                temperature=0.0,
                condition_on_previous_text=False
            )
            text_parts = [seg.text.strip() for seg in segments]
            full_text = " ".join(text_parts).strip()
            elapsed = time.time() - t0

            return {
                "success": True,
                "text": full_text,
                "language": getattr(info, "language", "en"),
                "duration": round(len(audio_np) / 16000.0, 2),
                "latency_sec": round(elapsed, 3),
                "model": f"faster-whisper-{MODEL_SIZE}"
            }
        except Exception as e:
            log.error("Transcription error on audio bytes: %s", e, exc_info=True)
            return {"success": False, "error": str(e)}


# Global singleton helper
stt_engine = LocalSTTEngine.get_instance()
