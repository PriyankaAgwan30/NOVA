import os

import pytest

from app.services.privacy import privacy_service as privacy


@pytest.mark.parametrize(
    "mode,expected",
    [
        (0o600, "Owner only"),
        (0o644, "Warning"),
        (0o666, "Warning"),
    ],
)
def test_permissions(tmp_path, mode, expected):
    tmp_path.chmod(0o700)

    file = tmp_path / "private.txt"
    file.write_text("synthetic test")
    file.chmod(mode)

    result = privacy.check_permissions(tmp_path)

    assert result["status"] == expected
    assert result["checked"] == 2
    assert file.stat().st_mode & 0o777 == mode


def test_symlink(tmp_path):
    tmp_path.chmod(0o700)

    (tmp_path / "link").symlink_to("/tmp")

    result = privacy.check_permissions(tmp_path)

    assert result["status"] == "Warning"
    assert result["insecure"] == 1


def test_hardlink(tmp_path):
    tmp_path.chmod(0o700)

    file = tmp_path / "first.txt"
    file.write_text("test")
    file.chmod(0o600)

    os.link(file, tmp_path / "second.txt")

    result = privacy.check_permissions(tmp_path)

    assert result["status"] == "Warning"
    assert result["insecure"] == 2


def test_missing_directory(tmp_path):
    result = privacy.check_permissions(
        tmp_path / "missing"
    )

    assert result["status"] == "Unknown"


def test_no_token_disclosure(monkeypatch, tmp_path):
    monkeypatch.setenv("NOVA_DESKTOP_MODE", "1")
    monkeypatch.setenv("NOVA_BACKEND_TOKEN", "a" * 64)

    monkeypatch.setattr(
        privacy.settings, "rag_data_dir", tmp_path
    )

    monkeypatch.setattr(
        privacy, "check_filevault", lambda: "Unknown"
    )

    result = privacy.get_privacy_status()

    assert result["backend_authentication"] == "Configured"
    assert "a" * 64 not in str(result)


def test_offline_configuration(monkeypatch, tmp_path):
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "False")

    monkeypatch.setattr(
        privacy.settings, "rag_data_dir", tmp_path
    )

    monkeypatch.setattr(
        privacy, "check_filevault", lambda: "Unknown"
    )

    result = privacy.get_privacy_status()

    assert result["offline"]["huggingface"] is True
    assert result["offline"]["transformers"] is True
    assert result["offline"]["telemetry_disabled"] is True
    assert result["offline"]["network_enforcement"] == "Pending verification"
