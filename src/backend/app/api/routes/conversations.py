from functools import lru_cache
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.conversation import (
    ConversationTurnRequest,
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
def get_settings(
    storage: ConversationStorage = Depends(get_storage),
):
    return {
        "success": True,
        "data": {"enabled": storage.is_enabled()},
    }


@router.put("/settings")
def update_settings(
    request: ConversationSettingsRequest,
    storage: ConversationStorage = Depends(get_storage),
):
    return {
        "success": True,
        "data": {
            "enabled": storage.set_enabled(request.enabled),
        },
    }


@router.post("/turn")
def save_turn(
    request: ConversationTurnRequest,
    storage: ConversationStorage = Depends(get_storage),
):
    try:
        conversation = storage.save_turn(
            str(request.conversation_id)
            if request.conversation_id else None,
            request.user_message,
            request.assistant_message,
            request.model,
        )
    except KeyError:
        raise HTTPException(
            404, "Conversation not found."
        )

    return {
        "success": True,
        "data": {
            "saved": conversation is not None,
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
