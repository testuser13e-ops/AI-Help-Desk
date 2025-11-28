"""Add category column to tickets table

Revision ID: 002_add_category
Revises: 001_initial
Create Date: 2025-01-26 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '002_add_category'
down_revision: Union[str, None] = '001_initial'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add category column to tickets table
    op.add_column('tickets', sa.Column('category', sa.String(), nullable=True))


def downgrade() -> None:
    # Remove category column from tickets table
    op.drop_column('tickets', 'category')

