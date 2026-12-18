import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from app.services.llm.providers.ollama_provider import (
    OllamaProvider,
)
from app.services.system.inference_policy import (
    ModelCompatibilityError,
)


def make_provider():
    return OllamaProvider(
        base_url="http://127.0.0.1:11435",
        model_name="phi3:mini",
        temperature=0.3,
        max_tokens=1024,
        timeout=120,
        context_window=4096,
    )


def test_lite_context_enforced():
    provider = make_provider()

    with patch(
        "app.services.system.model_service."
        "ModelService.get_inference_policy",
        new_callable=AsyncMock,
    ) as resolver:
        resolver.return_value = {
            "num_ctx": 2048,
            "num_predict": 512,
        }

        options = asyncio.run(
            provider._options("phi3:mini")
        )

        assert options["num_ctx"] == 2048
        assert options["num_predict"] == 512

        resolver.assert_awaited_once_with("phi3:mini")


def test_configured_limits_preserved():
    provider = make_provider()

    with patch(
        "app.services.system.model_service."
        "ModelService.get_inference_policy",
        new_callable=AsyncMock,
    ) as resolver:
        resolver.return_value = {
            "num_ctx": 8192,
            "num_predict": 2048,
        }

        options = asyncio.run(
            provider._options("phi3:mini")
        )

        assert options["num_ctx"] == 4096
        assert options["num_predict"] == 1024


def test_incompatible_model_blocks_generation():
    provider = make_provider()

    with patch(
        "app.services.system.model_service."
        "ModelService.get_inference_policy",
        new_callable=AsyncMock,
    ) as resolver:
        resolver.side_effect = ModelCompatibilityError(
            "Incompatible model"
        )

        with patch.object(provider, "_client") as client:
            with pytest.raises(ModelCompatibilityError):
                asyncio.run(
                    provider.generate(
                        "Hello",
                        model="gemma4:latest",
                    )
                )

            client.assert_not_called()
