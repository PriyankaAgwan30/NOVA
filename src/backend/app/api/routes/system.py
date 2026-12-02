import httpx

from fastapi import APIRouter, HTTPException

from app.services.system.hardware_service import HardwareService
from app.services.system.model_service import ModelService


router = APIRouter(
    prefix="/system",
    tags=["System"],
)


@router.get("/hardware")
def get_hardware():
    return {
        "success": True,
        "data": HardwareService().get_system_profile(),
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
