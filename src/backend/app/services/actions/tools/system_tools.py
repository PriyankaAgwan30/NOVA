import os
import platform
import re
import shutil
import subprocess

from pathlib import Path


GIB = 1024 ** 3


def run_local_command(arguments):
    result = subprocess.run(
        arguments,
        shell=False,
        check=True,
        capture_output=True,
        text=True,
        timeout=5,
    )

    return result.stdout.strip()


def battery_information():
    if platform.system() != "Darwin":
        return {
            "available": False,
            "message": "Battery provider not implemented for this platform.",
        }

    output = run_local_command([
        "/usr/bin/pmset",
        "-g",
        "batt",
    ])

    match = re.search(r"(\d{1,3})%", output)

    if not match:
        return {
            "available": False,
            "message": "Battery information unavailable.",
        }

    percentage = int(match.group(1))

    return {
        "available": True,
        "percentage": percentage,
        "power_source": (
            "AC Power"
            if "AC Power" in output
            else "Battery Power"
        ),
    }


def memory_information():
    if platform.system() == "Darwin":
        total = int(run_local_command([
            "/usr/sbin/sysctl",
            "-n",
            "hw.memsize",
        ]))

        return {
            "total_gib": round(total / GIB, 2),
        }

    return {
        "available": False,
        "message": "Memory provider not implemented for this platform.",
    }


def cpu_information():
    processor = platform.processor()

    if platform.system() == "Darwin":
        processor = run_local_command([
            "/usr/sbin/sysctl",
            "-n",
            "machdep.cpu.brand_string",
        ])

    return {
        "processor": processor,
        "architecture": platform.machine(),
        "logical_cores": os.cpu_count(),
    }


def storage_information():
    usage = shutil.disk_usage(Path.home())

    return {
        "total_gib": round(usage.total / GIB, 2),
        "used_gib": round(usage.used / GIB, 2),
        "free_gib": round(usage.free / GIB, 2),
    }


def get_system_information(resource):
    handlers = {
        "battery": battery_information,
        "memory": memory_information,
        "cpu": cpu_information,
        "storage": storage_information,
    }

    if resource == "all":
        return {
            name: handler()
            for name, handler in handlers.items()
        }

    if resource not in handlers:
        raise ValueError("Unsupported system resource.")

    return {
        resource: handlers[resource](),
    }
