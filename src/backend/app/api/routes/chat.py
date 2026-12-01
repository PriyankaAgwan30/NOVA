from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from httpx import ConnectError, HTTPStatusError

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm.llm_service import LLMService
from app.services.memory.memory_service import MemoryService

router = APIRouter()


def get_llm_service() -> LLMService:
    return LLMService()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, service: LLMService = Depends(get_llm_service), memory_service: MemoryService = Depends(lambda: MemoryService())):
    context_block = memory_service.build_context(request.message, limit=3)
    prompt = request.message
    if context_block:
        prompt = f"Relevant memories:\n{context_block}\n\nUser message: {request.message}"

    try:
        response_text = await service.generate_response(prompt)
    except ConnectError:
        response_text = (
            "I’m running in offline mode right now. "
            f"You said: {request.message}. I can still help with simple replies and keep the conversation going."
        )
    except HTTPStatusError:
        response_text = "The selected model is unavailable. I’m switching to a simple offline reply."
    except Exception as exc:
        response_text = f"I hit a local issue: {exc}. I can still continue the conversation in a simple way."

    extracted_memories = memory_service.extract_from_message(request.message, memory_type="profile")
    for memory in extracted_memories:
        memory_service.create_memory({
            "text": memory["text"],
            "category": memory.get("category", "profile"),
            "importance": memory.get("importance", 50),
            "confidence": memory.get("confidence", 0.8),
            "source": memory.get("source", "conversation"),
            "profile": True,
            "sensitive": memory.get("sensitive", False),
            "metadata": memory.get("metadata", {}),
        })

    return ChatResponse(success=True, response=response_text, model=service.provider.model_name)


@router.get("/models")
async def models(service: LLMService = Depends(get_llm_service)):
    try:
        models = await service.list_models()
    except ConnectError as exc:
        raise HTTPException(status_code=503, detail="Ollama is Offline") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return models


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest, service: LLMService = Depends(get_llm_service)):
    async def event_stream():
        try:
            async for chunk in service.stream_response(request.message):
                yield chunk
        except Exception as exc:
            yield f"\n[error] {exc}"

    return StreamingResponse(event_stream(), media_type="text/plain")
