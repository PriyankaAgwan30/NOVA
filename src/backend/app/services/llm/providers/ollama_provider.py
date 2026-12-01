import asyncio
import json
from typing import AsyncGenerator, List

import httpx


class OllamaProvider:
    def __init__(self, base_url: str, model_name: str, temperature: float, max_tokens: int, timeout: int):
        self.base_url = base_url.rstrip('/')
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self._client = httpx.AsyncClient(timeout=timeout)

    async def generate(self, message: str) -> str:
        payload = {
            "model": self.model_name,
            "prompt": message,
            "stream": False,
            "temperature": self.temperature,
            "num_predict": self.max_tokens,
        }
        response = await self._client.post(f"{self.base_url}/api/generate", json=payload)
        response.raise_for_status()
        data = response.json()
        return data.get("response", "")

    async def stream(self, message: str) -> AsyncGenerator[str, None]:
        payload = {
            "model": self.model_name,
            "prompt": message,
            "stream": True,
            "temperature": self.temperature,
            "num_predict": self.max_tokens,
        }
        async with self._client.stream("POST", f"{self.base_url}/api/generate", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                token = data.get("response", "")
                if token:
                    yield token

    async def list_models(self) -> List[str]:
        response = await self._client.get(f"{self.base_url}/api/tags")
        response.raise_for_status()
        data = response.json()
        return [model.get("name", "") for model in data.get("models", []) if model.get("name")]
