"""Audit event recording helper."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from harborline.db.models import AuditEvent


def record_event(
    session: Session,
    *,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    workspace_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        workspace_id=workspace_id,
        payload=payload or {},
    )
    session.add(event)
    return event
