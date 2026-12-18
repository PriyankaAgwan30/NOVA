from functools import lru_cache
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.conversation import (
    ConversationTurnRequest,
    ConversationSaveRequest,
    ConversationRenameRequest,
    ConversationSettingsRequest,
    ConversationClearRequest,
)

from app.services.conversation.conversation_storage import (
    ConversationStorage,
)


router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


@lru_cache(maxsize=1)
def get_storage():
    return ConversationStorage()


@router.get("")
def list_conversations(
    query: str = Query(default="", max_length=500),
    limit: int = Query(default=100, ge=1, le=200),
    storage: ConversationStorage = Depends(get_storage),
):
    return {
        "success": True,
        "data": {
            "conversations": storage.list_conversations(
                query, limit
            ),
        },
    }


@router.get("/settings")
def get_settings():
    return {
        "success": True,
        "data": {
            "enabled": False,
            "saving_policy": "explicit_consent",
        },
    }


@router.put("/settings")
def update_settings(request: ConversationSettingsRequest):
    raise HTTPException(
        status_code=410,
        detail="Automatic conversation saving is disabled.",
    )


@router.post("/turn")
def save_turn(
    request: ConversationTurnRequest,
):
    raise HTTPException(
        status_code=410,
        detail="Automatic conversation saving is disabled.",
    )


@router.post("/save")
def save_conversation(
    request: ConversationSaveRequest,
    storage: ConversationStorage = Depends(get_storage),
):
    try:
        conversation = storage.save_conversation(
            conversation_id=str(request.conversation_id),
            messages=[
                message.model_dump()
                for message in request.messages
            ],
            model=request.model,
            confirm=request.confirm,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    return {
        "success": True,
        "data": {
            "saved": True,
            "conversation": conversation,
        },
    }


@router.post("/clear")
def clear_conversations(
    request: ConversationClearRequest,
    storage: ConversationStorage = Depends(get_storage),
):
    if not request.confirm:
        raise HTTPException(
            400, "Explicit confirmation is required."
        )

    storage.clear()

    return {
        "success": True,
        "data": {"cleared": True},
    }


@router.get("/{conversation_id}")
def get_conversation(
    conversation_id: UUID,
    storage: ConversationStorage = Depends(get_storage),
):
    conversation = storage.get_conversation(
        str(conversation_id)
    )

    if conversation is None:
        raise HTTPException(
            404, "Conversation not found."
        )

    return {
        "success": True,
        "data": conversation,
    }


@router.put("/{conversation_id}")
def rename_conversation(
    conversation_id: UUID,
    request: ConversationRenameRequest,
    storage: ConversationStorage = Depends(get_storage),
):
    if not storage.rename(
        str(conversation_id), request.title
    ):
        raise HTTPException(
            404, "Conversation not found."
        )

    return {
        "success": True,
        "data": {"renamed": True},
    }


@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: UUID,
    storage: ConversationStorage = Depends(get_storage),
):
    if not storage.delete(str(conversation_id)):
        raise HTTPException(
            404, "Conversation not found."
        )

    return {
        "success": True,
        "data": {"deleted": True},
    }
