import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Invitation, Membership, Organization, User

INVITATION_TTL = timedelta(days=14)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == normalize_email(email)))


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue_invitation_token(inv: Invitation) -> str:
    """(Re)generate the secret link token of an invitation and reset its expiry."""
    token = secrets.token_urlsafe(32)
    inv.token_hash = hash_token(token)
    inv.expires_at = datetime.now(UTC) + INVITATION_TTL
    return token


def accept_invitation(db: Session, user: User, token: str) -> Membership | None:
    """Join the invitation's organization if the token is valid, unexpired and addressed to
    this user's email. Returns the membership, or None when the invitation cannot be used."""
    inv = db.scalar(select(Invitation).where(Invitation.token_hash == hash_token(token)))
    if inv is None or inv.expires_at <= datetime.now(UTC) or inv.email != user.email:
        return None
    membership = db.scalar(
        select(Membership).where(
            Membership.organization_id == inv.organization_id, Membership.user_id == user.id
        )
    )
    if membership is None:
        membership = Membership(organization_id=inv.organization_id, user_id=user.id, role=inv.role)
        db.add(membership)
    db.delete(inv)
    db.flush()
    return membership


def create_organization(db: Session, owner: User, name: str) -> Organization:
    org = Organization(name=name.strip(), sectors=[])
    db.add(org)
    db.flush()
    db.add(Membership(organization_id=org.id, user_id=owner.id, role="owner"))
    return org
