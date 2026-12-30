"""P5: saved playoff and title odds (one row per team per week) and the off-season mark

Revision ID: c5d18f7a2b93
Revises: b7e3a9c15d40
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c5d18f7a2b93"
down_revision: str | None = "b7e3a9c15d40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "leagues",
        sa.Column("off_season", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("leagues", sa.Column("results_read_at", sa.DateTime(timezone=True)))
    op.create_table(
        "season_odds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("league_id", sa.Integer(), sa.ForeignKey("leagues.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("week", sa.Integer(), nullable=False),
        sa.Column("playoffs", sa.Float()),
        sa.Column("title", sa.Float()),
        sa.Column("bye", sa.Float()),
        sa.Column("expected_wins", sa.Float()),
        sa.Column("seeds", postgresql.JSONB()),
        sa.Column("games", postgresql.JSONB()),
        sa.Column("result", sa.String(8)),
        sa.Column("out_round", sa.Integer()),
        sa.Column("reason", sa.String(200)),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
        sa.UniqueConstraint("team_id", "week"),
    )  # fmt: skip
    op.create_index(op.f("ix_season_odds_league_id"), "season_odds", ["league_id"])


def downgrade() -> None:
    op.drop_table("season_odds")
    op.drop_column("leagues", "results_read_at")
    op.drop_column("leagues", "off_season")
