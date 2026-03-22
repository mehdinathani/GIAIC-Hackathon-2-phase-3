"""Models for Todo Application - Phase II with SQLModel persistence + Phase III AI Chat."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator
from sqlmodel import SQLModel, Field as SQLField
from sqlalchemy import Column, Index, JSON


class PriorityEnum(str, Enum):
    """Priority levels for tasks."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class RecurrenceEnum(str, Enum):
    """Recurrence rules for tasks."""

    NONE = "NONE"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"


class MessageRole(str, Enum):
    """Roles for chat messages."""

    USER = "user"
    ASSISTANT = "assistant"


# =============================================================================
# DTOs (Pure Pydantic - preserved from Phase I with validation)
# =============================================================================


class TaskCreate(BaseModel):
    """Data transfer object for creating new tasks."""

    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    priority: PriorityEnum = Field(default=PriorityEnum.LOW)
    tags: list[str] = Field(default_factory=list)
    due_date: datetime | None = Field(default=None)
    recurrence: RecurrenceEnum = Field(default=RecurrenceEnum.NONE)

    @field_validator("title")
    @classmethod
    def title_must_not_be_empty(cls, v: str) -> str:
        """Validate that title is not empty after stripping whitespace."""
        stripped = v.strip()
        if not stripped:
            raise ValueError("Title cannot be empty")
        return stripped

    @field_validator("tags")
    @classmethod
    def tags_must_start_with_hash(cls, tags: list[str]) -> list[str]:
        """Validate that each tag starts with a '#'."""
        for tag in tags:
            if not tag.startswith("#"):
                raise ValueError(f"Tag '{tag}' must start with '#'")
        return tags


class TaskUpdate(BaseModel):
    """Data transfer object for updating existing tasks."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    completed: bool | None = Field(default=None)
    priority: PriorityEnum | None = Field(default=None)
    tags: list[str] | None = Field(default=None)
    due_date: datetime | None = Field(default=None)
    recurrence: RecurrenceEnum | None = Field(default=None)

    @field_validator("title")
    @classmethod
    def title_must_not_be_empty_if_provided(cls, v: str | None) -> str | None:
        """Validate that title is not empty after stripping whitespace if provided."""
        if v is not None:
            stripped = v.strip()
            if not stripped:
                raise ValueError("Title cannot be empty")
            return stripped
        return v

    @field_validator("tags")
    @classmethod
    def tags_must_start_with_hash_if_provided(cls, tags: list[str] | None) -> list[str] | None:
        """Validate that each tag starts with a '#' if provided."""
        if tags is not None:
            for tag in tags:
                if not tag.startswith("#"):
                    raise ValueError(f"Tag '{tag}' must start with '#'")
        return tags


# =============================================================================
# Domain Model (SQLModel - database entity)
# =============================================================================


class Task(SQLModel, table=True):
    """Task entity with database persistence.

    Evolved from Phase I Pydantic model with:
    - user_id for multi-tenant isolation
    - table=True for SQLAlchemy mapping
    - updated_at for modification tracking
    """

    __tablename__ = "tasks"

    id: Optional[int] = SQLField(default=None, primary_key=True)
    user_id: str = SQLField(index=True, description="Owner's ID from JWT")
    title: str = SQLField(min_length=1, max_length=255)
    description: Optional[str] = SQLField(default=None, max_length=1000)
    completed: bool = SQLField(default=False)
    priority: PriorityEnum = SQLField(default=PriorityEnum.LOW)
    tags: list[str] = SQLField(default_factory=list, sa_column=Column(JSON, default=[]))
    due_date: Optional[datetime] = SQLField(default=None)
    recurrence: RecurrenceEnum = SQLField(default=RecurrenceEnum.NONE)
    created_at: datetime = SQLField(default_factory=datetime.utcnow)
    updated_at: datetime = SQLField(default_factory=datetime.utcnow)

    model_config = {"frozen": False}


class Message(SQLModel, table=True):
    """Chat message entity for conversation history persistence."""

    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_message_user_created", "user_id", "created_at"),
    )

    id: Optional[int] = SQLField(default=None, primary_key=True)
    user_id: str = SQLField(index=True)
    role: MessageRole = SQLField()
    content: str = SQLField()
    tool_calls: Optional[list[dict[str, Any]]] = SQLField(
        default=None, sa_column=Column(JSON, nullable=True)
    )
    tool_results: Optional[list[dict[str, Any]]] = SQLField(
        default=None, sa_column=Column(JSON, nullable=True)
    )
    created_at: datetime = SQLField(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"frozen": False}


# =============================================================================
# Response Models (API responses)
# =============================================================================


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

    model_config = {"from_attributes": True}

    @classmethod
    def from_task(cls, task: Task) -> "TaskResponse":
        """Create response from Task entity with computed fields."""
        is_overdue = False
        if not task.completed and task.due_date:
            due = task.due_date if task.due_date.tzinfo else task.due_date.replace(tzinfo=timezone.utc)
            is_overdue = due < datetime.now(timezone.utc)

        return cls(
            id=task.id,
            user_id=task.user_id,
            title=task.title,
            description=task.description,
            priority=task.priority,
            completed=task.completed,
            tags=task.tags,
            due_date=task.due_date,
            recurrence=task.recurrence,
            created_at=task.created_at,
            updated_at=task.updated_at,
            is_overdue=is_overdue,
        )


class TaskListResponse(BaseModel):
    """API response for task list with pagination."""

    tasks: list[TaskResponse]
    total: int
    page: int = 1
    per_page: int = 50


# =============================================================================
# Chat DTOs (Phase III - AI Chatbot)
# =============================================================================


class ChatRequest(BaseModel):
    """Request model for sending a chat message."""

    message: str = Field(..., min_length=1, max_length=10000)


class ToolCallResult(BaseModel):
    """Result of a single MCP tool call made by the AI."""

    tool: str
    args: dict[str, Any]
    result: dict[str, Any]


class ChatResponse(BaseModel):
    """Response from the AI chat endpoint."""

    reply: str
    tool_calls_made: list[ToolCallResult] = Field(default_factory=list)


class MessageResponse(BaseModel):
    """API response for a single chat message."""

    id: int
    role: MessageRole
    content: str
    tool_calls_made: list[ToolCallResult] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_message(cls, msg: Message) -> "MessageResponse":
        """Create response from Message entity."""
        tool_calls = None
        if msg.tool_calls:
            tool_calls = [ToolCallResult(**tc) for tc in msg.tool_calls]
        return cls(
            id=msg.id,
            role=msg.role,
            content=msg.content,
            tool_calls_made=tool_calls,
            created_at=msg.created_at,
        )


class MessageListResponse(BaseModel):
    """API response for chat message history."""

    messages: list[MessageResponse]
    count: int
