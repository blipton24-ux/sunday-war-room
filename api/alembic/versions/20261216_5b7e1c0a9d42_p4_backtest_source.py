"""p4 projection source: live or backtest (ADR-087)

Revision ID: 5b7e1c0a9d42
Revises: 2d33181de630
Create Date: 2026-12-16 12:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '5b7e1c0a9d42'
down_revision: Union[str, Sequence[str], None] = '2d33181de630'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('projections', sa.Column('source', sa.String(length=16),
                                           server_default='live', nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('projections', 'source')
