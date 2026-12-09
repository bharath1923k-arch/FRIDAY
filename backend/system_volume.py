"""System Volume Control using Windows Core Audio API (pycaw) with multi-layered fallbacks."""
import logging
import time
from typing import Optional

log = logging.getLogger("live-dj.system_volume")

_volume_endpoint = None
_last_known_volume = 50
_last_known_muted = False
_last_volume_query_time = 0.0
_VOLUME_CACHE_TTL = 0.1  # seconds: rapid refresh for zero-latency UI synchrony


def _ensure_com():
    """Ensure COM is initialized for the current thread."""
    try:
        import comtypes
        comtypes.CoInitialize()
    except Exception:
        pass


def _get_endpoint():
    """Get active Windows default audio endpoint, re-querying dynamically if invalidated."""
    global _volume_endpoint
    _ensure_com()
    if _volume_endpoint is not None:
        try:
            # Test if cached endpoint COM pointer is still valid
            _volume_endpoint.GetMasterVolumeLevelScalar()
            return _volume_endpoint
        except Exception:
            _volume_endpoint = None

    try:
        from pycaw.pycaw import AudioUtilities
        speakers = AudioUtilities.GetSpeakers()
        if speakers:
            _volume_endpoint = speakers.EndpointVolume
            return _volume_endpoint
    except Exception as e:
        log.warning(f"Error initializing EndpointVolume: {e}")
        _volume_endpoint = None

    return None


def get_current_system_volume() -> dict:
    """Read actual live Windows master volume percentage and mute status with low-overhead TTL caching."""
    global _last_known_volume, _last_known_muted, _last_volume_query_time
    now = time.time()
    if (now - _last_volume_query_time) < _VOLUME_CACHE_TTL:
        return {"volume": _last_known_volume, "muted": _last_known_muted}

    _ensure_com()
    try:
        vol = _get_endpoint()
        if vol is not None:
            curr = vol.GetMasterVolumeLevelScalar()
            is_muted = vol.GetMute()
            _last_known_volume = int(round(curr * 100))
            _last_known_muted = bool(is_muted)
            _last_volume_query_time = now
            return {"volume": _last_known_volume, "muted": _last_known_muted}
    except Exception as e:
        log.warning(f"Error reading system volume: {e}")
        global _volume_endpoint
        _volume_endpoint = None

    # Fallback to last known real volume, never return stuck 100%
    return {"volume": _last_known_volume, "muted": _last_known_muted}


def change_system_volume(action: str, value: Optional[float] = None) -> Optional[int]:
    """Change the actual Windows System Master Volume and return the resulting percentage."""
    global _last_known_volume, _last_known_muted, _volume_endpoint, _last_volume_query_time
    _ensure_com()
    _last_volume_query_time = time.time()
    try:
        vol = _get_endpoint()
        if vol is None:
            return _last_known_volume

        curr = vol.GetMasterVolumeLevelScalar()

        if action == "volume_up":
            if value is not None and value > 15:
                # Value is an absolute percentage target from frontend slider / button
                new_val = max(0.0, min(1.0, float(value) / 100.0))
            else:
                step = float(value) / 100.0 if value is not None else 0.10
                new_val = min(1.0, curr + step)
            vol.SetMute(0, None)
            vol.SetMasterVolumeLevelScalar(new_val, None)
            _last_known_volume = int(round(new_val * 100))
            _last_known_muted = False
            return _last_known_volume

        elif action == "volume_down":
            if value is not None and value > 15:
                # Value is an absolute percentage target from frontend slider / button
                new_val = max(0.0, min(1.0, float(value) / 100.0))
            else:
                step = float(value) / 100.0 if value is not None else 0.10
                new_val = max(0.0, curr - step)
            vol.SetMasterVolumeLevelScalar(new_val, None)
            _last_known_volume = int(round(new_val * 100))
            return _last_known_volume

        elif action == "set_volume":
            target = max(0.0, min(1.0, float(value if value is not None else 50.0) / 100.0))
            vol.SetMute(0, None)
            vol.SetMasterVolumeLevelScalar(target, None)
            _last_known_volume = int(round(target * 100))
            _last_known_muted = False
            return _last_known_volume

        elif action == "mute":
            vol.SetMute(1, None)
            _last_known_muted = True
            return _last_known_volume

        elif action == "unmute":
            vol.SetMute(0, None)
            _last_known_muted = False
            return _last_known_volume

        elif action == "toggle_mute":
            curr_mute = bool(vol.GetMute())
            vol.SetMute(0 if curr_mute else 1, None)
            _last_known_muted = not curr_mute
            return _last_known_volume

    except Exception as e:
        log.warning(f"Windows system volume control error: {e}")
        _volume_endpoint = None
        return _last_known_volume
