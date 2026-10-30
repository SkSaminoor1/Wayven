"""create_ai_conversation_tables

Revision ID: 4a1b2c3d4e5f
Revises: 3de95f9eb0c3
Create Date: 2026-10-30 12:50:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4a1b2c3d4e5f'
down_revision: Union[str, None] = '3de95f9eb0c3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. AI Conversations table
    op.create_table(
        'ai_conversations',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('session_id', sa.String(100), nullable=False),
        sa.Column('user_id', sa.String(100), nullable=True),
        sa.Column('trip_id', sa.String(36), sa.ForeignKey('trips.id', ondelete='SET NULL'), nullable=True),
        sa.Column('title', sa.String(255), nullable=False, server_default='Road Trip Consultation'),
        sa.Column('is_archived', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_ai_conversations_session_id', 'ai_conversations', ['session_id'])
    op.create_index('ix_ai_conversations_user_id', 'ai_conversations', ['user_id'])
    op.create_index('ix_ai_conversations_trip_id', 'ai_conversations', ['trip_id'])
    op.create_index('ix_ai_conversations_expires_at', 'ai_conversations', ['expires_at'])

    # 2. AI Messages table
    op.create_table(
        'ai_messages',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('conversation_id', sa.String(36), sa.ForeignKey('ai_conversations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('extracted_data', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_ai_messages_conversation_id', 'ai_messages', ['conversation_id'])

    # 3. AI Structured Context table
    op.create_table(
        'ai_structured_contexts',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('conversation_id', sa.String(36), sa.ForeignKey('ai_conversations.id', ondelete='CASCADE'), unique=True, nullable=False),
        sa.Column('preferences', sa.JSON(), nullable=False),
        sa.Column('last_plan_request', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 4. AI Conversation Summaries table
    op.create_table(
        'ai_conversation_summaries',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('conversation_id', sa.String(36), sa.ForeignKey('ai_conversations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('summary_text', sa.Text(), nullable=False),
        sa.Column('cutoff_message_id', sa.String(36), nullable=True),
        sa.Column('messages_summarized_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_ai_conversation_summaries_conversation_id', 'ai_conversation_summaries', ['conversation_id'])


def downgrade() -> None:
    op.drop_table('ai_conversation_summaries')
    op.drop_table('ai_structured_contexts')
    op.drop_table('ai_messages')
    op.drop_table('ai_conversations')

