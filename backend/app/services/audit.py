"""Record superuser actions in the platform audit log."""

from typing import Any

from sqlalchemy.orm import Session

from app.models import AdminAuditEvent, User


def record(
    db: Session,
    actor: User,
    action: str,
    target_type: str,
    target_id: object | None,
    summary: str,
    **details: Any,
) -> None:
    """Add an audit event to the current transaction (committed with the change itself)."""
    db.add(
        AdminAuditEvent(
            actor_id=actor.id,
            actor_email=actor.email,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            summary=summary[:500],
            details=details,
        )
    )
