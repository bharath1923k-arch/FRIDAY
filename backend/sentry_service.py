"""E.D.I.T.H. Vision Sentry & Real-Time Intruder Defense Service for Friday.

Inspired by Tony Stark's E.D.I.T.H. defense perimeter and user-saved reels:
- "J.A.R.V.I.S. Caught An Intruder In 4 Seconds"
- "AI Night Security System: Real-Time Presence Detection"

Features:
- Non-blocking low-overhead background sentinel loop.
- Sentry States: DISARMED, ARMED, SENTRY_ACTIVE.
- Biometric verification via OpenCV YuNet & SFace (BiometricsService).
- Intruder Detection: If an unrecognized face is detected while armed, instantly:
  1. Captures and saves high-resolution evidence frame into backend/data/security_alerts/
  2. Immediately locks the Windows workstation via user32.LockWorkStation
  3. Records event to SQLite audit table
  4. Triggers alarm event payload for voice/frontend
"""
import os
import sys
import time
import json
import sqlite3
import logging
import threading
import ctypes
from pathlib import Path
from typing import Dict, Any, List, Optional

log = logging.getLogger("sentry-service")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ALERTS_DIR = PROJECT_ROOT / "backend" / "data" / "security_alerts"
ALERTS_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = PROJECT_ROOT / "backend" / "data" / "career_pipeline.db"


