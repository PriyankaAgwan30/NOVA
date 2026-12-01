from app.schemas.base import ApiResponse


class HelloService:
    def get_message(self) -> ApiResponse:
        return ApiResponse(
            success=True,
            message="Hello from Nova",
            data={"message": "Hello from Nova"},
        )
