
import json
import os
import re
import secrets
import subprocess
import threading
import time

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.core.config import settings


class ActionService:

    ALLOWED_APPS = {
        "calculator": "/System/Applications/Calculator.app",
        "notes": "/System/Applications/Notes.app",
        "textedit": "/System/Applications/TextEdit.app",
    }

    CONFIRMATION_TTL = 60
    MAX_PENDING = 50

    def __init__(self):
        self.pending = {}
        self.lock = threading.RLock()
        self.session_token = secrets.token_urlsafe(32)

        self.log_dir = settings.rag_data_dir / "actions"

        self.log_dir.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        self.log_file = self.log_dir / "history.jsonl"

    def log_action(self, action_id, app, status):
        record = {
            "action_id": action_id,
            "application": app,
            "status": status,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        with self.lock:
            fd = os.open(
                self.log_file,
                os.O_WRONLY | os.O_CREAT | os.O_APPEND,
                0o600,
            )

            with os.fdopen(fd, "a", encoding="utf-8") as file:
                file.write(json.dumps(record) + "\n")

    def propose(self, command):
        command = command.strip().lower()

        match = re.fullmatch(
            r"(?:please\s+)?"
            r"(?:open|launch|start)\s+"
            r"(?:the\s+)?"
            r"(calculator|notes|textedit)"
            r"(?:\s+app)?[.!]?",
            command,
        )

        if not match:
            self.log_action(None, None, "blocked")

            return {
                "success": False,
                "status": "blocked",
                "message": (
                    "Unsupported action. Nova can only "
                    "open Calculator, Notes or TextEdit."
                ),
            }

        app = match.group(1)

        if not Path(self.ALLOWED_APPS[app]).is_dir():
            return {
                "success": False,
                "status": "unavailable",
                "message": "Application is unavailable.",
            }

        action_id = str(uuid4())

        with self.lock:
            now = time.monotonic()

            self.pending = {
                key: value
                for key, value in self.pending.items()
                if value["expires_at"] > now
            }

            if len(self.pending) >= self.MAX_PENDING:
                return {
                    "success": False,
                    "status": "blocked",
                    "message": "Too many pending actions.",
                }

            self.log_action(
                action_id,
                app,
                "proposed",
            )

            self.pending[action_id] = {
                "application": app,
                "expires_at": now + self.CONFIRMATION_TTL,
            }

        return {
            "success": True,
            "status": "awaiting_confirmation",
            "action_id": action_id,
            "action": "open_application",
            "application": app,
            "risk": "low",
            "expires_in": self.CONFIRMATION_TTL,
            "message": f"Allow Nova to open {app.title()}?",
        }

    def confirm(self, action_id, approved):

        with self.lock:
            action = self.pending.pop(action_id, None)

        if action is None:
            return {
                "success": False,
                "status": "blocked",
                "message": "Unknown or already used action.",
            }

        app = action["application"]

        if time.monotonic() >= action["expires_at"]:
            self.log_action(action_id, app, "expired")

            return {
                "success": False,
                "status": "expired",
                "message": "Action confirmation expired.",
            }

        if not approved:
            self.log_action(action_id, app, "cancelled")

            return {
                "success": True,
                "status": "cancelled",
                "message": "Action cancelled.",
            }

        app_path = self.ALLOWED_APPS.get(app)

        if not app_path or not Path(app_path).is_dir():
            self.log_action(action_id, app, "blocked")

            return {
                "success": False,
                "status": "blocked",
                "message": "Application failed validation.",
            }

        self.log_action(action_id, app, "approved")

        try:
            subprocess.run(
                ["/usr/bin/open", "-a", app_path],
                shell=False,
                check=True,
                timeout=10,
                capture_output=True,
            )

        except (subprocess.SubprocessError, OSError):
            self.log_action(action_id, app, "failed")

            return {
                "success": False,
                "status": "failed",
                "message": "Unable to open application.",
            }

        self.log_action(action_id, app, "executed")

        return {
            "success": True,
            "status": "executed",
            "application": app,
            "message": f"{app.title()} launch requested successfully.",
        }

    def history(self):
        with self.lock:
            if not self.log_file.exists():
                return []

            lines = self.log_file.read_text(
                encoding="utf-8"
            ).splitlines()

            return [
                json.loads(line)
                for line in reversed(lines[-50:])
                if line.strip()
            ]
