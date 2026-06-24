"""add embedding columns

Revision ID: 9f4a1e7c5324
Revises: 001
Create Date: 2026-06-24 16:58:23.294045

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision: str = "9f4a1e7c5324"
down_revision: Union[str, Sequence[str], None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "candidates",
        sa.Column("summary_embedding", Vector(768), nullable=True),
    )
    op.add_column(
        "jobs",
        sa.Column("description_embedding", Vector(768), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("jobs", "description_embedding")
    op.drop_column("candidates", "summary_embedding")
