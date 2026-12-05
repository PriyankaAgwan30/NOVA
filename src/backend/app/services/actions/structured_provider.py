import httpx

from app.core.config import settings

from app.services.actions.action_dispatcher import adapter


class StructuredActionProvider:

    MODEL = "gemma4:latest"

    async def generate(self, messages):
        action_schema = adapter.json_schema()

        definitions = action_schema.pop("$defs", {})

        schema = {
            "type": "object",
            "properties": {
                "actions": {
                    "type": "array",
                    "minItems": 0,
                    "maxItems": 5,
                    "items": action_schema,
                }
            },
            "required": ["actions"],
            "additionalProperties": False,
        }

        if definitions:
            schema["$defs"] = definitions

        payload = {
            "model": self.MODEL,
            "messages": messages,
            "stream": False,
            "think": False,
            "format": schema,
            "keep_alive": "10m",
            "options": {
                "temperature": 0,
                "num_predict": 1024,
                "num_ctx": 4096,
            },
        }

        async with httpx.AsyncClient(
            timeout=120.0,
            trust_env=False,
            follow_redirects=False,
        ) as client:

            response = await client.post(
                f"{settings.ollama_url.rstrip(chr(47))}/api/chat",
                json=payload,
            )

            response.raise_for_status()

            data = response.json()

        if data.get("done_reason") == "length":
            raise ValueError(
                "Structured response was truncated."
            )

        content = data["message"]["content"]

        if not isinstance(content, str):
            raise ValueError(
                "Invalid structured response."
            )

        return content
