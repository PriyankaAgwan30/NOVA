
import asyncio
import json
import logging

from functools import lru_cache

import httpx

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.rag import RAGRequest, RAGResponse
from app.services.rag.rag_service import RAGService


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)

logger = logging.getLogger(__name__)

rag_lock = asyncio.Lock()


@lru_cache(maxsize=1)
def get_rag_service() -> RAGService:
    return RAGService()


@router.post(
    "/ask",
    response_model=RAGResponse,
)
async def ask_document(
    request: RAGRequest,
):

    document_id = str(request.document_id)

    metadata_path = (
        settings.documents_dir
        / document_id
        / "metadata.json"
    )

    if not metadata_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    try:
        with metadata_path.open(
            "r",
            encoding="utf-8",
        ) as file:
            metadata = json.load(file)

        if metadata.get("status") != "indexed":
            raise HTTPException(
                status_code=409,
                detail="Document is not indexed.",
            )

        async with rag_lock:

            service = get_rag_service()

            result = await service.answer(
                question=request.question,
                document_id=document_id,
            )

        return RAGResponse(**result)

    except HTTPException:
        raise

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid retrieval input.",
        )

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Local Ollama service unavailable.",
        )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Local model response timed out.",
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Local model generation failed.",
        )

    except Exception as exc:

        logger.error(
            "RAG request failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to answer document question.",
        )
