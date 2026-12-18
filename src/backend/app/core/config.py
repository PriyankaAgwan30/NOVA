
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Nova"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Local backend
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000

    # Local language model
    ollama_url: str = "http://127.0.0.1:11434"
    model_name: str = "phi3:mini"
    nova_edition: str = "standard"
    nova_rag_model: str = "phi3:mini"
    nova_action_model: str = "gemma4:latest"
    temperature: float = 0.2
    max_tokens: int = 1024
    context_window: int = 4096
    timeout: int = 120

    # Conversation configuration
    max_history_messages: int = 8

    # Voice configuration
    whisper_model: str = "small"
    piper_voice: str = "en_US-lessac-medium"
    speech_rate: float = 1.0
    speech_volume: float = 1.0

    # Local RAG configuration
    rag_data_dir: Path = (
        Path.home()
        / "Library"
        / "Application Support"
        / "Nova-Demo"
    )

    @property
    def documents_dir(self) -> Path:
        return self.rag_data_dir / "documents"

    @property
    def vectors_dir(self) -> Path:
        return self.rag_data_dir / "vectors"

    local_models_dir: Path | None = None

    @property
    def embedding_models_dir(self) -> Path:
        return self.local_models_dir or (
            self.rag_data_dir / "models"
        )

    model_config = SettingsConfigDict(
        env_file=(".env.development", ".env.production"),
        extra="ignore",
    )


settings = Settings()
