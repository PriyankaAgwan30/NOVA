"""Conservative inference limits for local NOVA models."""

from app.services.system.hardware_policy import (
    recommend_hardware_profile,
)


MODEL_CONTEXT_LIMITS = {
    "phi3:mini": 4096,
    "gemma4:latest": 4096,
}


class ModelCompatibilityError(ValueError):
    """Model cannot be used under the current hardware policy."""


def resolve_inference_policy(
    hardware,
    model_name,
    installed_models,
):
    profile = recommend_hardware_profile(hardware)

    if not profile["supported"]:
        raise ModelCompatibilityError(
            "This computer does not meet NOVA's "
            "preliminary memory requirements."
        )

    model = next(
        (
            item for item in installed_models
            if item.get("name") == model_name
        ),
        None,
    )

    if model is None:
        raise ModelCompatibilityError(
            "The selected model is not installed."
        )

    if model.get("suitable") is not True:
        raise ModelCompatibilityError(
            "The selected model is not recommended "
            "for this computer."
        )

    model_limit = MODEL_CONTEXT_LIMITS.get(model_name)

    if model_limit is None:
        raise ModelCompatibilityError(
            "This model has no configured inference policy."
        )

    context_window = min(
        profile["context_window"],
        model_limit,
    )

    return {
        "model": model_name,
        "hardware_profile": profile["edition"],
        "num_ctx": context_window,
        "num_predict": min(1024, context_window // 4),
        "parallel_requests": 1,
        "runtime_validated": False,
    }
