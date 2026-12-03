import os
import platform
import subprocess
import unicodedata

from pathlib import Path

from app.core.config import settings


MAX_SEARCH_RESULTS = 50
MAX_SEARCH_ENTRIES = 10000
MAX_SEARCH_DEPTH = 8


def workspace_directory():
    root = settings.rag_data_dir.resolve()
    workspace = root / "workspace"

    workspace.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700,
    )

    if workspace.is_symlink():
        raise ValueError("Workspace cannot be a symbolic link.")

    if not workspace.is_dir():
        raise ValueError("Invalid workspace.")

    return workspace


def validate_folder_name(name):
    name = name.strip()

    if not name or len(name) > 100:
        raise ValueError("Invalid folder name.")

    if name in {".", ".."}:
        raise ValueError("Invalid folder name.")

    if name.startswith("."):
        raise ValueError("Hidden folders are not supported.")

    if any(character in name for character in '/\\:<>|"*?'):
        raise ValueError("Invalid folder name.")

    if any(
        unicodedata.category(character).startswith("C")
        for character in name
    ):
        raise ValueError("Control characters are not allowed.")

    return name


def create_folder(name):
    name = validate_folder_name(name)
    root = workspace_directory()

    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

    fd = os.open(root, flags)

    try:
        os.mkdir(
            name,
            mode=0o700,
            dir_fd=fd,
        )
    finally:
        os.close(fd)

    return {
        "created": True,
        "path": str(root / name),
    }


def open_folder(location):
    if platform.system() != "Darwin":
        raise ValueError("Folder opening is not supported on this platform.")

    locations = {
        "desktop": Path.home() / "Desktop",
        "documents": Path.home() / "Documents",
        "downloads": Path.home() / "Downloads",
        "workspace": workspace_directory(),
    }

    path = locations.get(location)

    if path is None or not path.is_dir():
        raise ValueError("Folder is unavailable.")

    subprocess.run(
        ["/usr/bin/open", str(path)],
        shell=False,
        check=True,
        timeout=10,
        capture_output=True,
    )

    return {
        "opened": True,
        "path": str(path),
    }


def search_files(query):
    query = query.strip().casefold()

    if not query or len(query) > 100:
        raise ValueError("Invalid search query.")

    root = workspace_directory()
    results = []
    scanned = 0
    truncated = False

    for current, directories, files in os.walk(
        root,
        followlinks=False,
    ):
        current_path = Path(current)

        depth = len(
            current_path.relative_to(root).parts
        )

        directories[:] = [
            directory
            for directory in directories
            if not directory.startswith(".")
            and not (current_path / directory).is_symlink()
            and depth < MAX_SEARCH_DEPTH
        ]

        for filename in files:
            scanned += 1

            if scanned > MAX_SEARCH_ENTRIES:
                truncated = True
                break

            path = current_path / filename

            if filename.startswith(".") or path.is_symlink():
                continue

            if query not in filename.casefold():
                continue

            if not path.is_file():
                continue

            results.append({
                "name": filename,
                "path": str(path.relative_to(root)),
            })

            if len(results) >= MAX_SEARCH_RESULTS:
                truncated = True
                break

        if truncated:
            break

    return {
        "results": results,
        "count": len(results),
        "truncated": truncated,
    }
