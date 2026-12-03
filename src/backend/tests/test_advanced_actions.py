import asyncio

import pytest

from app.core.config import settings

from app.services.actions.action_service import (
    ActionService,
)

from app.services.actions.action_dispatcher import (
    execute_action,
    validate_plan,
)

from app.services.actions.action_planner import (
    ActionPlanner,
)


class FakePlanner:

    def __init__(self, actions):
        self.actions = actions

    async def plan(self, command):
        return self.actions


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(
        settings,
        "rag_data_dir",
        tmp_path,
    )

    root = tmp_path / "workspace"
    root.mkdir()

    return root


def folder_plan(name):
    return {
        "action": "create_folder",
        "location": "workspace",
        "name": name,
    }


def test_file_movement(workspace):
    source = workspace / "report.txt"
    source.write_text("NOVA synthetic test")

    destination = workspace / "Reports"
    destination.mkdir()

    result = execute_action({
        "action": "move_file",
        "location": "workspace",
        "source": "report.txt",
        "destination_folder": "Reports",
    })

    assert result["moved"]
    assert not source.exists()

    assert (
        destination / "report.txt"
    ).read_text() == "NOVA synthetic test"


def test_move_overwrite_blocked(workspace):
    source = workspace / "report.txt"
    source.write_text("Source")

    destination = workspace / "Reports"
    destination.mkdir()

    existing = destination / "report.txt"
    existing.write_text("Existing")

    with pytest.raises(FileExistsError):
        execute_action({
            "action": "move_file",
            "location": "workspace",
            "source": "report.txt",
            "destination_folder": "Reports",
        })

    assert source.read_text() == "Source"
    assert existing.read_text() == "Existing"


def test_symlink_destination_blocked(workspace):
    source = workspace / "report.txt"
    source.write_text("Source")

    outside = workspace.parent / "outside"
    outside.mkdir()

    (workspace / "link").symlink_to(
        outside,
        target_is_directory=True,
    )

    with pytest.raises(OSError):
        execute_action({
            "action": "move_file",
            "location": "workspace",
            "source": "report.txt",
            "destination_folder": "link",
        })

    assert source.exists()
    assert not (outside / "report.txt").exists()


def test_plan_limit():
    with pytest.raises(ValueError):
        validate_plan([
            folder_plan(str(index))
            for index in range(6)
        ])


def test_approval_required(workspace):
    service = ActionService(
        FakePlanner([folder_plan("Approved")])
    )

    proposal = asyncio.run(
        service.propose("Create folder")
    )

    assert proposal["status"] == "awaiting_confirmation"
    assert not (workspace / "Approved").exists()

    result = service.confirm(
        proposal["action_id"],
        True,
    )

    assert result["success"]
    assert (workspace / "Approved").is_dir()


def test_cancellation(workspace):
    service = ActionService(
        FakePlanner([folder_plan("Cancelled")])
    )

    proposal = asyncio.run(
        service.propose("Create folder")
    )

    result = service.confirm(
        proposal["action_id"],
        False,
    )

    assert result["status"] == "cancelled"
    assert not (workspace / "Cancelled").exists()


def test_approval_replay(workspace):
    service = ActionService(
        FakePlanner([folder_plan("Once")])
    )

    proposal = asyncio.run(
        service.propose("Create folder")
    )

    action_id = proposal["action_id"]

    assert service.confirm(action_id, True)["success"]

    assert (
        service.confirm(action_id, True)["status"]
        == "blocked"
    )


def test_expired_approval(workspace):
    service = ActionService(
        FakePlanner([folder_plan("Expired")])
    )

    proposal = asyncio.run(
        service.propose("Create folder")
    )

    action_id = proposal["action_id"]

    service.pending[action_id]["expires_at"] = 0

    assert (
        service.confirm(action_id, True)["status"]
        == "expired"
    )

    assert not (workspace / "Expired").exists()


def test_multi_step_execution(workspace):
    service = ActionService(
        FakePlanner([
            folder_plan("First"),
            folder_plan("Second"),
        ])
    )

    proposal = asyncio.run(
        service.propose("Create two folders")
    )

    result = service.confirm(
        proposal["action_id"],
        True,
    )

    assert result["success"]
    assert len(result["results"]) == 2
    assert (workspace / "First").is_dir()
    assert (workspace / "Second").is_dir()


def test_stop_after_failure(workspace):
    service = ActionService(
        FakePlanner([
            folder_plan("First"),
            folder_plan("First"),
            folder_plan("NeverCreated"),
        ])
    )

    proposal = asyncio.run(
        service.propose("Create folders")
    )

    result = service.confirm(
        proposal["action_id"],
        True,
    )

    assert result["status"] == "partial"
    assert len(result["results"]) == 1
    assert not (workspace / "NeverCreated").exists()


def test_unsafe_plan_blocked(workspace):
    service = ActionService(
        FakePlanner([{
            "action": "execute_shell",
            "command": "ls",
        }])
    )

    result = asyncio.run(
        service.propose("Run command")
    )

    assert result["status"] == "blocked"


def test_direct_planner():
    planner = ActionPlanner()

    result = asyncio.run(
        planner.plan("Open Calculator")
    )

    assert result == [{
        "action": "open_application",
        "application": "calculator",
    }]
