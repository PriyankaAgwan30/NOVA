from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Nova"
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    ollama_url: str = "http://127.0.0.1:11434"
    model_name: str = "phi3:mini"
    temperature: float = 0.2
    max_tokens: int = 512
    timeout: int = 120
    whisper_model: str = "tiny"
    piper_voice: str = "en_US-lessac-medium"
    speech_rate: float = 1.0
    speech_volume: float = 1.0

    model_config = SettingsConfigDict(
        env_file=(".env.development", ".env.production"),
        extra="ignore",
    )


settings = Settings()
