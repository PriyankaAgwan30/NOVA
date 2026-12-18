
import json
from typing import AsyncGenerator, List, Optional
from urllib.parse import urlparse

import httpx

from app.services.system.model_service import ModelService



class OllamaProvider:

    def __init__(
        self,
        base_url: str,
        model_name: str,
        temperature: float,
        max_tokens: int,
        timeout: int,
        context_window: int = 4096,
    ):
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.context_window = context_window

        parsed_url = urlparse(self.base_url)

        if (
            parsed_url.scheme != "http"
            or parsed_url.hostname not in ("127.0.0.1", "localhost", "::1")
            or parsed_url.username
            or parsed_url.password
        ):
            raise ValueError("Nova requires a local Ollama server.")

    def _client(self):
        return httpx.AsyncClient(
            timeout=self.timeout,
            trust_env=False,
            follow_redirects=False,
        )

    async def _options(self, model_name):
        policy = await ModelService().get_inference_policy(
            model_name
        )

        return {
            "temperature": self.temperature,
            "num_predict": min(
                self.max_tokens,
                policy["num_predict"],
            ),
            "num_ctx": min(
                self.context_window,
                policy["num_ctx"],
            ),
        }

    async def generate(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:

        payload = {
            "model": model or self.model_name,
            "prompt": message,
            "stream": False,
            "options": await self._options(model or self.model_name),
            "keep_alive": "10m",
        }

        if payload["model"].startswith("gemma4:"):
            payload["think"] = False

        async with self._client() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        result = data.get("response", "").strip()

        if not result:
            raise RuntimeError("The local model returned an empty response.")

        return result

    async def chat(
        self,
        messages: List[dict],
        model: Optional[str] = None,
    ) -> str:

        payload = {
            "model": model or self.model_name,
            "messages": messages,
            "stream": False,
            "options": await self._options(model or self.model_name),
            "keep_alive": "10m",
        }

        if payload["model"].startswith("gemma4:"):
            payload["think"] = False

        async with self._client() as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        result = data.get("message", {}).get("content", "").strip()

        if not result:
            raise RuntimeError("The local model returned an empty response.")

        return result

    async def stream(
        self,
        message: str,
    ) -> AsyncGenerator[str, None]:

        payload = {
            "model": self.model_name,
            "prompt": message,
            "stream": True,
            "options": await self._options(self.model_name),
            "keep_alive": "10m",
        }

        if payload["model"].startswith("gemma4:"):
            payload["think"] = False

        async with self._client() as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json=payload,
            ) as response:

                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line:
                        continue

                    data = json.loads(line)

                    if data.get("error"):
                        raise RuntimeError("Local model generation failed.")

                    token = data.get("response", "")

                    if token:
                        yield token

    async def list_models(self) -> List[str]:

        async with self._client() as client:
            response = await client.get(
                f"{self.base_url}/api/tags"
            )
            response.raise_for_status()
            data = response.json()

        return [
            model["name"]
            for model in data.get("models", [])
            if model.get("name")
        ]
