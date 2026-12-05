
"""add document processing fields

Revision ID: 86793592326f
Revises: e93399b2d7c1
Create Date: 2026-12-01 06:50:10.759891

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '86793592326f'
down_revision: Union[str, Sequence[str], None] = 'e93399b2d7c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        'documents',
        sa.Column(
            'processing_status',
            sa.String(length=50),
            nullable=False,
            server_default='pending'
        )
    )

    # Remove the temporary database default
    op.alter_column(
        'documents',
        'processing_status',
        server_default=None
    )

    op.add_column(
        'documents',
        sa.Column('extracted_text', sa.Text(), nullable=True)
    )

    op.add_column(
        'documents',
        sa.Column('processing_error', sa.Text(), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_column('documents', 'processing_error')
    op.drop_column('documents', 'extracted_text')
    op.drop_column('documents', 'processing_status')
