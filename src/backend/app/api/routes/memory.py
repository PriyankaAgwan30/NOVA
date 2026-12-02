from fastapi import APIRouter, Depends, HTTPException

from app.schemas.memory import (
    ClearMemoriesRequest,
    ForgetMemoriesRequest,
    MemoryCreateRequest,
    MemorySearchRequest,
    MemoryUpdateRequest,
    MemorySettingsRequest,
    MemoryProposalRequest,
    MemoryType,
)

from app.services.memory.memory_service import (
    MemoryService,
    get_memory_service,
)


router = APIRouter()


@router.get("/memory")
def list_memories(
    service: MemoryService = Depends(get_memory_service),
):
    return service.list_memories()


@router.get("/memory/settings")
def get_settings(
    service: MemoryService = Depends(get_memory_service),
):
    return {
        "success": True,
        "data": {"enabled": service.is_enabled()},
    }


@router.put("/memory/settings")
def update_settings(
    request: MemorySettingsRequest,
    service: MemoryService = Depends(get_memory_service),
):
    return service.set_enabled(request.enabled)


@router.post("/memory/propose")
def propose_memory(
    request: MemoryProposalRequest,
    service: MemoryService = Depends(get_memory_service),
):
    return {
        "success": True,
        "data": {
            "proposals": service.extract_from_message(
                request.message
            ),
        },
    }


@router.post("/memory")
def create_memory(
    request: MemoryCreateRequest,
    service: MemoryService = Depends(get_memory_service),
):
    return service.create_memory(request.model_dump())


@router.put("/memory/{memory_id}")
def update_memory(
    memory_id: int,
    request: MemoryUpdateRequest,
    service: MemoryService = Depends(get_memory_service),
):
    result = service.update_memory(
        request.memory_type,
        memory_id,
        request.model_dump(
            exclude_none=True,
            exclude={"memory_type"},
        ),
    )

    if result["data"]["memory"] is None:
        raise HTTPException(404, "Memory not found.")

    return result


@router.delete("/memory/{memory_id}")
def delete_memory(
    memory_id: int,
    memory_type: MemoryType = "profile",
    service: MemoryService = Depends(get_memory_service),
):
    result = service.delete_memory(
        memory_type, memory_id
    )

    if not result["data"]["deleted"]:
        raise HTTPException(404, "Memory not found.")

    return result


@router.post("/memory/search")
def search_memories(
    request: MemorySearchRequest,
    service: MemoryService = Depends(get_memory_service),
):
    return service.search_memories(
        request.query, request.limit
    )


@router.post("/memory/forget")
def forget_memories(
    request: ForgetMemoriesRequest,
    service: MemoryService = Depends(get_memory_service),
):
    results = [
        service.delete_memory(
            request.memory_type, memory_id
        )
        for memory_id in request.memory_ids
    ]

    return {
        "success": True,
        "data": {"deleted": results},
    }


@router.post("/memory/clear")
def clear_memories(
    request: ClearMemoriesRequest,
    service: MemoryService = Depends(get_memory_service),
):
    if not request.confirm:
        raise HTTPException(
            400, "Explicit confirmation is required."
        )

    return service.clear_memories()


@router.get("/memory/statistics")
def memory_statistics(
    service: MemoryService = Depends(get_memory_service),
):
    return service.statistics()
