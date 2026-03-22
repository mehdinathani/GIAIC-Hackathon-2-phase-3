"""Repository layer for Todo Application - Phase II with SQLModel persistence."""

import json
import os
from datetime import datetime, timezone
from typing import Protocol, Optional
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, col

from todo.models import Message, MessageRole, PriorityEnum, RecurrenceEnum, Task, TaskUpdate


class ITaskRepository(Protocol):
    """Protocol defining the repository interface for task storage.

    Phase II: All methods now require user_id for multi-tenant isolation.
    """

    async def add(
        self,
        user_id: str,
        title: str,
        description: str | None = None,
        priority: PriorityEnum = PriorityEnum.LOW,
        tags: list[str] | None = None,
        due_date: datetime | None = None,
        recurrence: RecurrenceEnum = RecurrenceEnum.NONE,
    ) -> Task:
        """Create a new task for the specified user."""
        ...

    async def get(self, user_id: str, task_id: int) -> Task | None:
        """Retrieve a task by ID, only if owned by user."""
        ...

    async def get_all(
        self,
        user_id: str,
        filter_priority: PriorityEnum | None = None,
        filter_tag: str | None = None,
        filter_status: bool | None = None,
        search_query: str | None = None,
        sort_by: str | None = None,
    ) -> list[Task]:
        """Return all tasks for user with optional filtering and sorting."""
        ...

    async def update(self, user_id: str, task_id: int, data: TaskUpdate) -> Task | None:
        """Update task fields, only if owned by user."""
        ...

    async def delete(self, user_id: str, task_id: int) -> bool:
        """Remove task by ID, only if owned by user."""
        ...

    async def exists(self, user_id: str, task_id: int) -> bool:
        """Check if task exists for user."""
        ...


