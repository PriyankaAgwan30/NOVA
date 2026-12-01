from fastapi import APIRouter, Depends

from app.services.hello_service import HelloService

router = APIRouter()


def get_hello_service() -> HelloService:
    return HelloService()


@router.get("/hello")
def hello(service: HelloService = Depends(get_hello_service)):
    return service.get_message().model_dump()
