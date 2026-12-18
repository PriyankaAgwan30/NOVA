import httpx

from fastapi import APIRouter, HTTPException

from app.core.config import settings

from app.services.system.hardware_service import HardwareService
from app.services.system.model_service import ModelService


router = APIRouter(
    prefix="/system",
    tags=["System"],
)


@router.get("/hardware")
def get_hardware():
    profile = HardwareService().get_system_profile()

    requirements = {
        "lite": 8,
        "standard": 16,
        "pro": 32,
        "ultra": 64,
    }

    edition = settings.nova_edition
    minimum_ram = requirements.get(edition)
    ram = profile["hardware"]["ram_gb"]

    profile["configuration"] = {
        "edition": edition,
        "display_name": f"NOVA {edition.title()}",
        "minimum_ram_gib": minimum_ram,
        "meets_memory_requirement": (
            ram >= minimum_ram
            if ram is not None and minimum_ram is not None
            else None
        ),
        "default_model": settings.model_name,
        "rag_model": settings.nova_rag_model,
        "action_model": settings.nova_action_model,
        "context_window": settings.context_window,
        "automatic_model_download": False,
        "runtime_validated": False,
    }

    return {
        "success": True,
        "data": profile,
    }


@router.get("/models")
async def get_models():
    try:
        result = await ModelService().get_models()

        return {
            "success": True,
            "data": result,
        }

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=503,
            detail="Local AI runtime is unavailable.",
        ) from exc
