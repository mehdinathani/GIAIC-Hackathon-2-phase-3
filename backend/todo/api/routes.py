"""REST API routes for Todo backend."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, status, Query

from todo.api.deps import CurrentUser, TaskRepository
from todo.models import (
    PriorityEnum,
    RecurrenceEnum,
    Task,
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListResponse,
)

router = APIRouter()


# =============================================================================
# Health Check (No Auth Required)
# =============================================================================


@router.get("/health", tags=["Health"])
async def health_check():
    """Check if the API is running."""
    return {"status": "healthy", "version": "2.0.0"}


# =============================================================================
# Task CRUD Endpoints
# =============================================================================


@router.get("/api/v1/tasks", response_model=TaskListResponse, tags=["Tasks"])
async def list_tasks(
    user_id: CurrentUser,
    repo: TaskRepository,
    priority: Optional[PriorityEnum] = Query(None, description="Filter by priority"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    tag: Optional[str] = Query(None, description="Filter by tag (include #)"),
    search: Optional[str] = Query(None, description="Search in title and description"),
    sort: Optional[str] = Query("created", enum=["priority", "due", "title", "created"]),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
):
    """Get all tasks for the authenticated user with optional filters."""
    tasks = await repo.get_all(
        user_id=user_id,
        filter_priority=priority,
        filter_tag=tag,
        filter_status=completed,
        search_query=search,
        sort_by=sort,
    )

    # Pagination
    total = len(tasks)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_tasks = tasks[start:end]

    return TaskListResponse(
        tasks=[TaskResponse.from_task(t) for t in paginated_tasks],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.post(
    "/api/v1/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tasks"],
)
async def create_task(
    user_id: CurrentUser,
    repo: TaskRepository,
    data: TaskCreate,
):
    """Create a new task for the authenticated user."""
    task = await repo.add(
        user_id=user_id,
        title=data.title,
        description=data.description,
        priority=data.priority,
        tags=data.tags,
        due_date=data.due_date,
        recurrence=data.recurrence,
    )
    return TaskResponse.from_task(task)


@router.get("/api/v1/tasks/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def get_task(
    task_id: int,
    user_id: CurrentUser,
    repo: TaskRepository,
):
    """Get a specific task by ID (only if owned by user)."""
    task = await repo.get(user_id, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return TaskResponse.from_task(task)


@router.patch("/api/v1/tasks/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def update_task(
    task_id: int,
    user_id: CurrentUser,
    repo: TaskRepository,
    data: TaskUpdate,
):
    """Partially update a task (only if owned by user)."""
    task = await repo.update(user_id, task_id, data)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return TaskResponse.from_task(task)


@router.delete(
    "/api/v1/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Tasks"],
)
async def delete_task(
    task_id: int,
    user_id: CurrentUser,
    repo: TaskRepository,
):
    """Delete a task (only if owned by user)."""
    deleted = await repo.delete(user_id, task_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return None


# =============================================================================
# Task Completion Endpoints (with Recurrence Logic)
# =============================================================================


@router.post(
    "/api/v1/tasks/{task_id}/complete",
    response_model=dict,
    tags=["Tasks"],
)
async def complete_task(
    task_id: int,
    user_id: CurrentUser,
    repo: TaskRepository,
):
    """Mark a task as complete.

    If the task has recurrence (DAILY/WEEKLY), a new task will be
    automatically created for the next period.

    Returns:
        - completed_task: The task that was marked complete
        - new_task: The newly created recurring task (if applicable)
    """
    task = await repo.get(user_id, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    # Mark as complete
    update_data = TaskUpdate(completed=True)
    completed_task = await repo.update(user_id, task_id, update_data)

    response = {"completed_task": TaskResponse.from_task(completed_task)}

    # Handle recurrence
    if task.recurrence != RecurrenceEnum.NONE:
        next_due = _calculate_next_due(task.due_date, task.recurrence)
        new_task = await repo.add(
            user_id=user_id,
            title=task.title,
            description=task.description,
            priority=task.priority,
            tags=task.tags,
            due_date=next_due,
            recurrence=task.recurrence,
        )
        response["new_task"] = TaskResponse.from_task(new_task)

    return response


@router.post(
    "/api/v1/tasks/{task_id}/toggle",
    response_model=TaskResponse,
    tags=["Tasks"],
)
async def toggle_task(
    task_id: int,
    user_id: CurrentUser,
    repo: TaskRepository,
):
    """Toggle the completion status of a task.

    If task is pending, marks it complete. If task is complete, marks it pending.
    Note: Toggling a completed task back to pending does NOT delete any
    recurring tasks that were created.
    """
    task = await repo.get(user_id, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    # Toggle completion status
    new_status = not task.completed
    update_data = TaskUpdate(completed=new_status)
    updated_task = await repo.update(user_id, task_id, update_data)

    return TaskResponse.from_task(updated_task)


# =============================================================================
# Helper Functions
# =============================================================================


def _calculate_next_due(
    current_due: datetime | None,
    recurrence: RecurrenceEnum,
) -> datetime:
    """Calculate next due date based on recurrence rule.

    Preserved from Phase I service layer.
    """
    from datetime import timedelta

    base_date = current_due or datetime.now(timezone.utc)

    if recurrence == RecurrenceEnum.DAILY:
        return base_date + timedelta(days=1)
    elif recurrence == RecurrenceEnum.WEEKLY:
        return base_date + timedelta(weeks=1)
    return base_date


__all__ = ["router"]
