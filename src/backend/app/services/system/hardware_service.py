import os
import platform
import shutil
import subprocess

from pathlib import Path

from app.services.system.hardware_policy import (
    recommend_hardware_profile,
)


GIB = 1024 ** 3


class HardwareService:
    """Detect local computer hardware without internet access."""

    @staticmethod
    def _sysctl(name: str) -> str:
        try:
            result = subprocess.run(
                ["/usr/sbin/sysctl", "-n", name],
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )
            return result.stdout.strip()
        except (
            OSError,
            subprocess.SubprocessError,
        ):
            return ""

    def detect(self) -> dict:
        system = platform.system()
        architecture = platform.machine()
        processor = platform.processor()
        total_memory = None

        if system == "Darwin":
            memory = self._sysctl("hw.memsize")

            if memory.isdigit():
                total_memory = int(memory)

            processor = (
                self._sysctl("machdep.cpu.brand_string")
                or processor
            )

        elif system == "Linux":
            try:
                total_memory = (
                    os.sysconf("SC_PHYS_PAGES")
                    * os.sysconf("SC_PAGE_SIZE")
                )
            except (ValueError, OSError):
                pass

        elif system == "Windows":
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("length", ctypes.c_ulong),
                    ("load", ctypes.c_ulong),
                    ("total_phys", ctypes.c_ulonglong),
                    ("avail_phys", ctypes.c_ulonglong),
                    ("total_page", ctypes.c_ulonglong),
                    ("avail_page", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong),
                    ("avail_virtual", ctypes.c_ulonglong),
                    ("avail_extended", ctypes.c_ulonglong),
                ]

            status = MemoryStatus()
            status.length = ctypes.sizeof(status)

            if ctypes.windll.kernel32.GlobalMemoryStatusEx(
                ctypes.byref(status)
            ):
                total_memory = status.total_phys

        disk = shutil.disk_usage(Path.home())

        ram_gb = (
            round(total_memory / GIB, 2)
            if total_memory is not None
            else None
        )

        apple_silicon = (
            system == "Darwin"
            and architecture.lower() in (
                "arm64",
                "aarch64",
            )
        )

        return {
            "operating_system": system,
            "os_version": platform.release(),
            "architecture": architecture,
            "processor": processor or "Unknown",
            "logical_cpu_cores": os.cpu_count(),
            "ram_gb": ram_gb,
            "total_storage_gb": round(
                disk.total / GIB, 2
            ),
            "available_storage_gb": round(
                disk.free / GIB, 2
            ),
            "apple_silicon": apple_silicon,
            "metal_candidate": apple_silicon,
        }

    def recommend_profile(self, hardware: dict) -> dict:
        return recommend_hardware_profile(hardware)

    def get_system_profile(self) -> dict:
        hardware = self.detect()

        return {
            "hardware": hardware,
            "recommendation": self.recommend_profile(
                hardware
            ),
        }
