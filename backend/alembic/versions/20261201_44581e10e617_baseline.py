"""baseline

Revision ID: 44581e10e617
Revises:
Create Date: 2026-12-01 13:43:03.954127
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "44581e10e617"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
