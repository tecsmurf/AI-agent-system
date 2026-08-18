"""
SystemMonitor — System information and resource monitoring.

Provides:
  - CPU usage
  - Memory (RAM) usage
  - Disk usage
  - Battery status
  - Network info
  - Running processes
  - System overview (OS, hostname, uptime)
"""

from __future__ import annotations

import logging
import os
import platform
import time
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger("agent.desktop.system_info")


class SystemMonitor:
    """
    System resource monitor using psutil.

    Falls back to basic os/platform info when psutil is unavailable.
    """

    def __init__(self):
        try:
            import psutil
            self._psutil = psutil
            self._available = True
        except ImportError:
            self._psutil = None
            self._available = False
            logger.warning("psutil not installed — system monitoring limited")

    @property
    def available(self) -> bool:
        return self._available

    def get_cpu_usage(self, interval: float = 1.0) -> dict:
        """Get CPU usage percentage."""
        if not self._available:
            return {"success": False, "error": "psutil not available"}

        try:
            percent = self._psutil.cpu_percent(interval=interval)
            per_cpu = self._psutil.cpu_percent(interval=0, percpu=True)
            count = self._psutil.cpu_count()
            freq = self._psutil.cpu_freq()
            return {
                "success": True,
                "percent": percent,
                "per_cpu": per_cpu,
                "cores": count,
                "frequency_mhz": round(freq.current) if freq else None,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_memory_usage(self) -> dict:
        """Get RAM usage."""
        if not self._available:
            return {"success": False, "error": "psutil not available"}

        try:
            mem = self._psutil.virtual_memory()
            return {
                "success": True,
                "total_gb": round(mem.total / (1024 ** 3), 2),
                "used_gb": round(mem.used / (1024 ** 3), 2),
                "available_gb": round(mem.available / (1024 ** 3), 2),
                "percent": mem.percent,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_disk_usage(self, path: str = "/") -> dict:
        """Get disk usage for a path."""
        if not self._available:
            return {"success": False, "error": "psutil not available"}

        # Use C: on Windows if default
        if path == "/" and platform.system() == "Windows":
            path = "C:\\"

        try:
            disk = self._psutil.disk_usage(path)
            return {
                "success": True,
                "path": path,
                "total_gb": round(disk.total / (1024 ** 3), 2),
                "used_gb": round(disk.used / (1024 ** 3), 2),
                "free_gb": round(disk.free / (1024 ** 3), 2),
                "percent": disk.percent,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_battery(self) -> dict:
        """Get battery status."""
        if not self._available:
            return {"success": False, "error": "psutil not available"}

        try:
            battery = self._psutil.sensors_battery()
            if battery is None:
                return {"success": True, "has_battery": False, "message": "No battery detected (desktop PC)"}

            secs_left = battery.secsleft
            time_left = str(timedelta(seconds=secs_left)) if secs_left > 0 else "calculating..."

            return {
                "success": True,
                "has_battery": True,
                "percent": battery.percent,
                "charging": battery.power_plugged,
                "time_remaining": time_left,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_network(self) -> dict:
        """Get network information."""
        if not self._available:
            return {"success": False, "error": "psutil not available"}

        try:
            import socket
            hostname = socket.gethostname()
            try:
                ip = socket.gethostbyname(hostname)
            except socket.gaierror:
                ip = "unknown"

            net_io = self._psutil.net_io_counters()
            return {
                "success": True,
                "hostname": hostname,
                "ip_address": ip,
                "bytes_sent_mb": round(net_io.bytes_sent / (1024 ** 2), 2),
                "bytes_recv_mb": round(net_io.bytes_recv / (1024 ** 2), 2),
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_running_processes(self, top_n: int = 10) -> dict:
        """Get top processes by CPU/memory usage."""
        if not self._available:
            return {"success": False, "error": "psutil not available"}

        try:
            procs = []
            for proc in self._psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
                try:
                    info = proc.info
                    procs.append({
                        "pid": info["pid"],
                        "name": info["name"],
                        "cpu": round(info["cpu_percent"] or 0, 1),
                        "memory": round(info["memory_percent"] or 0, 1),
                    })
                except (self._psutil.NoSuchProcess, self._psutil.AccessDenied):
                    continue

            # Sort by CPU usage
            procs.sort(key=lambda x: x["cpu"], reverse=True)
            return {
                "success": True,
                "total_processes": len(procs),
                "top": procs[:top_n],
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_system_info(self) -> dict:
        """Get full system overview."""
        info = {
            "success": True,
            "os": platform.system(),
            "os_version": platform.version(),
            "os_release": platform.release(),
            "hostname": platform.node(),
            "architecture": platform.machine(),
            "python_version": platform.python_version(),
            "processor": platform.processor(),
        }

        if self._available:
            try:
                boot_time = datetime.fromtimestamp(self._psutil.boot_time())
                uptime = datetime.now() - boot_time
                info["boot_time"] = boot_time.isoformat()
                info["uptime"] = str(uptime).split(".")[0]  # Remove microseconds
                info["cpu_cores"] = self._psutil.cpu_count()
                mem = self._psutil.virtual_memory()
                info["ram_total_gb"] = round(mem.total / (1024 ** 3), 2)
            except Exception:
                pass

        return info

    def get_full_report(self) -> dict:
        """Get a comprehensive system report."""
        return {
            "success": True,
            "system": self.get_system_info(),
            "cpu": self.get_cpu_usage(interval=0.5),
            "memory": self.get_memory_usage(),
            "disk": self.get_disk_usage(),
            "battery": self.get_battery(),
            "network": self.get_network(),
        }

    def get_status(self) -> dict:
        """Return monitor status."""
        return {
            "available": self._available,
            "os": platform.system(),
        }
