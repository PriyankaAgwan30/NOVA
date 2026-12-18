"""Preliminary hardware policy for local NOVA inference."""

import math


PROFILES = (
    {
        "edition": "Ultra",
        "minimum_ram_gib": 64,
        "context_window": 8192,
        "model_range": "14-32B",
        "recommended_model": None,
    },
    {
        "edition": "Pro",
        "minimum_ram_gib": 32,
        "context_window": 8192,
        "model_range": "8-14B",
        "recommended_model": None,
    },
    {
        "edition": "Standard",
        "minimum_ram_gib": 16,
        "context_window": 4096,
        "model_range": "3-8B",
        "recommended_model": "phi3:mini",
    },
    {
        "edition": "Lite",
        "minimum_ram_gib": 8,
        "context_window": 2048,
        "model_range": "1-3B",
        "recommended_model": None,
    },
)


def valid_memory(ram):
    return (
        isinstance(ram, (int, float))
        and not isinstance(ram, bool)
        and math.isfinite(ram)
        and ram > 0
    )


def recommend_hardware_profile(hardware):
    ram = hardware.get("ram_gb")

    if valid_memory(ram):
        for profile in PROFILES:
            if ram >= profile["minimum_ram_gib"]:
                return {
                    **profile,
                    "supported": True,
                    "quantization": "4-bit",
                    "offline_required": True,
                    "recommendation_type": "preliminary",
                    "model_memory_budget_gib": round(
                        ram * 0.65, 2
                    ),
                    "runtime_validated": False,
                }

    return {
        "edition": "Unsupported",
        "recommended_model": None,
        "supported": False,
        "context_window": None,
        "model_memory_budget_gib": 0,
        "runtime_validated": False,
        "recommendation_type": "preliminary",
        "reason": (
            "NOVA currently targets computers "
            "with at least 8 GiB of RAM."
        ),
    }
