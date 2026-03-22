"""Initial tasks table.

Revision ID: 001
Revises:
Create Date: 2026-02-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(10), nullable=False, server_default="LOW"),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("tags", JSONB, server_default="[]"),
        sa.Column("due_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recurrence", sa.String(10), nullable=False, server_default="NONE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Create composite indexes for common query patterns
    op.create_index("idx_tasks_user_priority", "tasks", ["user_id", "priority"])
    op.create_index("idx_tasks_user_due", "tasks", ["user_id", "due_date"])


def downgrade() -> None:
    op.drop_index("idx_tasks_user_due", table_name="tasks")
    op.drop_index("idx_tasks_user_priority", table_name="tasks")
    op.drop_table("tasks")
