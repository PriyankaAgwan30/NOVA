from typing import List, Optional

from app.core.config import settings
from app.services.llm.providers.ollama_provider import OllamaProvider


class LLMService:
    def __init__(self, provider: Optional[OllamaProvider] = None):
        self.provider = provider or OllamaProvider(
            base_url=settings.ollama_url,
            model_name=settings.model_name,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            timeout=settings.timeout,
        )

    async def generate_response(self, message: str) -> str:
        return await self.provider.generate(message)

    async def stream_response(self, message: str):
        async for token in self.provider.stream(message):
            yield token

    async def list_models(self) -> List[str]:
        return await self.provider.list_models()
