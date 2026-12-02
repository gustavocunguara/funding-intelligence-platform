from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Invitation, Membership, Organization, User


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == normalize_email(email)))


def accept_pending_invitations(db: Session, user: User) -> int:
    """Turn every pending invitation for the user's email into a membership."""
    invites = db.scalars(select(Invitation).where(Invitation.email == user.email)).all()
    for inv in invites:
        exists = db.scalar(
            select(Membership).where(
                Membership.organization_id == inv.organization_id, Membership.user_id == user.id
            )
        )
        if exists is None:
            db.add(Membership(organization_id=inv.organization_id, user_id=user.id, role=inv.role))
        db.delete(inv)
    return len(invites)


def create_organization(db: Session, owner: User, name: str) -> Organization:
    org = Organization(name=name.strip(), sectors=[])
    db.add(org)
    db.flush()
    db.add(Membership(organization_id=org.id, user_id=owner.id, role="owner"))
    return org
