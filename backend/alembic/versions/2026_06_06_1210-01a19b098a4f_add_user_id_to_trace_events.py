"""add_user_id_to_trace_events

Revision ID: 01a19b098a4f
Revises: 2ce26e6023c9
Create Date: 2026-06-06 12:10:40.211745

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '01a19b098a4f'
down_revision: Union[str, None] = '2ce26e6023c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add user_id column without foreign key constraint for SQLite compatibility
    # SQLite doesn't support ALTER of constraints directly
    op.add_column('trace_events', sa.Column('user_id', sa.String(36), nullable=True, comment='User who owns this trace'))
    
    # Note: Foreign key constraint will be enforced at application level
    # For SQLite, we cannot add foreign key constraints to existing tables without batch mode
    # The model already has the ForeignKey, so new records will be validated


def downgrade() -> None:
    # Drop user_id column
    op.drop_column('trace_events', 'user_id')
