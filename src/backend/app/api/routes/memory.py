from fastapi import APIRouter, Depends, HTTPException

from app.schemas.memory import (
    ClearMemoriesRequest,
    ForgetMemoriesRequest,
    MemoryCreateRequest,
    MemorySearchRequest,
    MemoryUpdateRequest,
)
from app.services.memory.memory_service import MemoryService

router = APIRouter()


def get_memory_service() -> MemoryService:
    return MemoryService()


@router.get("/memory")
async def list_memories(service: MemoryService = Depends(get_memory_service)):
    return service.list_memories()


@router.post("/memory")
async def create_memory(request: MemoryCreateRequest, service: MemoryService = Depends(get_memory_service)):
    payload = request.model_dump()
    if request.profile:
        payload["memory_type"] = "profile"
    return service.create_memory(payload)


@router.put("/memory/{memory_id}")
async def update_memory(memory_id: int, request: MemoryUpdateRequest, service: MemoryService = Depends(get_memory_service)):
    return service.update_memory(request.memory_type or "profile", memory_id, request.model_dump(exclude_none=True))


@router.delete("/memory/{memory_id}")
async def delete_memory(memory_id: int, service: MemoryService = Depends(get_memory_service)):
    return service.delete_memory("profile", memory_id)


@router.post("/memory/search")
async def search_memories(request: MemorySearchRequest, service: MemoryService = Depends(get_memory_service)):
    return service.search_memories(request.query, limit=request.limit)


@router.post("/memory/forget")
async def forget_memories(request: ForgetMemoriesRequest, service: MemoryService = Depends(get_memory_service)):
    results = []
    for memory_id in request.memory_ids:
        results.append(service.delete_memory(request.memory_type or "profile", memory_id))
    return {"success": True, "data": {"deleted": results}}


@router.post("/memory/clear")
async def clear_memories(request: ClearMemoriesRequest, service: MemoryService = Depends(get_memory_service)):
    return service.clear_memories()


@router.get("/memory/statistics")
async def memory_statistics(service: MemoryService = Depends(get_memory_service)):
    return service.statistics()
