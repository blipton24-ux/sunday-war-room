"""p4 players.return_date: ESPN's expected return (ADR-089)

Revision ID: 7c3d9e2a1b50
Revises: 5b7e1c0a9d42
Create Date: 2026-12-16 23:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '7c3d9e2a1b50'
down_revision: Union[str, Sequence[str], None] = '5b7e1c0a9d42'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('players', sa.Column('return_date', sa.Date(), nullable=True))
    op.add_column('players', sa.Column('return_date_at', sa.DateTime(timezone=True),
                                       nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('players', 'return_date_at')
    op.drop_column('players', 'return_date')
