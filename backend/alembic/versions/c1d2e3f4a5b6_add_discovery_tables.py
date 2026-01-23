"""Add discovery tables for candidate wallets

Revision ID: c1d2e3f4a5b6
Revises: fb466b46313b
Create Date: 2026-01-23 14:39:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c1d2e3f4a5b6'
down_revision = 'fb466b46313b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create candidate_wallets table
    op.create_table('candidate_wallets',
        sa.Column('address', sa.String(), nullable=False),
        sa.Column('first_seen', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('last_seen', sa.DateTime(timezone=True), nullable=True),
        sa.Column('source', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=True),
        sa.Column('notes', sa.String(), nullable=True),
        sa.Column('cached_equity', sa.Float(), nullable=True),
        sa.Column('cached_pnl_7d', sa.Float(), nullable=True),
        sa.Column('cached_roi_7d', sa.Float(), nullable=True),
        sa.Column('cached_trade_count', sa.Integer(), nullable=True),
        sa.Column('metrics_updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('address')
    )
    op.create_index(op.f('ix_candidate_wallets_address'), 'candidate_wallets', ['address'], unique=False)
    
    # Create discovery_runs table
    op.create_table('discovery_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('run_ts', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('count_added', sa.Integer(), nullable=True),
        sa.Column('count_updated', sa.Integer(), nullable=True),
        sa.Column('data_source', sa.String(), nullable=True),
        sa.Column('notes', sa.String(), nullable=True),
        sa.Column('error', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_discovery_runs_id'), 'discovery_runs', ['id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_discovery_runs_id'), table_name='discovery_runs')
    op.drop_table('discovery_runs')
    op.drop_index(op.f('ix_candidate_wallets_address'), table_name='candidate_wallets')
    op.drop_table('candidate_wallets')
