"""Spidy Master Key Security Integration Engine for Friday AI Assistant.

Integrates Friday directly with the workstation's native SPIDY MASTER KEY security architecture:
1. Physical USB Master Key Verification:
   - Detects the designated paired USB flash drive (HP V222W / Volume Serial).
   - Validates HMAC-SHA256 cryptographic signature of '.spidykey' file on the drive.
   - Enables physical presence host unlocking and zero-deadzone security.
2. Cryptographic Passcode / Master Key Verification:
   - Evaluates client credentials against Spidy Master Key's PBKDF2-HMAC-SHA256 vault (100,000 iterations).
   - Validates Master Secret Hex and paired Key ID for remote/mobile client access.
3. Telemetry & Hardware Health:
   - Surfaces real-time status to the Web UI, WebSocket connections, and mobile endpoints.
"""
import os
import sys
import json
import hmac
import logging
from typing import Dict, Any, Tuple, Optional
from pathlib import Path

log = logging.getLogger("live-dj.master_key_security")

try:
    from spidy_master_key.core.recovery import RecoveryManager, DEFAULT_CONFIG_FILE
    from spidy_master_key.core.usb_provider import WindowsUsbPresenceProvider
    from spidy_master_key.core.key_verifier import KeyVerificationService
except ImportError:
    RecoveryManager = None
    DEFAULT_CONFIG_FILE = None
    WindowsUsbPresenceProvider = None
    KeyVerificationService = None


