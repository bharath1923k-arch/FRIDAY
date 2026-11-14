"""Hardware & Advanced Telemetry Service for Friday AI Voice Agent.

Provides Microphone Mute/Unmute, Network Speed Telemetry (KB/s),
Detailed Hardware Diagnostics (CPU, RAM, Disk, GPU/Battery), Motherboard/CPU Specs, and Wi-Fi status.
"""
import logging
import time
import subprocess
import os
import platform
import winreg
from typing import Dict, Optional, Any
import psutil

log = logging.getLogger("live-dj.hardware_service")

_last_net_bytes = None
_last_net_time = None
_mic_endpoint = None


def _get_mic_endpoint():
    global _mic_endpoint
    if _mic_endpoint is None:
        try:
            import ctypes
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            mic = AudioUtilities.GetMicrophone()
            if mic:
                interface = mic.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                _mic_endpoint = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
        except Exception as e:
            log.warning(f"Error initializing microphone endpoint: {e}")
            return None
    return _mic_endpoint


def toggle_microphone(action: str = "toggle") -> Dict[str, any]:
    """Mute, unmute, or toggle system microphone input level.
    
    Actions: 'mute', 'unmute', 'toggle', 'status'
    """
    try:
        endpoint = _get_mic_endpoint()
        if endpoint is None:
            return {"success": False, "message": "Microphone audio endpoint not available."}

        is_muted = bool(endpoint.GetMute())

        if action == "mute":
            endpoint.SetMute(1, None)
            return {"success": True, "muted": True, "message": "Microphone muted."}
        elif action == "unmute":
            endpoint.SetMute(0, None)
            return {"success": True, "muted": False, "message": "Microphone unmuted."}
        elif action == "toggle":
            new_state = 0 if is_muted else 1
            endpoint.SetMute(new_state, None)
            return {"success": True, "muted": bool(new_state), "message": f"Microphone {'muted' if new_state else 'unmuted'}."}
        elif action == "status":
            return {"success": True, "muted": is_muted}
        else:
            return {"success": False, "message": f"Unknown action: {action}"}
    except Exception as e:
        log.warning(f"Error controlling microphone: {e}")
        global _mic_endpoint
        _mic_endpoint = None
        return {"success": False, "error": str(e)}


def get_network_speed() -> Dict[str, float]:
    """Calculate current network download/upload speed in KB/s."""
    global _last_net_bytes, _last_net_time
    now = time.time()
    counters = psutil.net_io_counters()

    if _last_net_bytes is None or _last_net_time is None:
        _last_net_bytes = (counters.bytes_sent, counters.bytes_recv)
        _last_net_time = now
        return {"download_kbs": 0.0, "upload_kbs": 0.0}

    dt = max(0.1, now - _last_net_time)
    sent_diff = counters.bytes_sent - _last_net_bytes[0]
    recv_diff = counters.bytes_recv - _last_net_bytes[1]

    _last_net_bytes = (counters.bytes_sent, counters.bytes_recv)
    _last_net_time = now

    return {
        "download_kbs": round((recv_diff / 1024) / dt, 1),
        "upload_kbs": round((sent_diff / 1024) / dt, 1),
    }


def get_detailed_hardware_specs() -> Dict[str, any]:
    """Query exact Windows CPU, GPU, Motherboard, RAM, and System Specs without WMI errors."""
    cpu_name = "Intel / AMD Processor"
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        val, _ = winreg.QueryValueEx(key, "ProcessorNameString")
        cpu_name = val.strip()
    except Exception:
        cpu_name = platform.processor() or "Multi-Core CPU"

    motherboard = "Unknown Motherboard"
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS")
        mfg, _ = winreg.QueryValueEx(key, "BaseBoardManufacturer")
        prod, _ = winreg.QueryValueEx(key, "BaseBoardProduct")
        motherboard = f"{mfg.strip()} {prod.strip()}"
    except Exception:
        pass

    gpu_name = None
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\WinSAT")
        val, _ = winreg.QueryValueEx(key, "PrimaryAdapterString")
        gpu_name = val.strip()
    except Exception:
        pass

    if not gpu_name:
        try:
            res = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name"], capture_output=True, text=True, timeout=2)
            if res.returncode == 0 and res.stdout.strip():
                gpu_name = res.stdout.strip()
        except Exception:
            gpu_name = "Integrated / Discrete GPU"

    ram_total_gb = round(psutil.virtual_memory().total / (1024 ** 3), 1)
    ram_used_gb = round(psutil.virtual_memory().used / (1024 ** 3), 1)

    return {
        "success": True,
        "os": f"Windows {platform.release()} ({platform.version()})",
        "cpu": cpu_name,
        "cpu_cores": psutil.cpu_count(logical=True),
        "motherboard": motherboard,
        "gpu": gpu_name or "Graphics Adapter",
        "ram_total_gb": ram_total_gb,
        "ram_used_gb": ram_used_gb,
        "ram_percent": psutil.virtual_memory().percent,
    }


