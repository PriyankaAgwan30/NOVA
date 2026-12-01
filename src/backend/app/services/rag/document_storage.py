
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from app.core.config import settings
from app.services.rag.document_processor import (
    DocumentProcessor,
    DocumentProcessingError,
)


class DocumentStorage:
    """Manage locally stored PDF documents."""

    BLOCK_SIZE = 1024 * 1024

    def __init__(self, storage_dir: Path | None = None):
        self.storage_dir = (
            Path(storage_dir)
            if storage_dir is not None
            else settings.documents_dir
        )

        self.storage_dir.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        self.processor = DocumentProcessor()

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Keep only the original display filename."""

        filename = filename.replace("\\", "/")
        filename = filename.split("/")[-1].strip()

        if not filename or "\x00" in filename:
            raise DocumentProcessingError(
                "Invalid document filename."
            )

        if Path(filename).suffix.lower() != ".pdf":
            raise DocumentProcessingError(
                "Only PDF documents are supported."
            )

        return filename

    @staticmethod
    def write_json(path: Path, data) -> None:
        """Save JSON data locally."""

        with path.open("x", encoding="utf-8") as handle:
            path.chmod(0o600)

            json.dump(
                data,
                handle,
                ensure_ascii=False,
                indent=2,
            )

    def save_document(
        self,
        filename: str,
        file_stream: BinaryIO,
    ) -> dict:
        """Save and process a PDF document."""

        safe_filename = self.sanitize_filename(filename)

        document_id = str(uuid4())
        document_dir = self.storage_dir / document_id

        document_dir.mkdir(mode=0o700)

        pdf_path = document_dir / "original.pdf"

        try:
            total_bytes = 0

            with pdf_path.open("xb") as handle:
                pdf_path.chmod(0o600)

                while True:
                    block = file_stream.read(self.BLOCK_SIZE)

                    if not block:
                        break

                    total_bytes += len(block)

                    if total_bytes > self.processor.MAX_FILE_SIZE:
                        raise DocumentProcessingError(
                            "PDF exceeds the 20 MB file size limit."
                        )

                    handle.write(block)

            result = self.processor.process_pdf(pdf_path)

            metadata = {
                "document_id": document_id,
                "filename": safe_filename,
                "file_size": result["file_size"],
                "total_pages": result["total_pages"],
                "processed_pages": result["processed_pages"],
                "total_characters": result["total_characters"],
                "created_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "status": "processed",
            }

            self.write_json(
                document_dir / "pages.json",
                result["pages"],
            )

            self.write_json(
                document_dir / "metadata.json",
                metadata,
            )

            return metadata

        except Exception:
            shutil.rmtree(document_dir)
            raise
