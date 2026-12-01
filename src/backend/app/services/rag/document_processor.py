
import re
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class DocumentProcessingError(Exception):
    """Raised when a document cannot be processed."""


class DocumentProcessor:
    """Extract structured text from local PDF documents."""

    MAX_FILE_SIZE = 20 * 1024 * 1024
    MAX_PAGES = 200
    MAX_TEXT_LENGTH = 2_000_000

    @staticmethod
    def clean_text(text: str) -> str:
        """Remove unnecessary whitespace."""

        text = text.replace("\x00", "")
        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()

    def process_pdf(self, file_path: str | Path) -> dict:
        """Validate a PDF and extract text page by page."""

        path = Path(file_path)

        if not path.is_file():
            raise DocumentProcessingError(
                "Document does not exist."
            )

        if path.suffix.lower() != ".pdf":
            raise DocumentProcessingError(
                "Only PDF documents are supported."
            )

        file_size = path.stat().st_size

        if file_size == 0:
            raise DocumentProcessingError(
                "The uploaded document is empty."
            )

        if file_size > self.MAX_FILE_SIZE:
            raise DocumentProcessingError(
                "PDF exceeds the 20 MB file size limit."
            )

        pages = []
        total_characters = 0

        try:
            with path.open("rb") as pdf_file:
                if pdf_file.read(5) != b"%PDF-":
                    raise DocumentProcessingError(
                        "Invalid PDF file format."
                    )

                pdf_file.seek(0)
                reader = PdfReader(pdf_file)

                if reader.is_encrypted:
                    raise DocumentProcessingError(
                        "Encrypted PDFs are not supported."
                    )

                total_pages = len(reader.pages)

                if total_pages > self.MAX_PAGES:
                    raise DocumentProcessingError(
                        "PDF exceeds the 200-page limit."
                    )

                for page_number, page in enumerate(
                    reader.pages, start=1
                ):
                    raw_text = page.extract_text() or ""
                    cleaned_text = self.clean_text(raw_text)

                    if not cleaned_text:
                        continue

                    total_characters += len(cleaned_text)

                    if total_characters > self.MAX_TEXT_LENGTH:
                        raise DocumentProcessingError(
                            "Extracted text exceeds the limit."
                        )

                    pages.append({
                        "page_number": page_number,
                        "text": cleaned_text,
                        "character_count": len(cleaned_text),
                    })

        except DocumentProcessingError:
            raise

        except (PdfReadError, OSError) as exc:
            raise DocumentProcessingError(
                "Unable to read the PDF document."
            ) from exc

        except Exception as exc:
            raise DocumentProcessingError(
                "PDF text extraction failed."
            ) from exc

        if not pages:
            raise DocumentProcessingError(
                "No extractable text found. "
                "Scanned PDFs are not supported yet."
            )

        return {
            "filename": path.name,
            "file_size": file_size,
            "total_pages": total_pages,
            "processed_pages": len(pages),
            "total_characters": total_characters,
            "pages": pages,
        }
