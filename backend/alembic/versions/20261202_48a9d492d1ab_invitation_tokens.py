"""invitation tokens

Revision ID: 48a9d492d1ab
Revises: 4543340ab3ea
Create Date: 2026-12-02 08:23:37.338694
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "48a9d492d1ab"
down_revision: str | None = "4543340ab3ea"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Invitations created before this revision had no secret link. They get a random,
    # unknown token (so they can no longer be accepted) and must be renewed by an admin.
    op.add_column("invitations", sa.Column("token_hash", sa.String(length=64), nullable=True))
    op.add_column("invitations", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        "UPDATE invitations SET expires_at = now(), "
        "token_hash = encode(sha256(gen_random_uuid()::text::bytea), 'hex')"
    )
    op.alter_column("invitations", "token_hash", nullable=False)
    op.alter_column("invitations", "expires_at", nullable=False)
    op.create_unique_constraint(op.f("uq_invitations_token_hash"), "invitations", ["token_hash"])


def downgrade() -> None:
    op.drop_constraint(op.f("uq_invitations_token_hash"), "invitations", type_="unique")
    op.drop_column("invitations", "expires_at")
    op.drop_column("invitations", "token_hash")
