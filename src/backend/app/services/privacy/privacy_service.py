import os
import stat
import subprocess
import sys

from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings


def check_filevault():
    if sys.platform != "darwin":
        return "Unsupported"

    try:
        result = subprocess.run(
            ["/usr/bin/fdesetup", "status"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )

        if result.returncode == 0:
            if "FileVault is On." in result.stdout:
                return "Enabled"

            if "FileVault is Off." in result.stdout:
                return "Disabled"

    except (OSError, subprocess.TimeoutExpired):
        pass

    return "Unknown"


def check_permissions(root):
    result = {
        "status": "Unknown",
        "checked": 0,
        "insecure": 0,
    }

    if os.name != "posix":
        return result

    def inspect(path):
        info = path.lstat()

        result["checked"] += 1

        if (
            stat.S_ISLNK(info.st_mode)
            or info.st_uid != os.getuid()
            or bool(info.st_mode & 0o077)
            or (
                stat.S_ISREG(info.st_mode)
                and info.st_nlink != 1
            )
            or not (
                stat.S_ISREG(info.st_mode)
                or stat.S_ISDIR(info.st_mode)
            )
        ):
            result["insecure"] += 1

    def raise_error(error):
        raise error

    try:
        inspect(root)

        if root.is_symlink() or not root.is_dir():
            result["status"] = "Warning"
            return result

        for directory, folders, files in os.walk(
            root,
            followlinks=False,
            onerror=raise_error,
        ):
            for name in folders + files:
                inspect(Path(directory) / name)

                if result["checked"] >= 100000:
                    result["status"] = "Incomplete"
                    return result

        result["status"] = (
            "Owner only"
            if result["insecure"] == 0
            else "Warning"
        )

    except OSError:
        pass

    return result


def get_privacy_status():
    root = settings.rag_data_dir

    base = (
        Path.home()
        / "Library"
        / "Application Support"
    )

    packaged = os.environ.get("NOVA_PACKAGED_MODE") == "1"

    vault = base / (
        "Nova-Desktop-Vault" if packaged else "Nova-Vault"
    )

    legacy = base / (
        "Nova-Desktop-Legacy" if packaged else "Nova-Demo"
    )
    key = vault / "volume.key"

    desktop = (
        os.environ.get("NOVA_DESKTOP_MODE") == "1"
    )

    mounted = (
        desktop
        and sys.platform == "darwin"
        and os.environ.get("NOVA_VAULT_ACTIVE") == "1"
        and root == vault / "mounted" / "data"
        and os.path.ismount(root.parent)
    )

    key_status = "Unknown"

    try:
        info = key.lstat()

        key_status = (
            "Protected key file"
            if (
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.getuid()
                and info.st_nlink == 1
                and not info.st_mode & 0o077
            )
            else "Warning"
        )
    except (OSError, AttributeError):
        pass

    legacy_status = "Unknown"

    try:
        if legacy.is_symlink():
            legacy_status = "Warning"
        elif not legacy.exists():
            legacy_status = "Not detected"
        elif legacy.is_dir():
            retained = any(
                item.name != "models"
                for item in legacy.iterdir()
            )

            legacy_status = (
                "Retained"
                if retained
                else "Not detected"
            )
    except OSError:
        pass

    return {
        "checked_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "backend_authentication": (
            "Configured"
            if desktop and len(
                os.environ.get(
                    "NOVA_BACKEND_TOKEN", ""
                )
            ) == 64
            else "Not configured"
        ),

        "vault_status": (
            "Mounted"
            if mounted
            else "Not confirmed"
        ),

        "credential_status": key_status,

        "filevault": check_filevault(),

        "permissions": check_permissions(root),

        "migration": (
            "Completion marker present"
            if mounted and (
                root / ".migration-complete"
            ).is_file()
            else "Unconfirmed"
        ),

        "legacy_data": legacy_status,

        "offline": {
            "huggingface": (
                os.environ.get("HF_HUB_OFFLINE") == "1"
            ),
            "transformers": (
                os.environ.get("TRANSFORMERS_OFFLINE") == "1"
            ),
            "telemetry_disabled": (
                os.environ.get(
                    "ANONYMIZED_TELEMETRY", ""
                ).lower() == "false"
            ),
            "network_enforcement": (
                "Local runtime configured; OS isolation unverified"
                if (
                    os.environ.get("NOVA_DEDICATED_RUNTIME") == "1"
                    and os.environ.get("OLLAMA_NO_CLOUD") == "1"
                    and settings.ollama_url == "http://127.0.0.1:11435"
                )
                else "Pending verification"
            ),
        },
    }
