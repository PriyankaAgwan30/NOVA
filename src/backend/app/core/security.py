from typing import Optional

from fastapi import HTTPException, status


ALLOWED_ORIGINS = frozenset({
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8000",
})


def ensure_allowed_origin(origin: Optional[str]) -> None:
    if origin is None:
        return

    if origin not in ALLOWED_ORIGINS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin not allowed",
        )
