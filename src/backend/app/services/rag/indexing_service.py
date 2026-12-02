
import json
import os

from tempfile import NamedTemporaryFile
from pathlib import Path
from uuid import UUID

from app.core.config import settings
from app.services.rag.chunk_storage import ChunkStorage
from app.services.rag.embedding_service import EmbeddingService
from app.services.rag.vector_store import VectorStore
from app.services.rag.text_chunker import TextChunker


class IndexingService:
    """Index locally stored PDF documents."""

    def __init__(self):
        self.embedding_service = EmbeddingService()

        self.chunk_storage = ChunkStorage(
            chunker=TextChunker(
                chunk_size=800,
                chunk_overlap=150,
                min_chunk_size=50,
                token_counter=self.embedding_service.count_tokens,
                max_tokens=min(
                    240,
                    self.embedding_service.max_sequence_length,
                ),
            )
        )

        self.vector_store = VectorStore()

    def update_status(
        self,
        document_id: str,
        status: str,
    ) -> dict:

        document_id = str(UUID(document_id))

        metadata_path = (
            settings.documents_dir
            / document_id
            / "metadata.json"
        )

        with metadata_path.open(
            "r",
            encoding="utf-8",
        ) as file:
            metadata = json.load(file)

        metadata["status"] = status

        temporary_path = None

        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=metadata_path.parent,
                prefix=".metadata-",
                suffix=".tmp",
                delete=False,
            ) as file:

                temporary_path = Path(file.name)

                os.chmod(temporary_path, 0o600)

                json.dump(
                    metadata,
                    file,
                    ensure_ascii=False,
                    indent=2,
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary_path,
                metadata_path,
            )

        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

        return metadata

    def index_document(
        self,
        document_id: str,
    ) -> dict:

        document_id = str(UUID(document_id))

        self.update_status(
            document_id,
            "processed",
        )

        try:
            document = self.chunk_storage.generate_chunks(
                document_id
            )

            chunks = document["chunks"]

            embeddings = self.embedding_service.embed_texts(
                [
                    chunk["text"]
                    for chunk in chunks
                ]
            )

            previous = self.vector_store.collection.get(
                where={"document_id": document_id},
                include=[],
            )

            previous_ids = set(previous["ids"])

            current_ids = {
                chunk["chunk_id"]
                for chunk in chunks
            }

            self.vector_store.add_chunks(
                chunks,
                embeddings,
            )

            obsolete_ids = previous_ids - current_ids

            if obsolete_ids:
                self.vector_store.collection.delete(
                    ids=sorted(obsolete_ids)
                )

            count = self.vector_store.count_document_chunks(
                document_id
            )

            if count != len(chunks):
                raise RuntimeError(
                    "Document indexing count mismatch."
                )

            metadata = self.update_status(
                document_id,
                "indexed",
            )

            return metadata

        except Exception:

            try:
                self.vector_store.delete_document(
                    document_id
                )
            finally:
                self.update_status(
                    document_id,
                    "failed",
                )

            raise
