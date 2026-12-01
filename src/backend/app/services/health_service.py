from app.schemas.base import ApiResponse


class HealthService:
    def get_status(self) -> ApiResponse:
        return ApiResponse(
            success=True,
            message="Backend running",
            data={"status": "ok"},
        )
