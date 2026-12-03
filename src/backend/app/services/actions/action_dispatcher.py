import platform
import subprocess

from pathlib import Path
from typing import Annotated, Union

from pydantic import Field, TypeAdapter

from app.schemas.action import (
    OpenApplicationAction,
    SystemInformationAction,
    OpenFolderAction,
    CreateFolderAction,
    SearchFilesAction,
    MoveFileAction,
)

from app.services.actions.tools.system_tools import (
    get_system_information,
)

from app.services.actions.tools.file_tools import (
    create_folder,
    open_folder,
    search_files,
    validate_folder_name,
)

from app.services.actions.tools.organization_tools import (
    move_file,
    validate_relative_path,
)


ALLOWED_APPS = {
    "calculator": "/System/Applications/Calculator.app",
    "notes": "/System/Applications/Notes.app",
    "textedit": "/System/Applications/TextEdit.app",
}


ActionPlan = Annotated[
    Union[
        OpenApplicationAction,
        SystemInformationAction,
        OpenFolderAction,
        CreateFolderAction,
        SearchFilesAction,
        MoveFileAction,
    ],
    Field(discriminator="action"),
]

adapter = TypeAdapter(ActionPlan)

plan_adapter = TypeAdapter(
    Annotated[
        list[ActionPlan],
        Field(min_length=1, max_length=5),
    ]
)


def validate_action(payload):
    action = adapter.validate_python(payload)

    if isinstance(action, CreateFolderAction):
        action.name = validate_folder_name(action.name)

    if isinstance(action, MoveFileAction):
        validate_relative_path(action.source)
        validate_relative_path(action.destination_folder)

    if isinstance(action, SearchFilesAction):
        action.query = action.query.strip()

        if not action.query:
            raise ValueError("Empty search query.")

    return action.model_dump()


def validate_plan(payload):
    actions = plan_adapter.validate_python(payload)

    return [
        validate_action(action.model_dump())
        for action in actions
    ]


def execute_action(payload):
    plan = validate_action(payload)
    action = plan["action"]

    if action == "open_application":
        if platform.system() != "Darwin":
            raise ValueError("Unsupported platform.")

        app = ALLOWED_APPS[plan["application"]]

        if not Path(app).is_dir():
            raise ValueError("Application unavailable.")

        subprocess.run(
            ["/usr/bin/open", "-a", app],
            shell=False,
            check=True,
            capture_output=True,
            timeout=10,
        )

        return {
            "launch_requested": True,
            "application": plan["application"],
        }

    if action == "system_information":
        return get_system_information(plan["resource"])

    if action == "open_folder":
        return open_folder(plan["location"])

    if action == "create_folder":
        return create_folder(plan["name"])

    if action == "search_files":
        return search_files(plan["query"])

    if action == "move_file":
        return move_file(
            plan["source"],
            plan["destination_folder"],
        )

    raise ValueError("Unsupported action.")
