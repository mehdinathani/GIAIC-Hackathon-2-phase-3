"""Add performance indexes.

Revision ID: 002
Revises: 001
Create Date: 2026-02-05
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Index for filtering completed tasks per user
    op.create_index(
        "idx_tasks_user_completed",
        "tasks",
        ["user_id", "completed"],
    )

    # Index for created_at sorting (default sort)
    op.create_index(
        "idx_tasks_user_created",
        "tasks",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("idx_tasks_user_created", table_name="tasks")
    op.drop_index("idx_tasks_user_completed", table_name="tasks")
