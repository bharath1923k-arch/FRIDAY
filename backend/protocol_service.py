"""Spider-Man Suit Protocol Mode Switcher for Friday AI Voice Assistant.

Manages active operational protocols: 'coder', 'stealth', 'gaming', and 'default'.
"""
import logging
from typing import Dict, Any

from backend.system_volume import change_system_volume
from backend.system_service import minimize_all_windows
from backend.system_controls import focus_window
from backend.tray_service import global_tray_service

log = logging.getLogger("protocol-service")

ACTIVE_PROTOCOL = "default"

PROTOCOLS = {
    "default": {
        "name": "Default Suit Protocol",
        "description": "Standard Friday voice assistant operations with full audio and HUD feedback.",
        "icon": "🛡️"
    },
    "coder": {
        "name": "Coder / Developer Protocol",
        "description": "High-performance coding environment. Focuses VS Code / Terminal and enables code auditing.",
        "icon": "⚡"
    },
    "stealth": {
        "name": "Stealth / Silent Recon Protocol",
        "description": "Minimizes Friday to System Tray, mutes vocal audio, and routes alerts to native tray balloons.",
        "icon": "🤫"
    },
    "gaming": {
        "name": "Gaming / High-Focus Protocol",
        "description": "Minimizes background windows, ducks audio volume, and frees up system memory.",
        "icon": "🎮"
    }
}


def set_agent_protocol(protocol_name: str) -> Dict[str, Any]:
    """Switch Friday's active suit operating protocol."""
    global ACTIVE_PROTOCOL
    p_key = (protocol_name or "").strip().lower()

    if p_key in ["coder", "developer", "code", "dev"]:
        ACTIVE_PROTOCOL = "coder"
        focus_window("code")
        msg = "Coder Protocol Active. VS Code focused, high-speed terminal and code audit tools engaged."
        if global_tray_service:
            global_tray_service.show_notification("Friday Suit Protocol", "⚡ Coder Protocol Active")
        log.info(msg)
        return {"success": True, "protocol": "coder", "message": msg, "info": PROTOCOLS["coder"]}

    elif p_key in ["stealth", "silent", "quiet", "tray"]:
        ACTIVE_PROTOCOL = "stealth"
        change_system_volume("mute")
        minimize_all_windows()
        msg = "Stealth Protocol Active. Friday minimized to System Tray, voice output muted."
        if global_tray_service:
            global_tray_service.show_notification("Friday Suit Protocol", "🤫 Stealth Protocol Active")
        log.info(msg)
        return {"success": True, "protocol": "stealth", "message": msg, "info": PROTOCOLS["stealth"]}

    elif p_key in ["gaming", "focus", "game", "performance"]:
        ACTIVE_PROTOCOL = "gaming"
        change_system_volume("set_volume", 30)
        minimize_all_windows()
        msg = "Gaming & High-Focus Protocol Active. Background windows minimized, audio volume optimized."
        if global_tray_service:
            global_tray_service.show_notification("Friday Suit Protocol", "🎮 Focus Protocol Active")
        log.info(msg)
        return {"success": True, "protocol": "gaming", "message": msg, "info": PROTOCOLS["gaming"]}

    else:
        ACTIVE_PROTOCOL = "default"
        change_system_volume("unmute")
        msg = "Default Suit Protocol Active. All standard suit functions operational."
        if global_tray_service:
            global_tray_service.show_notification("Friday Suit Protocol", "🛡️ Default Protocol Active")
        log.info(msg)
        return {"success": True, "protocol": "default", "message": msg, "info": PROTOCOLS["default"]}


def get_current_protocol() -> Dict[str, Any]:
    """Return active suit protocol information."""
    return {
        "active_protocol": ACTIVE_PROTOCOL,
        "details": PROTOCOLS.get(ACTIVE_PROTOCOL, PROTOCOLS["default"])
    }
