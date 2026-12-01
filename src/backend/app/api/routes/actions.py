
import secrets

from functools import lru_cache

from fastapi import APIRouter, HTTPException, Request

from app.core.security import ensure_allowed_origin
from app.schemas.action import ActionRequest, ActionConfirmation
from app.services.actions.action_service import ActionService


router = APIRouter(
    prefix="/actions",
    tags=["Safe Computer Control"],
)


@lru_cache(maxsize=1)
def get_action_service():
    return ActionService()


def validate_origin(request: Request):
    ensure_allowed_origin(
        request.headers.get("origin")
    )


def authorize(request: Request):
    validate_origin(request)

    token = request.headers.get(
        "X-Nova-Action-Token", ""
    )

    if not secrets.compare_digest(
        token,
        get_action_service().session_token,
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid action session.",
        )


@router.get("/session")
def action_session(request: Request):
    validate_origin(request)

    return {
        "token": get_action_service().session_token,
    }


@router.post("/propose")
def propose_action(
    payload: ActionRequest,
    request: Request,
):
    authorize(request)

    return get_action_service().propose(
        payload.command
    )


@router.post("/confirm")
def confirm_action(
    payload: ActionConfirmation,
    request: Request,
):
    authorize(request)

    return get_action_service().confirm(
        str(payload.action_id),
        payload.approved,
    )


@router.get("/history")
def action_history(request: Request):
    authorize(request)

    return {
        "success": True,
        "data": get_action_service().history(),
    }
