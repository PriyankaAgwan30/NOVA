
import json
from uuid import uuid4

import pytest

from app.services.rag.chunk_storage import ChunkStorage


@pytest.fixture
def storage(tmp_path):
    return ChunkStorage(storage_dir=tmp_path)


@pytest.fixture
def document(storage):
    document_id = str(uuid4())
    document_dir = storage.storage_dir / document_id
    document_dir.mkdir()

    metadata = {
        "document_id": document_id,
        "filename": "sample.pdf",
        "status": "processed",
    }

    pages = [
        {
            "page_number": 1,
            "text": "NOVA is a local AI assistant. " * 30,
        },
        {
            "page_number": 2,
            "text": "Retrieval augmented generation. " * 30,
        },
    ]

    (document_dir / "metadata.json").write_text(
        json.dumps(metadata),
        encoding="utf-8",
    )

    (document_dir / "pages.json").write_text(
        json.dumps(pages),
        encoding="utf-8",
    )

    return document_id



def test_generate_chunks_success(storage, document):
    result = storage.generate_chunks(document)

    assert isinstance(result, dict)
    assert result["chunks"]

    assert all(
        chunk["document_id"] == document
        for chunk in result["chunks"]
    )

    assert (
        storage.storage_dir / document / "chunks.json"
    ).is_file()


def test_generated_chunks_can_be_loaded(storage, document):
    generated = storage.generate_chunks(document)
    loaded = storage.load_chunks(document)

    assert loaded == generated


def test_chunks_file_contains_schema_version(storage, document):
    storage.generate_chunks(document)

    path = storage.storage_dir / document / "chunks.json"
    data = json.loads(path.read_text(encoding="utf-8"))

    assert data["schema_version"] == 1
    assert data["total_chunks"] > 0
    assert data["chunks"]


def test_chunk_file_has_restricted_permissions(storage, document):
    storage.generate_chunks(document)

    path = storage.storage_dir / document / "chunks.json"

    assert path.stat().st_mode & 0o777 == 0o600


def test_missing_document_is_rejected(storage):
    with pytest.raises((FileNotFoundError, ValueError)):
        storage.generate_chunks(str(uuid4()))


def test_invalid_document_id_is_rejected(storage):
    with pytest.raises(ValueError):
        storage.generate_chunks("../../invalid")


def test_missing_chunks_file_is_rejected(storage, document):
    document_dir = storage.storage_dir / document

    with pytest.raises((FileNotFoundError, ValueError)):
        storage.load_chunks(document)


def test_document_id_mismatch_is_rejected(storage, document):
    path = storage.storage_dir / document / "metadata.json"

    metadata = json.loads(path.read_text(encoding="utf-8"))
    metadata["document_id"] = str(uuid4())

    path.write_text(
        json.dumps(metadata),
        encoding="utf-8",
    )

    with pytest.raises((ValueError, RuntimeError)):
        storage.generate_chunks(document)


def test_empty_pages_are_rejected(storage, document):
    path = storage.storage_dir / document / "pages.json"

    path.write_text("[]", encoding="utf-8")

    with pytest.raises((ValueError, RuntimeError)):
        storage.generate_chunks(document)
