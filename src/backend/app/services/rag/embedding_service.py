
import os
from pathlib import Path

from app.core.config import settings

# Enforce offline model loading before importing ML libraries.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingService:
    """Generate semantic embeddings using a local model."""

    MODEL_NAME = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION = 384
    BATCH_SIZE = 16

    def __init__(
        self,
        model_dir: Path | None = None,
    ):
        self.model_dir = (
            Path(model_dir)
            if model_dir is not None
            else settings.embedding_models_dir / self.MODEL_NAME
        )

        self.device = "cpu"
        self._model = None

    def load_model(self) -> SentenceTransformer:
        """Load the model exclusively from local files."""

        if self._model is not None:
            return self._model

        if not self.model_dir.is_dir():
            raise FileNotFoundError(
                "Local embedding model directory not found."
            )

        if not (self.model_dir / "model.safetensors").is_file():
            raise FileNotFoundError(
                "Local embedding model weights not found."
            )

        model = SentenceTransformer(
            str(self.model_dir.resolve()),
            device=self.device,
            local_files_only=True,
            trust_remote_code=False,
            model_kwargs={
                "use_safetensors": True,
            },
        )

        dimension = model.get_embedding_dimension()

        if dimension != self.EMBEDDING_DIMENSION:
            raise RuntimeError(
                "Unexpected embedding dimension."
            )

        self._model = model

        return self._model

    @property
    def max_sequence_length(self) -> int:
        """Return the model's maximum token length."""

        return self.load_model().max_seq_length

    def count_tokens(self, text: str) -> int:
        """Count tokens without truncating the input."""

        if not isinstance(text, str):
            raise ValueError("Input must be text.")

        model = self.load_model()

        tokens = model.tokenizer(
            text,
            add_special_tokens=True,
            truncation=False,
            return_attention_mask=False,
            verbose=False,
        )

        return len(tokens["input_ids"])

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """Generate normalized embeddings for multiple texts."""

        if not isinstance(texts, list):
            raise ValueError("Expected a list of texts.")

        if not texts:
            return []

        for text in texts:
            if not isinstance(text, str) or not text.strip():
                raise ValueError(
                    "Embedding input cannot be empty."
                )

        model = self.load_model()

        for index, text in enumerate(texts):
            token_count = self.count_tokens(text)

            if token_count > self.max_sequence_length:
                raise ValueError(
                    f"Text at index {index} exceeds "
                    "the embedding model token limit."
                )

        embeddings = model.encode(
            texts,
            batch_size=self.BATCH_SIZE,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        embeddings = np.asarray(
            embeddings,
            dtype=np.float32,
        )

        expected_shape = (
            len(texts),
            self.EMBEDDING_DIMENSION,
        )

        if embeddings.shape != expected_shape:
            raise RuntimeError(
                "Unexpected embedding output shape."
            )

        if not np.isfinite(embeddings).all():
            raise RuntimeError(
                "Embedding contains invalid values."
            )

        return embeddings.tolist()

    def embed_text(self, text: str) -> list[float]:
        """Generate a normalized embedding for one text."""

        return self.embed_texts([text])[0]