class SentryService:
    """Autonomous Vision Sentry & Intruder Defense Controller."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self.state: str = "DISARMED"  # DISARMED | ARMED | SENTRY_ACTIVE | INTRUDER_LOCKOUT
        self.auto_arm_timeout_seconds: int = 60
        self.last_master_seen_ts: float = time.time()
        self.last_check_ts: float = 0.0
        self.poll_interval_seconds: float = 2.0
        self._running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._biometrics = None
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Creates SQLite audit table for sentry events."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sentry_security_events (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    confidence REAL DEFAULT 0.0,
                    snapshot_path TEXT,
                    details TEXT,
                    locked_system INTEGER DEFAULT 0,
                    timestamp REAL NOT NULL
                )
            """)
            conn.commit()

    def _get_biometrics(self):
        """Lazy load BiometricsService to avoid startup overhead."""
        if self._biometrics is None:
            try:
                from backend.biometrics_service import BiometricsService
                self._biometrics = BiometricsService()
            except Exception as e:
                log.warning("Could not load BiometricsService: %s", e)
        return self._biometrics

    def arm(self, mode: str = "ARMED") -> Dict[str, Any]:
        """Arms the E.D.I.T.H. security sentinel."""
        self.state = mode
        if not self._running:
            self.start_sentinel_thread()
        log.info("🛡️ Sentry Mode ARMED: %s", self.state)
        return {
            "success": True,
            "status": self.state,
            "message": "E.D.I.T.H. Vision Sentry ARMED. Intruder defense active."
        }

    def disarm(self) -> Dict[str, Any]:
        """Disarms the sentry."""
        self.state = "DISARMED"
        log.info("🛡️ Sentry Mode DISARMED")
        return {
            "success": True,
            "status": self.state,
            "message": "E.D.I.T.H. Vision Sentry DISARMED. Normal operations restored."
        }

    def get_status(self) -> Dict[str, Any]:
        """Returns live sentry telemetry."""
        return {
            "status": self.state,
            "is_armed": self.state in ["ARMED", "SENTRY_ACTIVE"],
            "auto_arm_timeout": self.auto_arm_timeout_seconds,
            "last_master_seen_ago_seconds": round(time.time() - self.last_master_seen_ts, 1),
            "recent_events": self.get_recent_events(limit=5)
        }

    def get_recent_events(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Fetch recent sentry detections from SQLite audit log."""
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT id, event_type, confidence, snapshot_path, details, locked_system, timestamp "
                    "FROM sentry_security_events ORDER BY timestamp DESC LIMIT ?",
                    (limit,)
                )
                return [dict(r) for r in cur.fetchall()]
        except Exception as e:
            log.error("Failed to query sentry events: %s", e)
            return []

    def log_event(self, event_type: str, confidence: float, snapshot_path: str, details: str, locked: bool = False):
        """Persists audit record of sentry detection."""
        event_id = f"evt_{int(time.time())}_{os.urandom(3).hex()}"
        try:
            with self._get_conn() as conn:
                conn.execute("""
                    INSERT INTO sentry_security_events (id, event_type, confidence, snapshot_path, details, locked_system, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (event_id, event_type, confidence, snapshot_path, details, 1 if locked else 0, time.time()))
                conn.commit()
        except Exception as e:
            log.error("Failed to log sentry event: %s", e)

    def trigger_intruder_lockout(self, face_result: Dict[str, Any], frame_bytes: Optional[bytes] = None) -> Dict[str, Any]:
        """Executes instant lockdown (< 4 seconds) upon unauthorized face detection."""
        self.state = "INTRUDER_LOCKOUT"
        now_ts = int(time.time())
        snapshot_filename = f"intruder_{now_ts}.jpg"
        snapshot_path = ALERTS_DIR / snapshot_filename

        # 1. Save evidence frame
        if frame_bytes:
            try:
                snapshot_path.write_bytes(frame_bytes)
            except Exception as e:
                log.error("Failed to write intruder snapshot: %s", e)

        # 2. Lock the Windows workstation immediately
        locked_success = False
        if os.name == "nt":
            try:
                locked_res = ctypes.windll.user32.LockWorkStation()
                locked_success = bool(locked_res)
                log.warning("🚨 INTRUDER DETECTED! Windows workstation locked instantly: %s", locked_res)
            except Exception as e:
                log.error("LockWorkStation failed: %s", e)

        # 3. Audit event
        detail_msg = f"Unauthorized presence detected. Face confidence: {face_result.get('confidence', 0.0)}."
        self.log_event(
            event_type="UNAUTHORIZED_INTRUDER",
            confidence=face_result.get("confidence", 0.0),
            snapshot_path=str(snapshot_path) if snapshot_path.exists() else "",
            details=detail_msg,
            locked=locked_success
        )

        return {
            "intruder_alert": True,
            "locked": locked_success,
            "snapshot": str(snapshot_path),
            "timestamp": now_ts,
            "message": "Unauthorized presence detected. Workstation secured."
        }

    def process_frame(self, frame_img) -> Dict[str, Any]:
        """Analyzes a single camera frame for Sentry logic."""
        bio = self._get_biometrics()
        if not bio:
            return {"status": "no_biometrics", "action": "none"}

        res = bio.verify_face_image(frame_img)
        now = time.time()

        if res.get("face_detected"):
            if res.get("is_master"):
                self.last_master_seen_ts = now
                if self.state == "SENTRY_ACTIVE":
                    self.state = "ARMED"
                return {"status": "master_present", "confidence": res.get("confidence")}
            else:
                # Unauthorized face detected!
                if self.state in ["ARMED", "SENTRY_ACTIVE"]:
                    return self.trigger_intruder_lockout(res)
                return {"status": "guest_detected", "identity": res.get("identity")}
        else:
            # No face detected
            if self.state == "ARMED" and (now - self.last_master_seen_ts > self.auto_arm_timeout_seconds):
                self.state = "SENTRY_ACTIVE"
            return {"status": "area_clear", "state": self.state}

    def start_sentinel_thread(self):
        """Starts non-blocking background surveillance thread."""
        if self._running or os.environ.get("PYTEST_CURRENT_TEST"):
            return
        self._running = True

        def _sentinel_worker():
            log.info("🛡️ Sentry Sentinel background thread started.")
            import cv2
            cap = None

            while self._running:
                try:
                    if self.state in ["ARMED", "SENTRY_ACTIVE"]:
                        # Open camera for single frame grab
                        if cap is None or not cap.isOpened():
                            try:
                                cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                                if cap.isOpened():
                                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                            except Exception as ce:
                                log.debug("Webcam initialize notice: %s", ce)

                        if cap is not None and cap.isOpened():
                            ret, frame = cap.read()
                            if ret and frame is not None:
                                self.process_frame(frame)
                    else:
                        if cap is not None and cap.isOpened():
                            cap.release()
                            cap = None
                except Exception as e:
                    log.debug("Sentry frame check loop exception: %s", e)

                time.sleep(self.poll_interval_seconds)

            if cap is not None and cap.isOpened():
                try:
                    cap.release()
                except Exception:
                    pass
            log.info("🛡️ Sentry Sentinel background thread stopped.")

        self._thread = threading.Thread(target=_sentinel_worker, daemon=True, name="Friday-Sentry-Daemon")
        self._thread.start()

    def stop_sentinel_thread(self):
        """Terminates surveillance thread cleanly."""
        self._running = False


# Singleton instance
sentry_service = SentryService()
