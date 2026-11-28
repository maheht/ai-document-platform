
"""add owner id to documents

Revision ID: 8011a36624c5
Revises: 6a87682a4902
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '8011a36624c5'
down_revision: Union[str, Sequence[str], None] = '6a87682a4902'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # 1. Add owner_id temporarily as nullable
    op.add_column(
        'documents',
        sa.Column('owner_id', sa.Integer(), nullable=True)
    )

    # 2. Create foreign key with a name
    op.create_foreign_key(
        'fk_documents_owner_id_users',
        'documents',
        'users',
        ['owner_id'],
        ['id']
    )

    # 3. Assign existing documents to user ID 2
    op.execute(
        "UPDATE documents SET owner_id = 2 WHERE owner_id IS NULL"
    )

    # 4. Make owner_id mandatory
    op.alter_column(
        'documents',
        'owner_id',
        existing_type=sa.Integer(),
        nullable=False
    )


def downgrade() -> None:

    op.drop_constraint(
        'fk_documents_owner_id_users',
        'documents',
        type_='foreignkey'
    )

    op.drop_column('documents', 'owner_id')
