from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.conversation import ConversationSaveRequest
from app.services.conversation.conversation_storage import (
    ConversationStorage,
)


@pytest.fixture
def storage(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "rag_data_dir", tmp_path)
    return ConversationStorage()


@pytest.fixture
def payload():
    return {
        "conversation_id": str(uuid4()),
        "model": "phi3:mini",
        "confirm": True,
        "messages": [
            {"role": "user", "content": "Synthetic question"},
            {"role": "assistant", "content": "Synthetic answer"},
        ],
    }


def save(storage, payload):
    return storage.save_conversation(
        payload["conversation_id"],
        payload["messages"],
        payload["model"],
        confirm=payload["confirm"],
    )


@pytest.mark.parametrize(
    "consent",
    [False, None, 1, "true", "yes"],
)
def test_invalid_consent(payload, consent):
    payload["confirm"] = consent

    with pytest.raises(ValidationError):
        ConversationSaveRequest(**payload)


def test_missing_consent(payload):
    del payload["confirm"]

    with pytest.raises(ValidationError):
        ConversationSaveRequest(**payload)


def test_explicit_consent(payload):
    request = ConversationSaveRequest(**payload)
    assert request.confirm is True


def test_storage_requires_consent(storage, payload):
    payload["confirm"] = False

    with pytest.raises(ValueError):
        save(storage, payload)

    assert storage.list_conversations() == []


def test_approved_save(storage, payload):
    result = save(storage, payload)

    assert len(result["messages"]) == 2
    assert len(storage.list_conversations()) == 1


def test_retry_does_not_duplicate(storage, payload):
    save(storage, payload)
    result = save(storage, payload)

    assert len(result["messages"]) == 2
    assert len(storage.list_conversations()) == 1


def test_saved_content_cannot_be_overwritten(storage, payload):
    save(storage, payload)

    payload["messages"][0]["content"] = "Changed question"

    with pytest.raises(ValueError):
        save(storage, payload)

    result = storage.get_conversation(
        payload["conversation_id"]
    )

    assert result["messages"][0]["content"] == "Synthetic question"


def test_approved_continuation(storage, payload):
    save(storage, payload)

    payload["messages"].extend([
        {"role": "user", "content": "Second question"},
        {"role": "assistant", "content": "Second answer"},
    ])

    result = save(storage, payload)

    assert len(result["messages"]) == 4


def test_legacy_automatic_saving_disabled(storage):
    with pytest.raises(ValueError):
        storage.set_enabled(True)

    with pytest.raises(ValueError):
        storage.save_turn(
            None,
            "Question",
            "Answer",
            "phi3:mini",
        )

    assert storage.is_enabled() is False
    assert storage.list_conversations() == []


def test_incomplete_conversation_rejected(payload):
    payload["messages"] = payload["messages"][:1]

    with pytest.raises(ValidationError):
        ConversationSaveRequest(**payload)


def test_delete_saved_conversation(storage, payload):
    save(storage, payload)

    assert storage.delete(payload["conversation_id"])
    assert storage.list_conversations() == []
