
from typing import List, Optional

from app.core.config import settings
from app.services.llm.providers.ollama_provider import OllamaProvider


class LLMService:

    def __init__(
        self,
        provider: Optional[OllamaProvider] = None,
    ):
        self.provider = provider or OllamaProvider(
            base_url=settings.ollama_url,
            model_name=settings.model_name,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            timeout=settings.timeout,
            context_window=settings.context_window,
        )

    async def generate_response(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:
        return await self.provider.generate(message, model=model)

    async def chat_response(
        self,
        messages: List[dict],
        model: Optional[str] = None,
    ) -> str:
        return await self.provider.chat(messages, model=model)

    async def stream_response(self, message: str):
        async for token in self.provider.stream(message):
            yield token

    async def list_models(self) -> List[str]:
        return await self.provider.list_models()
