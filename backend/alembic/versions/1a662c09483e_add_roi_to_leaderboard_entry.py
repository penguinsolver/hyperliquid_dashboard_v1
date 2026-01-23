"""add_roi_to_leaderboard_entry

Revision ID: 1a662c09483e
Revises: 17d0eae002f1
Create Date: 2026-01-23 15:00:17.611443

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1a662c09483e'
down_revision: Union[str, None] = '17d0eae002f1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('leaderboard_entries', sa.Column('roi', sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column('leaderboard_entries', 'roi')
