
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)

import json
import shutil

from uuid import UUID

from app.core.config import settings
from app.services.rag.vector_store import VectorStore

from functools import lru_cache
from app.services.rag.indexing_service import IndexingService
from app.core.logging import logger
from app.schemas.document import DocumentUploadResponse
from app.services.rag.document_processor import (
    DocumentProcessingError,
)
from app.services.rag.document_storage import DocumentStorage


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


def get_document_storage() -> DocumentStorage:
    return DocumentStorage()

@lru_cache(maxsize=1)
def get_indexing_service():
    return IndexingService()

@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    file: UploadFile = File(...),
    storage: DocumentStorage = Depends(get_document_storage),
):
    """Upload and process a PDF document locally."""

    try:
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="A PDF filename is required.",
            )

        if (
            file.size is not None
            and file.size > storage.processor.MAX_FILE_SIZE
        ):
            raise HTTPException(
                status_code=413,
                detail="PDF exceeds the 20 MB file size limit.",
            )

        file.file.seek(0)

        metadata = storage.save_document(
            filename=file.filename,
            file_stream=file.file,
        )

        try:
            metadata = get_indexing_service().index_document(
                str(metadata["document_id"])
            )

        except Exception as exc:
            logger.error(
                "Document indexing failed: %s",
                type(exc).__name__,
            )

            raise HTTPException(
                status_code=500,
                detail="Document saved but local indexing failed.",
            ) from exc

        return DocumentUploadResponse(
            data=metadata,
        )

    except HTTPException:
        raise

    except DocumentProcessingError as exc:
        error_message = str(exc)

        error_status = (
            413
            if error_message == "PDF exceeds the 20 MB file size limit."
            else 400
        )

        raise HTTPException(
            status_code=error_status,
            detail=error_message,
        ) from exc

    except Exception as exc:
        logger.error(
            "Document upload failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to store the document locally.",
        ) from exc

    finally:
        file.file.close()



@router.get("")
def list_documents():

    documents = []

    settings.documents_dir.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700,
    )

    for directory in settings.documents_dir.iterdir():

        if not directory.is_dir():
            continue

        metadata_path = directory / "metadata.json"

        if not metadata_path.is_file():
            continue

        try:

            metadata = json.loads(
                metadata_path.read_text(encoding="utf-8")
            )

            documents.append(metadata)

        except (OSError, ValueError):

            continue

    documents.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    return {
        "success": True,
        "data": documents,
    }


@router.get("/{document_id}")
def get_document(document_id: UUID):

    directory = settings.documents_dir / str(document_id)

    metadata_path = directory / "metadata.json"

    if not metadata_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    try:

        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        return {
            "success": True,
            "data": metadata,
        }

    except (OSError, ValueError):

        raise HTTPException(
            status_code=500,
            detail="Unable to read document metadata.",
        )


@router.delete("/{document_id}")
def delete_document(document_id: UUID):

    document_id = str(document_id)

    directory = settings.documents_dir / document_id

    if not (directory / "metadata.json").is_file():

        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    try:

        vector_store = VectorStore()

        deleted_chunks = vector_store.delete_document(
            document_id
        )

        shutil.rmtree(directory)

        return {
            "success": True,
            "message": "Document deleted successfully.",
            "data": {
                "document_id": document_id,
                "deleted_chunks": deleted_chunks,
            },
        }

    except Exception as exc:

        logger.error(
            "Document deletion failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to delete document.",
        )
