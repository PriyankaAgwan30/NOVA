from fastapi import APIRouter

from app.services.privacy.privacy_service import (
    get_privacy_status,
)

router = APIRouter(
    prefix="/privacy",
    tags=["Privacy"],
)


@router.get("/status")
def privacy_status():
    return {
        "success": True,
        "data": get_privacy_status(),
    }
