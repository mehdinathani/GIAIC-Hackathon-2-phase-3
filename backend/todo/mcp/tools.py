"""MCP tool functions for AI-powered task management.

Each function accepts user_id as first param (injected by ChatService),
plus AI-visible parameters. These same functions serve as both MCP tools
and Gemini function-calling tools.
"""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from todo.models import PriorityEnum, RecurrenceEnum, TaskUpdate
from todo.repository import SQLModelTaskRepository


async def add_task(
    user_id: str,
    session: AsyncSession,
    title: str,
    description: str | None = None,
    priority: str = "LOW",
    due_date: str | None = None,
    recurrence: str = "NONE",
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Create a new task for the user."""
    repo = SQLModelTaskRepository(session)
    parsed_due = None
    if due_date:
        parsed_due = datetime.fromisoformat(due_date).replace(tzinfo=timezone.utc)
    task = await repo.add(
        user_id=user_id,
        title=title,
        description=description,
        priority=PriorityEnum(priority),
        tags=tags or [],
        due_date=parsed_due,
        recurrence=RecurrenceEnum(recurrence),
    )
    return {"task_id": task.id, "title": task.title, "message": f"Task '{task.title}' created successfully."}


async def get_tasks(
    user_id: str,
    session: AsyncSession,
    status: str | None = None,
    priority: str | None = None,
    search: str | None = None,
    tag: str | None = None,
) -> dict[str, Any]:
    """List tasks with optional filters."""
    repo = SQLModelTaskRepository(session)
    filter_status = None
    if status == "pending":
        filter_status = False
    elif status == "completed":
        filter_status = True
    filter_priority = PriorityEnum(priority) if priority else None

    tasks = await repo.get_all(
        user_id=user_id,
        filter_priority=filter_priority,
        filter_tag=tag,
        filter_status=filter_status,
        search_query=search,
    )
    return {
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "priority": t.priority.value,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "completed": t.completed,
                "recurrence": t.recurrence.value,
            }
            for t in tasks
        ],
        "count": len(tasks),
    }


async def get_task(
    user_id: str,
    session: AsyncSession,
    task_id: int,
) -> dict[str, Any]:
    """Get details of a specific task by ID."""
    repo = SQLModelTaskRepository(session)
    task = await repo.get(user_id, task_id)
    if task is None:
        return {"error": f"Task {task_id} not found or access denied."}
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "priority": task.priority.value,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "completed": task.completed,
        "recurrence": task.recurrence.value,
        "tags": task.tags,
        "created_at": task.created_at.isoformat(),
    }


async def update_task(
    user_id: str,
    session: AsyncSession,
    task_id: int,
    title: str | None = None,
    description: str | None = None,
    priority: str | None = None,
    due_date: str | None = None,
    recurrence: str | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Update a task's fields."""
    repo = SQLModelTaskRepository(session)
    parsed_due = None
    if due_date:
        parsed_due = datetime.fromisoformat(due_date).replace(tzinfo=timezone.utc)
    data = TaskUpdate(
        title=title,
        description=description,
        priority=PriorityEnum(priority) if priority else None,
        due_date=parsed_due,
        recurrence=RecurrenceEnum(recurrence) if recurrence else None,
        tags=tags,
    )
    task = await repo.update(user_id, task_id, data)
    if task is None:
        return {"error": f"Task {task_id} not found or access denied."}
    return {"task_id": task.id, "message": f"Task '{task.title}' updated successfully."}


async def complete_task(
    user_id: str,
    session: AsyncSession,
    task_id: int,
) -> dict[str, Any]:
    """Mark a task as completed."""
    repo = SQLModelTaskRepository(session)
    task = await repo.get(user_id, task_id)
    if task is None:
        return {"error": f"Task {task_id} not found or access denied."}

    data = TaskUpdate(completed=True)
    await repo.update(user_id, task_id, data)

    next_occurrence = None
    if task.recurrence != RecurrenceEnum.NONE and task.due_date:
        from datetime import timedelta
        if task.recurrence == RecurrenceEnum.DAILY:
            next_due = task.due_date + timedelta(days=1)
        else:  # WEEKLY
            next_due = task.due_date + timedelta(weeks=1)
        await repo.add(
            user_id=user_id,
            title=task.title,
            description=task.description,
            priority=task.priority,
            tags=task.tags,
            due_date=next_due,
            recurrence=task.recurrence,
        )
        next_occurrence = next_due.isoformat()

    return {
        "task_id": task.id,
        "message": f"Task '{task.title}' marked as completed.",
        "next_occurrence": next_occurrence,
    }


async def delete_task(
    user_id: str,
    session: AsyncSession,
    task_id: int,
) -> dict[str, Any]:
    """Delete a task permanently."""
    repo = SQLModelTaskRepository(session)
    deleted = await repo.delete(user_id, task_id)
    if not deleted:
        return {"error": f"Task {task_id} not found or access denied."}
    return {"task_id": task_id, "message": f"Task {task_id} deleted successfully."}


# List of all tool functions for Gemini integration
TOOL_FUNCTIONS = [add_task, get_tasks, get_task, update_task, complete_task, delete_task]
