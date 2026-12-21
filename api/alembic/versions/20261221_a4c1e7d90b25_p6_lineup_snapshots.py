"""p6 lineup_snapshots: a history of each lineup and the calls the app made on it (ADR-156)

Revision ID: a4c1e7d90b25
Revises: 3f8a6d2c4e17
Create Date: 2026-12-21 18:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'a4c1e7d90b25'
down_revision: Union[str, Sequence[str], None] = '3f8a6d2c4e17'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'lineup_snapshots',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('team_id', sa.Integer(), nullable=False),
        sa.Column('week', sa.Integer(), nullable=False),
        sa.Column('taken_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('starters', postgresql.JSONB(), nullable=False),
        sa.Column('calls', postgresql.JSONB(), nullable=False),
        sa.Column('locked', postgresql.JSONB(), nullable=False),
        sa.ForeignKeyConstraint(['team_id'], ['teams.id'], name=op.f('fk_lineup_snapshots_team_id_teams'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lineup_snapshots')),
    )
    op.create_index('ix_lineup_snapshots_team_week', 'lineup_snapshots', ['team_id', 'week'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_lineup_snapshots_team_week', table_name='lineup_snapshots')
    op.drop_table('lineup_snapshots')
