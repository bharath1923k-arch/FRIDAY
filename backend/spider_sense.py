"""Spider-Sense Automatic System Alert & Threat Monitoring Engine for Friday AI Voice Assistant.

Monitors CPU spikes, RAM exhaustion, low disk space, and network connection drops.
Triggers native Windows notifications and suit HUD warnings when resource thresholds are breached.
"""
import logging
import time
import threading
import psutil
from typing import Dict, List, Any

from backend.hardware_service import get_wifi_status
from backend.tray_service import global_tray_service

log = logging.getLogger("spider-sense")

CPU_ALERT_THRESHOLD = 85.0
RAM_ALERT_THRESHOLD = 88.0
DISK_FREE_MIN_GB = 5.0

_active_alerts: List[Dict[str, Any]] = []
_monitoring_active = False
_monitor_thread = None
_alert_listeners: List[Any] = []
_last_notified_per_type: Dict[str, float] = {}


def register_alert_listener(callback):
    """Register a callback function to receive real-time Spider-Sense alerts."""
    if callback not in _alert_listeners:
        _alert_listeners.append(callback)


def unregister_alert_listener(callback):
    """Unregister an alert callback."""
    if callback in _alert_listeners:
        _alert_listeners.remove(callback)


def get_spider_sense_status() -> Dict[str, Any]:
    """Gather real-time Spider-Sense system threat diagnostic metrics."""
    global _active_alerts
    alerts = []
    
    try:
        cpu_pct = psutil.cpu_percent(interval=None)
        ram_pct = psutil.virtual_memory().percent
        disk = psutil.disk_usage("/")
        disk_free_gb = round(disk.free / (1024 ** 3), 1)
        wifi = get_wifi_status()

        # Battery telemetry
        battery_pct = None
        is_plugged = True
        try:
            battery = psutil.sensors_battery()
            if battery is not None:
                battery_pct = round(battery.percent, 1)
                is_plugged = battery.power_plugged
        except Exception:
            pass

        # Note: CPU alerting removed per user directive to eliminate repetitive warning popups/voice chimes.
        # CPU metric is streamed cleanly to the top-left UI telemetry cluster instead.

        if ram_pct >= RAM_ALERT_THRESHOLD:
            alerts.append({
                "type": "CRITICAL_RAM",
                "severity": "HIGH",
                "message": f"High RAM memory utilization detected: {ram_pct}%",
                "voice_text": f"Warning: System memory utilization is critical at {int(ram_pct)} percent.",
                "val": ram_pct
            })

        if disk_free_gb <= DISK_FREE_MIN_GB:
            alerts.append({
                "type": "LOW_STORAGE",
                "severity": "MEDIUM",
                "message": f"Low primary disk space: {disk_free_gb} GB remaining",
                "voice_text": f"Alert: Primary drive storage is low with only {disk_free_gb} gigabytes remaining.",
                "val": disk_free_gb
            })

        if wifi.get("success") and wifi.get("state") != "connected":
            alerts.append({
                "type": "NETWORK_DISCONNECTED",
                "severity": "HIGH",
                "message": "Wi-Fi network connection lost or disconnected",
                "voice_text": "Spider-Sense alert: Wi-Fi network connection has dropped.",
                "val": wifi.get("state")
            })

        if battery_pct is not None and (not is_plugged) and battery_pct <= 20.0:
            alerts.append({
                "type": "CRITICAL_BATTERY",
                "severity": "HIGH",
                "message": f"Low battery warning: {battery_pct}% remaining (unplugged)",
                "voice_text": f"Suit power warning: Battery level is at {int(battery_pct)} percent. Recommend connecting power.",
                "val": battery_pct
            })

        _active_alerts = alerts
        has_threat = len(alerts) > 0

        return {
            "success": True,
            "spider_sense_active": True,
            "has_threat": has_threat,
            "threat_count": len(alerts),
            "alerts": alerts,
            "metrics": {
                "cpu_percent": cpu_pct,
                "ram_percent": ram_pct,
                "disk_free_gb": disk_free_gb,
                "wifi_state": wifi.get("state", "unknown"),
                "wifi_ssid": wifi.get("ssid", "none"),
                "battery_percent": battery_pct,
                "power_plugged": is_plugged
            }
        }
    except Exception as e:
        log.warning(f"Error checking Spider-Sense metrics: {e}")
        return {"success": False, "error": str(e)}


def _spider_sense_loop():
    global _monitoring_active, _last_notified_per_type
    log.info("Spider-Sense Automatic System Alert Engine Active.")

    while _monitoring_active:
        time.sleep(4)
        status = get_spider_sense_status()
        now = time.time()

        if status.get("has_threat"):
            alerts = status.get("alerts", [])
            for alert in alerts:
                a_type = alert.get("type", "UNKNOWN")
                last_time = _last_notified_per_type.get(a_type, 0)
                # 40-second cooldown per alert category
                if now - last_time >= 40:
                    _last_notified_per_type[a_type] = now
                    msg = alert.get("message", "System Threat Detected")
                    voice_text = alert.get("voice_text", msg)
                    log.warning("Spider-Sense Alert Triggered: %s", msg)

                    # 1. Native Windows Tray notification
                    if global_tray_service:
                        global_tray_service.show_notification("⚡ Spider-Sense Alert", msg)

                    # 2. Dispatch to registered listeners (e.g. WebSocket voice broadcaster)
                    for listener in list(_alert_listeners):
                        try:
                            listener(alert)
                        except Exception as ex:
                            log.warning("Error in alert listener callback: %s", ex)


def start_spider_sense_monitor():
    global _monitoring_active, _monitor_thread
    if not _monitoring_active:
        _monitoring_active = True
        _monitor_thread = threading.Thread(target=_spider_sense_loop, daemon=True)
        _monitor_thread.start()


def stop_spider_sense_monitor():
    global _monitoring_active
    _monitoring_active = False

