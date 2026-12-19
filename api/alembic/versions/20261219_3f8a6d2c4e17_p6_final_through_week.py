"""p6 leagues.final_through_week: the last past week synced after it ended (ADR-145)

Revision ID: 3f8a6d2c4e17
Revises: 7c3d9e2a1b50
Create Date: 2026-12-19 22:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '3f8a6d2c4e17'
down_revision: Union[str, Sequence[str], None] = '7c3d9e2a1b50'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Null for every existing league: its next sync fetches the whole season once.
    op.add_column('leagues', sa.Column('final_through_week', sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('leagues', 'final_through_week')
