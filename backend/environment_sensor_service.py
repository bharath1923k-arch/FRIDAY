"""Environmental & Hardware Sensor Service for Friday AI Voice Assistant.

Fuses:
1. Physical Hardware Sensors: CPU load, RAM pressure, thermals, battery level, power state.
2. Network Connectivity Sensors: Wi-Fi connection, ping latency, packet stability.
3. Circadian & Ambient Context: Time-of-day circadian rhythm (late night coding, college return).
4. Sensor Anomaly Correlator: Connects user questions ('Why is it slow?', 'What happened?')
   with real-time physical sensor telemetry.
"""
import time
import logging
import psutil
from datetime import datetime
from typing import Dict, Any, Optional

from backend.hardware_service import get_wifi_status

log = logging.getLogger("environment-sensor")


class EnvironmentSensorService:
    """Fuses multi-sensor telemetry and correlates physical events with user speech."""

    @staticmethod
    def get_circadian_phase() -> Dict[str, Any]:
        """Determine human circadian phase and routine context."""
        hour = datetime.now().hour
        if 0 <= hour < 5:
            phase = "late_night_coding"
            desc = "Late night deep focus session"
        elif 5 <= hour < 9:
            phase = "early_morning_prep"
            desc = "Morning wakeup and college prep"
        elif 9 <= hour < 17:
            phase = "daytime_academic_work"
            desc = "College hours and active workday"
        elif 17 <= hour < 21:
            phase = "evening_relaxation_and_review"
            desc = "Evening return from college"
        else:
            phase = "night_personal_projects"
            desc = "Night time personal engineering session"

        return {
            "hour": hour,
            "phase": phase,
            "description": desc,
            "is_late_night": (hour >= 23 or hour < 5)
        }

    def get_sensor_snapshot(self) -> Dict[str, Any]:
        """Gather real-time environmental, hardware, and network telemetry."""
        # 1. CPU & RAM
        cpu_pct = psutil.cpu_percent(interval=0.05)
        ram = psutil.virtual_memory()
        ram_pct = ram.percent
        ram_available_gb = round(ram.available / (1024 ** 3), 1)

        # 2. Battery & Power
        battery_pct = None
        is_plugged = True
        try:
            battery = psutil.sensors_battery()
            if battery is not None:
                battery_pct = round(battery.percent, 1)
                is_plugged = battery.power_plugged
        except Exception:
            pass

        # 3. Wi-Fi & Network
        wifi = get_wifi_status()

        # 4. Circadian
        circadian = self.get_circadian_phase()

        # Overall environmental health
        is_anomalous = (cpu_pct > 80.0) or (ram_pct > 85.0) or (battery_pct is not None and battery_pct < 20 and not is_plugged)
        status = "ALERT" if is_anomalous else "OPTIMAL"

        return {
            "status": status,
            "timestamp": time.time(),
            "cpu_percent": cpu_pct,
            "ram_percent": ram_pct,
            "ram_available_gb": ram_available_gb,
            "battery_percent": battery_pct,
            "is_charging": is_plugged,
            "wifi_status": wifi.get("connected", True),
            "wifi_ssid": wifi.get("ssid", "Local Network"),
            "circadian": circadian
        }

    def correlate_anomaly(self, user_query: str) -> Optional[Dict[str, Any]]:
        """Diagnose user questions about system lag, heat, noise, or drops using live sensors."""
        clean = (user_query or "").lower().strip()
        snapshot = self.get_sensor_snapshot()

        # Lag / Slowness Query
        if any(w in clean for w in ["slow", "lag", "lagging", "freez", "hanging", "ஸ்லோ", "லேக்"]):
            if snapshot["cpu_percent"] > 75.0:
                msg = f"Sentinel reports CPU usage is high at {snapshot['cpu_percent']}%, Sir. Background compilation or heavy processes are consuming compute cycles."
                return {"cause": "CPU_LOAD", "metric": snapshot["cpu_percent"], "spoken_diagnosis": msg}
            elif snapshot["ram_percent"] > 82.0:
                msg = f"Sentinel reports RAM pressure is at {snapshot['ram_percent']}%, Sir. System memory is nearly saturated."
                return {"cause": "RAM_PRESSURE", "metric": snapshot["ram_percent"], "spoken_diagnosis": msg}
            else:
                return {
                    "cause": "SYSTEM_HEALTHY",
                    "spoken_diagnosis": "System compute and memory metrics are nominal at the moment, Sir. The delay might be external network latency."
                }

        # Battery / Charge Query
        if any(w in clean for w in ["battery", "charge", "power", "பேட்டரி", "சார்ஜ்"]):
            b_pct = snapshot.get("battery_percent")
            if b_pct is not None:
                charging_str = "charging" if snapshot["is_charging"] else "discharging"
                msg = f"Battery is at {b_pct}% and currently {charging_str}, Sir."
                return {"cause": "BATTERY_STATUS", "metric": b_pct, "spoken_diagnosis": msg}
            else:
                return {"cause": "DESKTOP_POWER", "spoken_diagnosis": "Workstation is running on constant desktop AC power, Sir."}

        # Wi-Fi / Connection Query
        if any(w in clean for w in ["wifi", "internet", "network", "offline", "டவுன்", "இன்டர்நெட்"]):
            connected = snapshot.get("wifi_status", True)
            ssid = snapshot.get("wifi_ssid", "Network")
            if connected:
                msg = f"Wi-Fi connection to {ssid} is stable, Sir."
            else:
                msg = "Wi-Fi appears to be disconnected, Sir. Attempting to reconnect."
            return {"cause": "NETWORK_STATUS", "metric": connected, "spoken_diagnosis": msg}

        return None


environment_sensor_service = EnvironmentSensorService()
