from fastapi import APIRouter, Depends

from app.services.health_service import HealthService

router = APIRouter()


def get_health_service() -> HealthService:
    return HealthService()


@router.get("/health")
def health_check(service: HealthService = Depends(get_health_service)):
    return service.get_status().model_dump()
