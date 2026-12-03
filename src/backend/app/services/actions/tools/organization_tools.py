import os
import stat

from contextlib import contextmanager
from pathlib import PurePosixPath

from app.services.actions.tools.file_tools import (
    workspace_directory,
    validate_folder_name,
)


def validate_relative_path(value):
    if not isinstance(value, str):
        raise ValueError("Invalid workspace path.")

    if not value or len(value) > 500:
        raise ValueError("Invalid workspace path.")

    if value.startswith("/") or "\\" in value:
        raise ValueError("Only relative workspace paths are allowed.")

    parts = value.split("/")

    if len(parts) > 8:
        raise ValueError("Workspace path is too deep.")

    for part in parts:
        if validate_folder_name(part) != part:
            raise ValueError("Invalid path component.")

    return PurePosixPath(*parts)


@contextmanager
def open_workspace_directory(parts):
    flags = (
        os.O_RDONLY
        | os.O_DIRECTORY
        | os.O_NOFOLLOW
    )

    fd = os.open(workspace_directory(), flags)

    try:
        for part in parts:
            next_fd = os.open(
                part,
                flags,
                dir_fd=fd,
            )

            os.close(fd)
            fd = next_fd

        yield fd

    finally:
        os.close(fd)


def move_file(source, destination_folder):
    source = validate_relative_path(source)

    destination = validate_relative_path(
        destination_folder
    )

    with open_workspace_directory(
        source.parts[:-1]
    ) as source_fd:

        with open_workspace_directory(
            destination.parts
        ) as destination_fd:

            source_info = os.stat(
                source.name,
                dir_fd=source_fd,
                follow_symlinks=False,
            )

            if not stat.S_ISREG(source_info.st_mode):
                raise ValueError(
                    "Only regular files can be moved."
                )

            if source_info.st_nlink != 1:
                raise ValueError(
                    "Hard-linked files are not supported."
                )

            # Create destination without overwriting.
            # This requires the same filesystem.
            os.link(
                source.name,
                source.name,
                src_dir_fd=source_fd,
                dst_dir_fd=destination_fd,
                follow_symlinks=False,
            )

            destination_info = os.stat(
                source.name,
                dir_fd=destination_fd,
                follow_symlinks=False,
            )

            current_source = os.stat(
                source.name,
                dir_fd=source_fd,
                follow_symlinks=False,
            )

            expected = (
                source_info.st_dev,
                source_info.st_ino,
            )

            if (
                (
                    destination_info.st_dev,
                    destination_info.st_ino,
                ) != expected
                or (
                    current_source.st_dev,
                    current_source.st_ino,
                ) != expected
            ):
                raise RuntimeError(
                    "File changed during movement. "
                    "Inspect both locations."
                )

            try:
                os.unlink(
                    source.name,
                    dir_fd=source_fd,
                )
            except OSError as exc:
                raise RuntimeError(
                    "Destination created but source removal "
                    "failed. Inspect both locations."
                ) from exc

    return {
        "moved": True,
        "source": str(source),
        "destination": str(destination / source.name),
    }
