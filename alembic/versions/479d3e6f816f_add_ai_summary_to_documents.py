
"""add ai summary to documents

Revision ID: 479d3e6f816f
Revises: 86793592326f
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '479d3e6f816f'
down_revision: Union[str, Sequence[str], None] = '86793592326f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'documents',
        sa.Column('ai_summary', sa.Text(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('documents', 'ai_summary')
