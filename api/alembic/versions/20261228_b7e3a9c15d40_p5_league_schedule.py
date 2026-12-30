"""P5: the league schedule, and each team's points scored and division.

Revision ID: b7e3a9c15d40
Revises: a4c1e7d90b25
Create Date: 2026-12-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'b7e3a9c15d40'
down_revision: Union[str, Sequence[str], None] = 'a4c1e7d90b25'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'league_schedule',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('league_id', sa.Integer(), nullable=False),
        sa.Column('week', sa.Integer(), nullable=False),
        sa.Column('home_team_id', sa.Integer(), nullable=False),
        sa.Column('away_team_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['away_team_id'], ['teams.id'], name=op.f('fk_league_schedule_away_team_id_teams'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['home_team_id'], ['teams.id'], name=op.f('fk_league_schedule_home_team_id_teams'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['league_id'], ['leagues.id'], name=op.f('fk_league_schedule_league_id_leagues'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_league_schedule')),
        sa.UniqueConstraint('league_id', 'week', 'home_team_id', name=op.f('uq_league_schedule_league_id_week_home_team_id')),
    )
    op.create_index(op.f('ix_league_schedule_league_id'), 'league_schedule', ['league_id'])
    op.add_column('teams', sa.Column('points_for', sa.Float(), server_default='0', nullable=False))
    op.add_column('teams', sa.Column('division', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('teams', 'division')
    op.drop_column('teams', 'points_for')
    op.drop_index(op.f('ix_league_schedule_league_id'), table_name='league_schedule')
    op.drop_table('league_schedule')
