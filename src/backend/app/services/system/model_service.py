import httpx

from app.core.config import settings
from app.services.system.hardware_service import HardwareService
from app.services.system.inference_policy import (
    MODEL_CONTEXT_LIMITS,
    resolve_inference_policy,
    ModelCompatibilityError,
)



GIB = 1024 ** 3


class ModelService:
    """Inspect installed models without downloading anything."""

    async def get_models(self) -> dict:
        hardware_service = HardwareService()
        profile = hardware_service.get_system_profile()

        ram = profile["hardware"]["ram_gb"]
        recommendation = profile["recommendation"]
        recommended = recommendation["recommended_model"]
        supported = recommendation["supported"]
        budget = recommendation["model_memory_budget_gib"]

        async with httpx.AsyncClient(
            timeout=5,
            trust_env=False,
            follow_redirects=False,
        ) as client:
            response = await client.get(
                f"{settings.ollama_url.rstrip(chr(47))}/api/tags"
            )
            response.raise_for_status()
            installed = response.json().get("models", [])

        models = []

        for item in installed:
            name = item.get("name", "")
            size = item.get("size", 0)
            details = item.get("details") or {}

            if not name:
                continue

            size_gib = size / GIB

            remote = bool(
                item.get("remote_host")
                or item.get("remote_model")
                or name.endswith(":cloud")
                or name.endswith("-cloud")
            )

            if remote:
                compatibility = "Cloud model blocked"
                suitable = False

            elif name not in MODEL_CONTEXT_LIMITS:
                compatibility = "Model not configured for NOVA"
                suitable = False

            elif not supported:
                compatibility = "Unsupported hardware"
                suitable = False

            elif not ram or size <= 0:
                compatibility = "Unknown"
                suitable = False

            elif size_gib <= budget:
                compatibility = "Suitable"
                suitable = True

            elif size_gib <= ram * 0.75:
                compatibility = "Memory intensive"
                suitable = False

            else:
                compatibility = "Not recommended"
                suitable = False

            models.append({
                "name": name,
                "size_bytes": size,
                "size_gib": round(size_gib, 2),
                "family": details.get("family", "Unknown"),
                "parameters": details.get(
                    "parameter_size", "Unknown"
                ),
                "quantization": details.get(
                    "quantization_level", "Unknown"
                ),
                "compatibility": compatibility,
                "suitable": suitable,
                "recommended": suitable and name == recommended,
            })

        suitable_models = [
            model for model in models
            if model["suitable"]
        ]

        suitable_models.sort(
            key=lambda model: model["size_bytes"]
        )

        selected = next(
            (
                model["name"]
                for model in suitable_models
                if model["recommended"]
            ),
            None,
        )

        if selected is None and suitable_models:
            selected = suitable_models[0]["name"]

        return {
            "profile": profile,
            "models": models,
            "selected_model": selected,
            "recommended_model_installed": any(
                model["name"] == recommended
                for model in models
            ),
            "automatic_download": False,
            "context_window_limit": recommendation.get(
                "context_window"
            ),
            "memory_budget_gib": budget,
            "runtime_validated": False,
            "assessment": "preliminary",
        }


    async def get_inference_policy(
        self,
        model_name=None,
    ) -> dict:
        inventory = await self.get_models()

        selected = (
            model_name
            if model_name is not None
            else inventory["selected_model"]
        )

        if not selected:
            raise ModelCompatibilityError(
                "No compatible local model is available."
            )

        return resolve_inference_policy(
            inventory["profile"]["hardware"],
            selected,
            inventory["models"],
        )
