
import re


class TextChunker:
    """Split document text into overlapping, boundary-aware chunks."""

    def __init__(
        self,
        chunk_size: int = 800,
        chunk_overlap: int = 150,
        min_chunk_size: int = 50,
        token_counter=None,
        max_tokens: int = 240,
    ):
        if chunk_size <= 0:
            raise ValueError("Chunk size must be positive.")

        if not 0 <= chunk_overlap < chunk_size:
            raise ValueError("Invalid chunk overlap.")

        if not 0 < min_chunk_size <= chunk_size:
            raise ValueError("Invalid minimum chunk size.")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

        if type(max_tokens) is not int or max_tokens < 8:
            raise ValueError("Invalid maximum token limit.")

        self.token_counter = token_counter
        self.max_tokens = max_tokens

    def _find_boundary(
        self,
        text: str,
        start: int,
        end: int,
    ) -> int:
        """Find a suitable boundary near the chunk end."""

        if end >= len(text):
            return len(text)

        minimum_end = start + max(
            self.min_chunk_size,
            self.chunk_size // 2,
            self.chunk_overlap + 1,
        )

        if minimum_end >= end:
            return end

        window = text[minimum_end:end]

        # Prefer paragraph boundaries.
        paragraph = window.rfind("\n\n")

        if paragraph != -1:
            return minimum_end + paragraph + 2

        # Prefer sentence boundaries next.
        sentences = list(
            re.finditer(r"[.!?](?=\s)", window)
        )

        if sentences:
            return minimum_end + sentences[-1].end()

        # Fall back to a word boundary.
        spaces = list(re.finditer(r"\s", window))

        if spaces:
            return minimum_end + spaces[-1].end()

        # Hard split when no suitable boundary exists.
        return end

    def _fit_token_limit(
        self,
        text: str,
        start: int,
        end: int,
    ) -> int:
        """Reduce a chunk until it fits the embedding token budget."""

        if self.token_counter is None:
            return end

        while end > start:

            candidate = text[start:end]

            if self.token_counter(candidate) <= self.max_tokens:
                return end

            length = end - start

            if length == 1:
                raise ValueError(
                    "Unable to fit text within token limit."
                )

            end = start + max(1, int(length * 0.8))

        raise ValueError("Unable to generate a valid chunk.")

    def split_text(self, text: str) -> list[dict]:
        """Split text while preserving original character offsets."""

        if not text or not text.strip():
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = min(
                start + self.chunk_size,
                text_length,
            )

            end = self._find_boundary(
                text,
                start,
                end,
            )

            end = self._fit_token_limit(
                text,
                start,
                end,
            )

            chunk_text = text[start:end]

            if chunk_text.strip():
                chunks.append({
                    "text": chunk_text,
                    "character_count": len(chunk_text),
                    "start_char": start,
                    "end_char": end,
                })

            if end >= text_length:
                break

            effective_overlap = min(
                self.chunk_overlap,
                (end - start) // 4,
            )

            next_start = end - effective_overlap

            # Guarantee forward progress.
            start = max(start + 1, next_start)

        return chunks


    def chunk_document(
        self,
        document_id: str,
        filename: str,
        pages: list[dict],
    ) -> list[dict]:
        """Generate page-aware chunks with source metadata."""

        if not document_id or not document_id.strip():
            raise ValueError("Document ID is required.")

        if not filename or not filename.strip():
            raise ValueError("Document filename is required.")

        document_chunks = []
        seen_pages = set()

        for page in pages:
            page_number = page["page_number"]
            page_text = page["text"]

            if type(page_number) is not int or page_number < 1:
                raise ValueError("Invalid page number.")

            if page_number in seen_pages:
                raise ValueError("Duplicate page number.")

            seen_pages.add(page_number)

            if not isinstance(page_text, str):
                raise ValueError("Invalid page text.")

            page_chunks = self.split_text(page_text)

            for chunk_index, chunk in enumerate(page_chunks):
                chunk_id = (
                    f"{document_id}"
                    f"-p{page_number}"
                    f"-c{chunk_index}"
                )

                document_chunks.append({
                    "chunk_id": chunk_id,
                    "document_id": document_id,
                    "filename": filename,
                    "page_number": page_number,
                    "chunk_index": chunk_index,
                    "text": chunk["text"],
                    "character_count": chunk["character_count"],
                    "start_char": chunk["start_char"],
                    "end_char": chunk["end_char"],
                })

        return document_chunks
