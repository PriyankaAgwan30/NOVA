import os
import stat

import pytest

from app.core.storage_security import harden_local_storage


pytestmark = pytest.mark.skipif(
    os.name != "posix",
    reason="POSIX permissions required",
)


def test_directory_permissions(tmp_path):
    root = tmp_path / "storage"
    root.mkdir(mode=0o755)

    harden_local_storage(root)

    assert stat.S_IMODE(root.stat().st_mode) == 0o700


def test_file_permissions(tmp_path):
    file = tmp_path / "private.txt"
    file.write_text("private data")
    file.chmod(0o644)

    harden_local_storage(tmp_path)

    assert stat.S_IMODE(file.stat().st_mode) == 0o600


def test_data_preserved(tmp_path):
    file = tmp_path / "memory.txt"
    file.write_text("NOVA private memory")

    harden_local_storage(tmp_path)

    assert file.read_text() == "NOVA private memory"


def test_nested_directory(tmp_path):
    nested = tmp_path / "documents"
    nested.mkdir(mode=0o755)

    file = nested / "document.txt"
    file.write_text("test")
    file.chmod(0o644)

    harden_local_storage(tmp_path)

    assert stat.S_IMODE(nested.stat().st_mode) == 0o700
    assert stat.S_IMODE(file.stat().st_mode) == 0o600


def test_symbolic_link_rejected(tmp_path):
    root = tmp_path / "storage"
    root.mkdir()

    external = tmp_path / "external.txt"
    external.write_text("external")
    external.chmod(0o644)

    (root / "link.txt").symlink_to(external)

    with pytest.raises(RuntimeError):
        harden_local_storage(root)

    assert stat.S_IMODE(external.stat().st_mode) == 0o644


def test_hard_link_rejected(tmp_path):
    root = tmp_path / "storage"
    root.mkdir()

    external = tmp_path / "external.txt"
    external.write_text("external")

    os.link(external, root / "linked.txt")

    with pytest.raises(RuntimeError):
        harden_local_storage(root)


def test_executable_preserved(tmp_path):
    file = tmp_path / "executable"
    file.write_text("test")
    file.chmod(0o755)

    harden_local_storage(tmp_path)

    assert stat.S_IMODE(file.stat().st_mode) == 0o700


def test_repeated_hardening(tmp_path):
    file = tmp_path / "private.txt"
    file.write_text("test")

    harden_local_storage(tmp_path)
    result = harden_local_storage(tmp_path)

    assert result["permissions_updated"] == 0
