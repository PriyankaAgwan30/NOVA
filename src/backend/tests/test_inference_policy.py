import pytest

from app.services.system.inference_policy import (
    resolve_inference_policy,
    ModelCompatibilityError,
)


MODELS = [
    {"name": "phi3:mini", "suitable": True},
    {"name": "gemma4:latest", "suitable": True},
]


@pytest.mark.parametrize(
    "ram,context",
    [
        (8, 2048),
        (16, 4096),
        (32, 4096),
        (64, 4096),
    ],
)
def test_context_limits(ram, context):
    result = resolve_inference_policy(
        {"ram_gb": ram},
        "phi3:mini",
        MODELS,
    )

    assert result["num_ctx"] == context
    assert result["parallel_requests"] == 1
    assert result["num_predict"] <= 1024


@pytest.mark.parametrize(
    "model",
    ["phi3:mini", "gemma4:latest"],
)
def test_standard_models(model):
    result = resolve_inference_policy(
        {"ram_gb": 16},
        model,
        MODELS,
    )

    assert result["model"] == model
    assert result["num_ctx"] == 4096


def test_uninstalled_model():
    with pytest.raises(ModelCompatibilityError):
        resolve_inference_policy(
            {"ram_gb": 16},
            "missing:model",
            MODELS,
        )


def test_unsuitable_model():
    with pytest.raises(ModelCompatibilityError):
        resolve_inference_policy(
            {"ram_gb": 8},
            "gemma4:latest",
            [
                {
                    "name": "gemma4:latest",
                    "suitable": False,
                }
            ],
        )


def test_unsupported_hardware():
    with pytest.raises(ModelCompatibilityError):
        resolve_inference_policy(
            {"ram_gb": 4},
            "phi3:mini",
            MODELS,
        )


def test_unconfigured_model():
    with pytest.raises(ModelCompatibilityError):
        resolve_inference_policy(
            {"ram_gb": 64},
            "unknown:model",
            [
                {
                    "name": "unknown:model",
                    "suitable": True,
                }
            ],
        )
