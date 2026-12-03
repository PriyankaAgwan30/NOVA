import json
import os
import secrets
import threading
import time

from datetime import datetime, timezone
from uuid import uuid4

from app.core.config import settings

from app.services.actions.action_planner import (
    ActionPlanner,
)

from app.services.actions.action_dispatcher import (
    validate_plan,
    execute_action,
)


class ActionService:

    CONFIRMATION_TTL = 120
    MAX_PENDING = 50

    def __init__(self, planner=None):
        self.pending = {}
        self.lock = threading.RLock()
        self.execution_lock = threading.Lock()

        self.planner = planner or ActionPlanner()

        self.session_token = (
            os.environ.get("NOVA_ACTION_TOKEN")
            or secrets.token_urlsafe(32)
        )

        self.log_dir = settings.rag_data_dir / "actions"

        self.log_dir.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        self.log_file = self.log_dir / "history.jsonl"

    def log_action(self, action_id, action, status):
        record = {
            "action_id": action_id,
            "action": action,
            "status": status,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        with self.lock:
            fd = os.open(
                self.log_file,
                os.O_WRONLY
                | os.O_CREAT
                | os.O_APPEND
                | os.O_NOFOLLOW,
                0o600,
            )

            with os.fdopen(
                fd,
                "a",
                encoding="utf-8",
            ) as file:
                os.fchmod(file.fileno(), 0o600)

                file.write(
                    json.dumps(record) + "\n"
                )

    async def propose(self, command):
        try:
            actions = await self.planner.plan(command)

            if not actions:
                raise ValueError("Unsupported request.")

            actions = validate_plan(actions)

        except Exception:
            self.log_action(None, "planning", "blocked")

            return {
                "success": False,
                "status": "blocked",
                "message": (
                    "Unable to prepare a supported action. "
                    "Use an explicit command and workspace paths."
                ),
            }

        action_id = str(uuid4())

        modifying = any(
            action["action"] in {
                "create_folder",
                "move_file",
            }
            for action in actions
        )

        risk = "medium" if modifying else "low"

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
                "plan",
                "proposed",
            )

            self.pending[action_id] = {
                "actions": actions,
                "expires_at": now + self.CONFIRMATION_TTL,
            }

        return {
            "success": True,
            "status": "awaiting_confirmation",
            "action_id": action_id,
            "actions": actions,
            "risk": risk,
            "expires_in": self.CONFIRMATION_TTL,
            "message": (
                f"Review and approve {len(actions)} "
                "proposed action(s)."
            ),
        }

    def confirm(self, action_id, approved):
        with self.lock:
            pending = self.pending.pop(action_id, None)

        if pending is None:
            return {
                "success": False,
                "status": "blocked",
                "message": "Unknown or already used action.",
            }

        if time.monotonic() >= pending["expires_at"]:
            self.log_action(
                action_id, "plan", "expired"
            )

            return {
                "success": False,
                "status": "expired",
                "message": "Action confirmation expired.",
            }

        if not approved:
            self.log_action(
                action_id, "plan", "cancelled"
            )

            return {
                "success": True,
                "status": "cancelled",
                "message": "Action cancelled.",
            }

        results = []

        with self.execution_lock:
            if time.monotonic() >= pending["expires_at"]:
                return {
                    "success": False,
                    "status": "expired",
                    "message": "Action expired before execution.",
                }

            try:
                actions = validate_plan(
                    pending["actions"]
                )
            except ValueError:
                return {
                    "success": False,
                    "status": "blocked",
                    "message": "Plan failed validation.",
                }

            self.log_action(
                action_id, "plan", "approved"
            )

            for index, action in enumerate(actions):
                action_type = action["action"]

                try:
                    result = execute_action(action)

                except Exception:
                    self.log_action(
                        action_id,
                        action_type,
                        "failed",
                    )

                    return {
                        "success": False,
                        "status": (
                            "partial" if results else "failed"
                        ),
                        "message": (
                            f"Step {index + 1} failed. "
                            "Remaining actions were stopped. "
                            "Inspect the workspace before retrying."
                        ),
                        "results": results,
                    }

                results.append({
                    "step": index + 1,
                    "action": action_type,
                    "data": result,
                })

                self.log_action(
                    action_id,
                    action_type,
                    "executed",
                )

        return {
            "success": True,
            "status": "executed",
            "message": (
                f"Completed {len(results)} action(s)."
            ),
            "results": results,
        }

    def history(self):
        with self.lock:
            if not self.log_file.exists():
                return []

            with self.log_file.open("rb") as file:
                file.seek(0, os.SEEK_END)

                size = file.tell()

                file.seek(max(0, size - 65536))

                lines = file.read().splitlines()

            records = []

            for line in reversed(lines):
                try:
                    record = json.loads(line)

                    if isinstance(record, dict):
                        records.append(record)

                except (ValueError, UnicodeError):
                    continue

                if len(records) >= 50:
                    break

            return records
