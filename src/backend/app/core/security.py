from typing import Optional

from fastapi import HTTPException, Request, status


def ensure_allowed_origin(origin: Optional[str]) -> None:
    if origin is None:
        return
    allowed = {"http://localhost:3000", "http://127.0.0.1:3000"}
    if origin not in allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Origin not allowed")
