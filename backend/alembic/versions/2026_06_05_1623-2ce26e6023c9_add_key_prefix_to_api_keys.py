"""add_key_prefix_to_api_keys

Revision ID: 2ce26e6023c9
Revises: cdaa52cfc05a
Create Date: 2026-06-05 16:23:38.574719

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2ce26e6023c9'
down_revision: Union[str, None] = 'cdaa52cfc05a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add key_prefix column as nullable initially
    op.add_column('api_keys', sa.Column('key_prefix', sa.String(length=8), nullable=True))
    
    # Add index on key_prefix
    op.create_index('ix_api_keys_key_prefix', 'api_keys', ['key_prefix'])
    
    # Set key_prefix to NULL for existing keys (they will need to be regenerated)
    # Existing keys will continue to work but won't benefit from the optimization
    # New keys will have the prefix set


def downgrade() -> None:
    # Remove index
    op.drop_index('ix_api_keys_key_prefix', table_name='api_keys')
    
    # Remove column
    op.drop_column('api_keys', 'key_prefix')
