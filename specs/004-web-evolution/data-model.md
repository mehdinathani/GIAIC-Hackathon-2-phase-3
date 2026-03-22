# Data Model: Web Evolution

**Feature**: 004-web-evolution
**Date**: 2026-02-05
**Status**: Complete

## Overview

This document defines the SQLModel-based data model for Phase II, evolving from the Phase I Pydantic models while preserving validation semantics and adding multi-tenant support.

---

## Database Schema

### Table: `tasks`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `SERIAL` | PRIMARY KEY | Auto-incrementing unique identifier |
| `user_id` | `VARCHAR(255)` | NOT NULL, INDEX | Owner's ID from JWT (multi-tenant key) |
| `title` | `VARCHAR(255)` | NOT NULL | Task summary (1-255 chars) |
| `description` | `TEXT` | NULL | Optional detailed description |
| `priority` | `VARCHAR(10)` | NOT NULL, DEFAULT 'LOW' | Enum: HIGH, MEDIUM, LOW |
| `completed` | `BOOLEAN` | NOT NULL, DEFAULT FALSE | Completion status |
| `tags` | `JSONB` | DEFAULT '[]' | Array of hashtag strings |
| `due_date` | `TIMESTAMP WITH TIME ZONE` | NULL | Optional deadline |
| `recurrence` | `VARCHAR(10)` | NOT NULL, DEFAULT 'NONE' | Enum: NONE, DAILY, WEEKLY |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Last modification timestamp |

**Indexes:**
- `idx_tasks_user_id` on `user_id` (B-tree) - Required for multi-tenant filtering
- `idx_tasks_user_priority` on `(user_id, priority)` - Optimize priority filtering
- `idx_tasks_user_due` on `(user_id, due_date)` - Optimize due date sorting

---

## SQLModel Definitions

### Enumerations (Preserved from Phase I)

```python
# backend/todo/models.py
from enum import Enum

class PriorityEnum(str, Enum):
    """Task priority levels with color associations."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class RecurrenceEnum(str, Enum):
    """Task recurrence patterns."""
    NONE = "NONE"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
```

### Domain Model: Task (SQLModel Table)

```python
from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional

class Task(SQLModel, table=True):
    """
    Task entity with database persistence.

    Evolved from Phase I Pydantic model with:
    - user_id for multi-tenant isolation
    - table=True for SQLAlchemy mapping
    - updated_at for modification tracking
    """
    __tablename__ = "tasks"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True, description="Owner's ID from JWT")
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None)
    priority: PriorityEnum = Field(default=PriorityEnum.LOW)
    completed: bool = Field(default=False)
    tags: list[str] = Field(default_factory=list, sa_type=JSONB)
    due_date: Optional[datetime] = Field(default=None)
    recurrence: RecurrenceEnum = Field(default=RecurrenceEnum.NONE)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "user_id": "user_abc123",
                "title": "Buy groceries",
                "priority": "MEDIUM",
                "completed": False,
                "tags": ["#shopping", "#home"],
                "due_date": "2026-02-10T00:00:00Z",
                "recurrence": "WEEKLY",
            }
        }
```

### DTOs: TaskCreate and TaskUpdate (Pure Pydantic)

```python
from pydantic import BaseModel, field_validator
from datetime import date

class TaskCreate(BaseModel):
    """
    Input model for creating tasks.
    Preserved from Phase I with validation.
    """
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    priority: PriorityEnum = PriorityEnum.LOW
    tags: list[str] = Field(default_factory=list)
    due_date: Optional[date] = None
    recurrence: RecurrenceEnum = RecurrenceEnum.NONE

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Title cannot be empty or whitespace")
        return v.strip()

    @field_validator("tags")
    @classmethod
    def tags_must_have_hashtag(cls, v: list[str]) -> list[str]:
        for tag in v:
            if not tag.startswith("#"):
                raise ValueError(f"Tag '{tag}' must start with #")
        return v


class TaskUpdate(BaseModel):
    """
    Input model for updating tasks.
    All fields optional for partial updates.
    """
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[PriorityEnum] = None
    tags: Optional[list[str]] = None
    due_date: Optional[date] = None
    recurrence: Optional[RecurrenceEnum] = None

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("Title cannot be empty or whitespace")
        return v.strip() if v else v

    @field_validator("tags")
    @classmethod
    def tags_must_have_hashtag(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        if v is not None:
            for tag in v:
                if not tag.startswith("#"):
                    raise ValueError(f"Tag '{tag}' must start with #")
        return v
```

### Response Models

```python
class TaskResponse(BaseModel):
    """API response model for a single task."""
    id: int
    user_id: str
    title: str
    description: Optional[str]
    priority: PriorityEnum
    completed: bool
    tags: list[str]
    due_date: Optional[datetime]
    recurrence: RecurrenceEnum
    created_at: datetime
    updated_at: datetime
    is_overdue: bool = False  # Computed field

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """API response for task list."""
    tasks: list[TaskResponse]
    total: int
    page: int = 1
    per_page: int = 50
```

---

## Validation Rules

| Field | Rule | Error Message |
|-------|------|---------------|
| `title` | 1-255 chars, not whitespace-only | "Title cannot be empty or whitespace" |
| `tags` | Each item starts with `#` | "Tag '{tag}' must start with #" |
| `due_date` | Valid ISO 8601 date | "Invalid date format" |
| `priority` | One of HIGH, MEDIUM, LOW | "Invalid priority value" |
| `recurrence` | One of NONE, DAILY, WEEKLY | "Invalid recurrence value" |

---

## State Transitions

### Recurrence Trigger (Preserved from Phase I)

**Event**: Task.completed changes `False` → `True`
**Condition**: Task.recurrence != NONE
**Action**:
1. Calculate `next_due = max(due_date, now) + interval`
2. Create new Task with same properties, `completed=False`, `due_date=next_due`
3. Persist both original (completed) and new task
4. Return original task to caller

```python
# Service logic preserved
def _calculate_next_due(due: datetime, recurrence: RecurrenceEnum) -> datetime:
    if recurrence == RecurrenceEnum.DAILY:
        return due + timedelta(days=1)
    elif recurrence == RecurrenceEnum.WEEKLY:
        return due + timedelta(days=7)
    return due
```

---

## Migration from Phase I

### Model Changes

| Phase I | Phase II | Migration |
|---------|----------|-----------|
| Pydantic `Task` | SQLModel `Task(table=True)` | Add SQLModel inheritance |
| No `user_id` | `user_id: str` (indexed) | Add column, required |
| No `updated_at` | `updated_at: datetime` | Add column with default |
| `id: int` | `id: Optional[int]` | Make optional for creation |

### Alembic Migration

```python
# alembic/versions/001_initial_tasks.py
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

def upgrade():
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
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
    op.create_index("idx_tasks_user_priority", "tasks", ["user_id", "priority"])
    op.create_index("idx_tasks_user_due", "tasks", ["user_id", "due_date"])

def downgrade():
    op.drop_table("tasks")
```

---

## Entity Relationships

```text
User (external, from Better Auth)
    │
    │ 1:N
    ▼
  Task
    - id (PK)
    - user_id (FK to external user)
    - title
    - description
    - priority
    - completed
    - tags
    - due_date
    - recurrence
    - created_at
    - updated_at
```

**Note**: User entity is managed by Better Auth on the frontend. The backend only stores `user_id` as a string reference extracted from JWT tokens.