class SQLModelTaskRepository:
    """SQLModel/PostgreSQL implementation of ITaskRepository.

    All queries are filtered by user_id for multi-tenant data isolation.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        user_id: str,
        title: str,
        description: str | None = None,
        priority: PriorityEnum = PriorityEnum.LOW,
        tags: list[str] | None = None,
        due_date: datetime | None = None,
        recurrence: RecurrenceEnum = RecurrenceEnum.NONE,
    ) -> Task:
        """Create a new task for the specified user."""
        task = Task(
            user_id=user_id,
            title=title,
            description=description,
            completed=False,
            priority=priority,
            tags=tags or [],
            due_date=due_date,
            recurrence=recurrence,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.session.add(task)
        await self.session.flush()
        await self.session.refresh(task)
        return task

    async def get(self, user_id: str, task_id: int) -> Task | None:
        """Retrieve a task by ID, only if owned by user."""
        statement = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        result = await self.session.execute(statement)
        row = result.first()
        return row[0] if row else None

    async def get_all(
        self,
        user_id: str,
        filter_priority: PriorityEnum | None = None,
        filter_tag: str | None = None,
        filter_status: bool | None = None,
        search_query: str | None = None,
        sort_by: str | None = None,
    ) -> list[Task]:
        """Return all tasks for user with optional filtering and sorting."""
        # Base query filtered by user_id
        statement = select(Task).where(Task.user_id == user_id)

        # Apply filters
        if filter_priority:
            statement = statement.where(Task.priority == filter_priority)
        if filter_status is not None:
            statement = statement.where(Task.completed == filter_status)
        if filter_tag:
            # Use LIKE on JSON column for cross-database compatibility
            statement = statement.where(Task.tags.cast(str).contains(filter_tag))
        if search_query:
            query = f"%{search_query.lower()}%"
            statement = statement.where(
                col(Task.title).ilike(query) | col(Task.description).ilike(query)
            )

        # Apply sorting
        if sort_by == "priority":
            # PostgreSQL CASE for priority ordering
            statement = statement.order_by(
                Task.priority.asc(),  # HIGH < LOW alphabetically, so use asc
                Task.created_at.asc(),
            )
        elif sort_by == "due":
            statement = statement.order_by(
                Task.due_date.asc().nulls_last(),
                Task.created_at.asc(),
            )
        elif sort_by == "title":
            statement = statement.order_by(Task.title.asc(), Task.created_at.asc())
        else:
            # Default sort by created_at
            statement = statement.order_by(Task.created_at.asc())

        result = await self.session.execute(statement)
        return [row[0] for row in result.all()]

    async def update(self, user_id: str, task_id: int, data: TaskUpdate) -> Task | None:
        """Update task fields, only if owned by user."""
        task = await self.get(user_id, task_id)
        if task is None:
            return None

        # Update fields if provided
        if data.title is not None:
            task.title = data.title
        if data.description is not None:
            task.description = data.description
        if data.completed is not None:
            task.completed = data.completed
        if data.priority is not None:
            task.priority = data.priority
        if data.tags is not None:
            task.tags = data.tags
        if data.due_date is not None:
            task.due_date = data.due_date
        if data.recurrence is not None:
            task.recurrence = data.recurrence

        task.updated_at = datetime.now(timezone.utc)
        await self.session.flush()
        await self.session.refresh(task)
        return task

    async def delete(self, user_id: str, task_id: int) -> bool:
        """Remove task by ID, only if owned by user."""
        task = await self.get(user_id, task_id)
        if task is None:
            return False

        await self.session.delete(task)
        await self.session.flush()
        return True

    async def exists(self, user_id: str, task_id: int) -> bool:
        """Check if task exists for user."""
        task = await self.get(user_id, task_id)
        return task is not None


# =============================================================================
# Phase I Compatibility: FileTaskRepository (preserved for CLI)
# =============================================================================


class FileTaskRepository:
    """JSON file implementation of ITaskRepository with atomic writes.

    Preserved from Phase I for CLI backward compatibility.
    Note: This implementation does NOT require user_id - it's single-user.
    """

    def __init__(self, file_path: str = "tasks.json") -> None:
        self.file_path = Path(file_path)
        self._tasks: dict[int, Task] = {}
        self._next_id: int = 1
        self._load()

    def _load(self) -> None:
        """Load tasks from JSON file."""
        if not self.file_path.exists():
            self._tasks = {}
            self._next_id = 1
            return

        try:
            with open(self.file_path, "r") as f:
                data = json.load(f)
                self._tasks = {}
                for k, v in data.items():
                    # Handle legacy data without user_id
                    if "user_id" not in v:
                        v["user_id"] = "local"
                    self._tasks[int(k)] = Task.model_validate(v)
                if self._tasks:
                    self._next_id = max(self._tasks.keys()) + 1
                else:
                    self._next_id = 1
        except (json.JSONDecodeError, IOError):
            self._tasks = {}
            self._next_id = 1

    def _save(self) -> None:
        """Save tasks to JSON file using atomic write (write + rename)."""
        temp_path = self.file_path.with_suffix(".tmp")
        try:
            with open(temp_path, "w") as f:
                data = {
                    str(k): v.model_dump(mode="json")
                    for k, v in self._tasks.items()
                }
                json.dump(data, f, indent=2, default=str)

            os.replace(temp_path, self.file_path)
        except IOError as e:
            if temp_path.exists():
                temp_path.unlink()
            raise RuntimeError(f"Failed to save tasks: {e}")

    def add(
        self,
        title: str,
        description: str | None = None,
        priority: PriorityEnum = PriorityEnum.LOW,
        tags: list[str] | None = None,
        due_date: datetime | None = None,
        recurrence: RecurrenceEnum = RecurrenceEnum.NONE,
    ) -> Task:
        """Create a new task and return it with assigned ID."""
        task = Task(
            id=self._next_id,
            user_id="local",  # Default for file-based storage
            title=title,
            description=description,
            completed=False,
            priority=priority,
            tags=tags or [],
            due_date=due_date,
            recurrence=recurrence,
        )
        self._tasks[self._next_id] = task
        self._next_id += 1
        self._save()
        return task

    def get(self, task_id: int) -> Task | None:
        """Retrieve a task by ID, returns None if not found."""
        return self._tasks.get(task_id)

    def get_all(
        self,
        filter_priority: PriorityEnum | None = None,
        filter_tag: str | None = None,
        filter_status: bool | None = None,
        search_query: str | None = None,
        sort_by: str | None = None,
    ) -> list[Task]:
        """Return all tasks with optional filtering and sorting."""
        tasks = list(self._tasks.values())

        # Filtering
        if filter_priority:
            tasks = [t for t in tasks if t.priority == filter_priority]
        if filter_tag:
            tasks = [t for t in tasks if filter_tag in t.tags]
        if filter_status is not None:
            tasks = [t for t in tasks if t.completed == filter_status]
        if search_query:
            query = search_query.lower()
            tasks = [
                t for t in tasks
                if query in t.title.lower() or (t.description and query in t.description.lower())
            ]

        # Sorting
        if sort_by == "priority":
            priority_map = {PriorityEnum.HIGH: 0, PriorityEnum.MEDIUM: 1, PriorityEnum.LOW: 2}
            tasks.sort(key=lambda t: (priority_map[t.priority], t.created_at))
        elif sort_by == "due":
            tasks.sort(key=lambda t: (t.due_date is None, t.due_date, t.created_at))
        elif sort_by == "title":
            tasks.sort(key=lambda t: (t.title.lower(), t.created_at))
        else:
            tasks.sort(key=lambda t: t.created_at)

        return tasks

    def update(self, task_id: int, data: TaskUpdate) -> Task | None:
        """Update task fields, returns updated task or None if not found."""
        task = self._tasks.get(task_id)
        if task is None:
            return None

        if data.title is not None:
            task.title = data.title
        if data.description is not None:
            task.description = data.description
        if data.completed is not None:
            task.completed = data.completed
        if data.priority is not None:
            task.priority = data.priority
        if data.tags is not None:
            task.tags = data.tags
        if data.due_date is not None:
            task.due_date = data.due_date
        if data.recurrence is not None:
            task.recurrence = data.recurrence

        task.updated_at = datetime.now(timezone.utc)
        self._save()
        return task

    def delete(self, task_id: int) -> bool:
        """Remove task by ID, returns True if deleted, False if not found."""
        if task_id in self._tasks:
            del self._tasks[task_id]
            self._save()
            return True
        return False

    def exists(self, task_id: int) -> bool:
        """Check if task with ID exists."""
        return task_id in self._tasks


# =============================================================================
# Phase III: MessageRepository (Chat History Persistence)
# =============================================================================


class MessageRepository:
    """Repository for chat message persistence.

    Stores and retrieves conversation history for AI context injection.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_message(
        self,
        user_id: str,
        role: MessageRole,
        content: str,
        tool_calls: list[dict] | None = None,
        tool_results: list[dict] | None = None,
    ) -> Message:
        """Save a chat message to the database."""
        message = Message(
            user_id=user_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            tool_results=tool_results,
            created_at=datetime.now(timezone.utc),
        )
        self.session.add(message)
        await self.session.flush()
        await self.session.refresh(message)
        return message

    async def get_recent(self, user_id: str, limit: int = 10) -> list[Message]:
        """Get the most recent messages for AI context injection."""
        statement = (
            select(Message)
            .where(Message.user_id == user_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(statement)
        messages = [row[0] for row in result.all()]
        messages.reverse()  # Return in chronological order
        return messages

    async def get_history(self, user_id: str, limit: int = 50) -> list[Message]:
        """Get message history for display in the frontend."""
        statement = (
            select(Message)
            .where(Message.user_id == user_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(statement)
        messages = [row[0] for row in result.all()]
        messages.reverse()  # Return in chronological order
        return messages


# Alias for backwards compatibility
InMemoryTaskRepository = FileTaskRepository
