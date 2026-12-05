import os
import stat
from pathlib import Path


def harden_local_storage(root: Path) -> dict:
    root = Path(root)

    result = {
        "files": 0,
        "directories": 0,
        "permissions_updated": 0,
    }

    if os.name != "posix":
        raise RuntimeError(
            "POSIX storage protection is unavailable."
        )

    root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def protect(path: Path):
        info = path.lstat()

        if stat.S_ISLNK(info.st_mode):
            raise RuntimeError(
                "Symbolic link found in local storage."
            )

        if info.st_uid != os.getuid():
            raise RuntimeError(
                "Unexpected local storage ownership."
            )

        if stat.S_ISDIR(info.st_mode):
            target = 0o700
            result["directories"] += 1

        elif stat.S_ISREG(info.st_mode):
            if info.st_nlink != 1:
                raise RuntimeError(
                    "Hard-linked storage file detected."
                )

            target = 0o600 | (
                stat.S_IMODE(info.st_mode) & 0o100
            )
            result["files"] += 1

        else:
            raise RuntimeError(
                "Unsupported local storage entry."
            )

        if stat.S_IMODE(info.st_mode) != target:
            os.chmod(
                path,
                target,
                follow_symlinks=False,
            )
            result["permissions_updated"] += 1

    def walk_error(error):
        raise error

    protect(root)

    for current, dirs, files in os.walk(
        root,
        followlinks=False,
        onerror=walk_error,
    ):
        for name in dirs + files:
            protect(Path(current) / name)

    return result