def get_full_health_report() -> Dict[str, any]:
    """Generate a comprehensive system health report for Friday to speak."""
    try:
        specs = get_detailed_hardware_specs()
        cpu_pct = psutil.cpu_percent(interval=0.1)
        disk = psutil.disk_usage("/")
        net_speed = get_network_speed()

        battery_info = None
        battery = psutil.sensors_battery()
        if battery:
            battery_info = {
                "percent": round(battery.percent),
                "power_plugged": battery.power_plugged,
            }

        mic_status = toggle_microphone("status")

        return {
            "success": True,
            "cpu_percent": round(cpu_pct, 1),
            "cpu_name": specs.get("cpu"),
            "cpu_cores": specs.get("cpu_cores"),
            "motherboard": specs.get("motherboard"),
            "gpu": specs.get("gpu"),
            "ram_used_gb": specs.get("ram_used_gb"),
            "ram_total_gb": specs.get("ram_total_gb"),
            "ram_percent": specs.get("ram_percent"),
            "disk_percent": round(disk.percent, 1),
            "disk_free_gb": round(disk.free / (1024 ** 3), 1),
            "network": net_speed,
            "battery": battery_info,
            "mic_muted": mic_status.get("muted", False),
        }
    except Exception as e:
        log.warning(f"Error gathering health report: {e}")
        return {"success": False, "error": str(e)}


def get_wifi_status() -> Dict[str, any]:
    """Query active Wi-Fi connection status using Windows netsh."""
    try:
        res = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=3)
        lines = res.stdout.splitlines()
        ssid = "Disconnected"
        signal = "0%"
        state = "Disconnected"

        for line in lines:
            line_str = line.strip()
            if ":" in line_str:
                key, val = line_str.split(":", 1)
                key_l = key.strip().lower()
                val_s = val.strip()
                if "ssid" in key_l and "bssid" not in key_l and val_s:
                    ssid = val_s
                elif ("signal" in key_l or "señal" in key_l or "sinal" in key_l or "%" in val_s) and val_s:
                    if "%" in val_s:
                        signal = val_s
                elif ("state" in key_l or "estado" in key_l or "statut" in key_l) and val_s:
                    state = val_s

        return {"success": True, "state": state, "ssid": ssid, "signal": signal}
    except Exception as e:
        return {"success": False, "error": str(e)}


import ctypes

_nvml_initialized = False
_nvml_handle = None
_nvml_lib = None

class _NvmlUtilization(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]

def _init_nvml_safe():
    global _nvml_initialized, _nvml_handle, _nvml_lib
    if _nvml_initialized:
        return
    _nvml_initialized = True
    try:
        _nvml_lib = ctypes.CDLL("nvml.dll")
        _nvml_lib.nvmlInit_v2()
        h = ctypes.c_void_p()
        _nvml_lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h))
        _nvml_handle = h
    except Exception:
        _nvml_handle = None

def get_realtime_system_metrics() -> Dict[str, Any]:
    """Ultra-low latency (<0.5ms) real-time hardware telemetry: CPU, RAM, Disk, and GPU."""
    try:
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent
        try:
            disk = psutil.disk_usage("C:").percent
        except Exception:
            disk = psutil.disk_usage("/").percent

        gpu = 0.0
        _init_nvml_safe()
        if _nvml_handle and _nvml_lib:
            try:
                u = _NvmlUtilization()
                _nvml_lib.nvmlDeviceGetUtilizationRates(_nvml_handle, ctypes.byref(u))
                gpu = float(u.gpu)
            except Exception:
                gpu = 0.0

        return {
            "success": True,
            "cpu": round(cpu, 1),
            "ram": round(ram, 1),
            "disk": round(disk, 1),
            "gpu": round(gpu, 1)
        }
    except Exception as e:
        return {
            "success": False,
            "cpu": 0.0,
            "ram": 0.0,
            "disk": 0.0,
            "gpu": 0.0,
            "error": str(e)
        }

