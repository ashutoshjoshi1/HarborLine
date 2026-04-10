"""Shared FastAPI dependencies: auth, workspace lookup, pagination."""

from __future__ import annotations

from typing import Annotated, Iterator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from harborline.core.security import decode_access_token
from harborline.db import get_session
from harborline.db.models import User, Workspace, WorkspaceMember

SessionDep = Annotated[Session, Depends(get_session)]


def current_user(
    session: SessionDep,
    authorization: str | None = Header(default=None),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token)
    except Exception as exc:  # pragma: no cover - JWT lib raises many subclasses
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token") from exc
    user = session.get(User, payload.get("sub"))
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid user")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_workspace(
    workspace_id: str,
    session: SessionDep,
    user: CurrentUser,
) -> Workspace:
    workspace = session.get(Workspace, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="workspace not found")
    membership = (
        session.query(WorkspaceMember)
        .filter_by(workspace_id=workspace.id, user_id=user.id)
        .one_or_none()
    )
    if membership is None and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="workspace access denied")
    return workspace


WorkspaceDep = Annotated[Workspace, Depends(require_workspace)]
