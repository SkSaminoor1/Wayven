"""create_ai_action_proposals

Revision ID: 5b2c3d4e5f6a
Revises: 4a1b2c3d4e5f
Create Date: 2026-10-30 14:18:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5b2c3d4e5f6a'
down_revision: Union[str, None] = '4a1b2c3d4e5f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'ai_action_proposals',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('conversation_id', sa.String(36), sa.ForeignKey('ai_conversations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('trip_id', sa.String(36), sa.ForeignKey('trips.id', ondelete='CASCADE'), nullable=False),
        sa.Column('action_type', sa.String(50), nullable=False),
        sa.Column('payload', sa.JSON(), nullable=False),
        sa.Column('price_delta_inr', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('idempotency_key', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_ai_action_proposals_conversation_id', 'ai_action_proposals', ['conversation_id'])
    op.create_index('ix_ai_action_proposals_trip_id', 'ai_action_proposals', ['trip_id'])
    op.create_index('ix_ai_action_proposals_expires_at', 'ai_action_proposals', ['expires_at'])
    op.create_index('ix_ai_action_proposals_idempotency_key', 'ai_action_proposals', ['idempotency_key'])


def downgrade() -> None:
    op.drop_table('ai_action_proposals')

