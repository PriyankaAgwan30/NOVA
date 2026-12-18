import pytest

from app.services.system.hardware_policy import (
    recommend_hardware_profile,
)


@pytest.mark.parametrize(
    "ram,edition,context",
    [
        (8, "Lite", 2048),
        (12, "Lite", 2048),
        (15.99, "Lite", 2048),
        (16, "Standard", 4096),
        (24, "Standard", 4096),
        (31.99, "Standard", 4096),
        (32, "Pro", 8192),
        (48, "Pro", 8192),
        (63.99, "Pro", 8192),
        (64, "Ultra", 8192),
        (128, "Ultra", 8192),
    ],
)
def test_supported_profiles(ram, edition, context):
    result = recommend_hardware_profile(
        {"ram_gb": ram}
    )

    assert result["edition"] == edition
    assert result["context_window"] == context
    assert result["supported"] is True
    assert result["offline_required"] is True
    assert result["runtime_validated"] is False


@pytest.mark.parametrize(
    "ram",
    [
        None,
        0,
        -1,
        4,
        7.99,
        "16",
        True,
        float("nan"),
        float("inf"),
    ],
)
def test_unsupported_profiles(ram):
    result = recommend_hardware_profile(
        {"ram_gb": ram}
    )

    assert result["supported"] is False
    assert result["edition"] == "Unsupported"
    assert result["recommended_model"] is None


def test_standard_default_model():
    result = recommend_hardware_profile(
        {"ram_gb": 16}
    )

    assert result["recommended_model"] == "phi3:mini"
    assert result["model_memory_budget_gib"] == 10.4


def test_unfinalized_edition_models():
    for ram in (8, 32, 64):
        result = recommend_hardware_profile(
            {"ram_gb": ram}
        )

        assert result["recommended_model"] is None
