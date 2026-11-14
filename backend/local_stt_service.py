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

    def transcribe_bytes(self, audio_bytes: bytes, suffix: str = ".wav") -> Dict[str, Any]:
        """Transcribe raw audio bytes by staging a temporary audio file."""
        if not audio_bytes:
            return {"success": False, "error": "Empty audio buffer"}

        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tf:
                tf.write(audio_bytes)
                temp_path = tf.name

            try:
                res = self.transcribe_file(temp_path)
                return res
            finally:
                try:
                    os.unlink(temp_path)
                except Exception:
                    pass
        except Exception as e:
            return {"success": False, "error": str(e)}


# Global singleton helper
stt_engine = LocalSTTEngine.get_instance()
