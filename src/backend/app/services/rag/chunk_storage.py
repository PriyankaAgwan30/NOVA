
import json
import os

from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID

from app.core.config import settings
from app.services.rag.text_chunker import TextChunker


class ChunkStorage:
    """Generate and persist document chunks locally."""

    def __init__(
        self,
        storage_dir: Path | None = None,
        chunker: TextChunker | None = None,
    ):
        self.storage_dir = (
            Path(storage_dir)
            if storage_dir is not None
            else settings.documents_dir
        )

        self.chunker = chunker or TextChunker()

    def _get_document_dir(
        self,
        document_id: str,
    ) -> Path:
        """Validate the document ID and locate its directory."""

        try:
            safe_id = str(UUID(document_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid document ID.") from exc

        document_dir = self.storage_dir / safe_id

        if not document_dir.is_dir():
            raise FileNotFoundError("Document not found.")

        return document_dir

    def generate_chunks(
        self,
        document_id: str,
    ) -> dict:
        """Generate chunks and save them atomically."""

        document_dir = self._get_document_dir(document_id)

        with (document_dir / "metadata.json").open(
            encoding="utf-8"
        ) as file:
            metadata = json.load(file)

        with (document_dir / "pages.json").open(
            encoding="utf-8"
        ) as file:
            pages = json.load(file)

        if metadata["document_id"] != document_dir.name:
            raise ValueError("Document metadata ID mismatch.")

        chunks = self.chunker.chunk_document(
            document_id=metadata["document_id"],
            filename=metadata["filename"],
            pages=pages,
        )

        if not chunks:
            raise ValueError("No document chunks generated.")

        result = {
            "schema_version": 1,
            "document_id": metadata["document_id"],
            "filename": metadata["filename"],
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "configuration": {
                "chunk_size": self.chunker.chunk_size,
                "chunk_overlap": self.chunker.chunk_overlap,
                "min_chunk_size": self.chunker.min_chunk_size,
                "token_aware": self.chunker.token_counter is not None,
                "max_tokens": self.chunker.max_tokens,
            },
            "total_chunks": len(chunks),
            "total_characters": sum(
                chunk["character_count"]
                for chunk in chunks
            ),
            "chunks": chunks,
        }

        output_path = document_dir / "chunks.json"
        temporary_path = None

        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=document_dir,
                prefix=".chunks-",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                temporary_path.chmod(0o600)

                json.dump(
                    result,
                    file,
                    ensure_ascii=False,
                    indent=2,
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_path, output_path)

        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

        return result

    def load_chunks(
        self,
        document_id: str,
    ) -> dict:
        """Load previously generated document chunks."""

        document_dir = self._get_document_dir(document_id)

        chunks_path = document_dir / "chunks.json"

        if not chunks_path.is_file():
            raise FileNotFoundError(
                "Document chunks have not been generated."
            )

        with chunks_path.open(encoding="utf-8") as file:
            return json.load(file)
