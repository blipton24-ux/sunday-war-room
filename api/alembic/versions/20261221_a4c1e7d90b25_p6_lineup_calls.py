"""p6 lineup_calls: the app's lineup calls, kept as they stood before kickoff (ADR-156)

Revision ID: a4c1e7d90b25
Revises: 3f8a6d2c4e17
Create Date: 2026-12-21 18:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a4c1e7d90b25'
down_revision: Union[str, Sequence[str], None] = '3f8a6d2c4e17'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'lineup_calls',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('team_id', sa.Integer(), nullable=False),
        sa.Column('week', sa.Integer(), nullable=False),
        sa.Column('slot', sa.String(length=16), nullable=False),
        sa.Column('player_in_id', sa.Integer(), nullable=False),
        sa.Column('player_out_id', sa.Integer(), nullable=True),
        sa.Column('gain', sa.Float(), nullable=False),
        sa.Column('first_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('last_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['team_id'], ['teams.id'], name=op.f('fk_lineup_calls_team_id_teams'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['player_in_id'], ['players.id'], name=op.f('fk_lineup_calls_player_in_id_players')),
        sa.ForeignKeyConstraint(['player_out_id'], ['players.id'], name=op.f('fk_lineup_calls_player_out_id_players')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lineup_calls')),
        sa.UniqueConstraint('team_id', 'week', 'player_in_id', name=op.f('uq_lineup_calls_team_id_week_player_in_id')),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('lineup_calls')