class SpidyMasterKeySecurity:
    """Master Key Hardware Presence and Cryptographic Passcode Validator."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or (DEFAULT_CONFIG_FILE if DEFAULT_CONFIG_FILE else "")
        self._rm: Optional[Any] = None
        self._usb_provider: Optional[Any] = None
        self._key_verifier: Optional[Any] = None
        self._init_services()

    def _init_services(self):
        """Lazy load or initialize SpidyMasterKey components."""
        try:
            if RecoveryManager:
                self._rm = RecoveryManager(self.config_path) if self.config_path else RecoveryManager()
                self._usb_provider = WindowsUsbPresenceProvider()
                self._key_verifier = KeyVerificationService()
        except Exception as e:
            log.warning("SpidyMasterKey core initialization warning: %s", e)

    def reload(self):
        """Reload settings from disk if updated by the SpidyMasterKey desktop application."""
        self._init_services()

    @property
    def is_configured(self) -> bool:
        """Check if Spidy Master Key is configured and paired."""
        if not self._rm or not self._rm.settings:
            return False
        return bool(self._rm.settings.get("is_paired", False))

    def verify_physical_usb(self) -> Tuple[bool, str, Dict[str, Any]]:
        """Scan connected USB devices and cryptographically verify the physical .spidykey file."""
        if not self._rm or not self._usb_provider or not self._key_verifier:
            return False, "SpidyMasterKey service unavailable.", {}

        settings = self._rm.settings
        if not settings.get("is_paired", False):
            return False, "Spidy Master Key is not paired on this workstation.", {}

        paired_serial = settings.get("paired_volume_serial", "").strip()
        master_secret = settings.get("master_secret_hex", "").strip()
        paired_key_id = settings.get("paired_key_id", "").strip()

        if not paired_serial or not master_secret:
            return False, "Master Key pairing metadata is incomplete.", {}

        try:
            dev = self._usb_provider.find_usb_by_serial(paired_serial)
            if not dev:
                return False, f"Paired USB drive (Serial: {paired_serial}) is not connected.", {
                    "paired_serial": paired_serial,
                    "connected": False
                }

            drive_letter = getattr(dev, "drive_letter", "")
            if not drive_letter:
                return False, "USB drive detected but drive letter mount point is unavailable.", {}

            key_file_path = os.path.join(drive_letter, ".spidykey")
            if not os.path.exists(key_file_path):
                return False, f"Key file '.spidykey' not found on drive {drive_letter}.", {
                    "drive": drive_letter,
                    "volume_name": getattr(dev, "volume_name", "")
                }

            is_valid, msg, meta = self._key_verifier.verify_key_file(
                key_file_path, master_secret, paired_key_id
            )

            details = {
                "drive": drive_letter,
                "volume_name": getattr(dev, "volume_name", ""),
                "volume_serial": paired_serial,
                "key_id": paired_key_id,
                "verified": is_valid,
                "message": msg
            }

            return is_valid, msg, details

        except Exception as e:
            log.error("Error during physical USB verification: %s", e)
            return False, f"Verification error: {e}", {}

    def verify_master_passcode(self, candidate: str) -> bool:
        """Cryptographically verify candidate passcode or master secret."""
        cand = (candidate or "").strip()
        if not cand:
            return False

        if not self._rm or not self._rm.settings:
            return False

        # 1. Check PBKDF2-HMAC-SHA256 backup PIN from SpidyMasterKey vault
        try:
            if self._rm.verify_backup_pin(cand):
                return True
        except Exception as e:
            log.warning("Backup PIN verification error: %s", e)

        # Course 22CCC12: Cryptography & Network Security
        # Use constant-time comparison (hmac.compare_digest) to prevent timing side-channel attacks

        # 2. Check Master Secret Hex directly
        master_secret = self._rm.settings.get("master_secret_hex", "").strip()
        if master_secret and hmac.compare_digest(cand.lower(), master_secret.lower()):
            return True

        # 3. Check Paired Key ID directly
        paired_key_id = self._rm.settings.get("paired_key_id", "").strip()
        if paired_key_id and hmac.compare_digest(cand.lower(), paired_key_id.lower()):
            return True

        # 4. Check explicit SPIDY_MASTER_KEY environment variable
        env_master_key = os.getenv("SPIDY_MASTER_KEY", "").strip()
        if env_master_key and hmac.compare_digest(cand, env_master_key):
            return True

        return False

    def authenticate(
        self,
        candidate_key: Optional[str] = None,
        allow_physical_usb: bool = True
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """Unified authentication evaluation for Friday API and WebSocket clients.
        
        Evaluates in order:
        1. Explicit Master Key Passcode or Secret provided by caller.
        2. Physical USB Master Key plugged into workstation (if enabled for local callers).
        """
        # 1. Candidate Key check
        if candidate_key and self.verify_master_passcode(candidate_key):
            return True, "Spidy Master Key passcode verified.", {"auth_method": "master_passcode"}

        # 2. Physical USB presence check
        if allow_physical_usb:
            is_valid, msg, details = self.verify_physical_usb()
            if is_valid:
                return True, f"Physical Spidy Master Key verified: {msg}", {
                    "auth_method": "physical_usb",
                    **details
                }

        return False, "Access denied: Valid Spidy Master Key or Passcode required.", {}

    def get_status(self) -> Dict[str, Any]:
        """Return non-secret telemetry for diagnostics and client UI."""
        if not self._rm or not self._rm.settings:
            return {
                "active": False,
                "is_paired": False,
                "message": "Spidy Master Key service is not installed or configured."
            }

        settings = self._rm.settings
        is_paired = bool(settings.get("is_paired", False))
        paired_serial = settings.get("paired_volume_serial", "")
        paired_name = settings.get("paired_volume_name", "")

        usb_valid, usb_msg, usb_details = self.verify_physical_usb() if is_paired else (False, "Not paired", {})

        return {
            "active": True,
            "security_type": "SPIDY_MASTER_KEY",
            "is_paired": is_paired,
            "paired_device_name": paired_name,
            "paired_volume_serial": paired_serial,
            "physical_usb_present": bool(usb_details.get("drive")),
            "physical_usb_drive": usb_details.get("drive", ""),
            "physical_usb_verified": usb_valid,
            "status_message": usb_msg,
            "lock_mechanism": settings.get("lock_mechanism", "shield"),
            "dry_run_mode": settings.get("dry_run_mode", False),
        }


# Singleton instance
master_key_security = SpidyMasterKeySecurity()
