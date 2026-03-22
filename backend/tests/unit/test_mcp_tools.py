"""Unit tests for MCP tool functions."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from todo.models import PriorityEnum, RecurrenceEnum, Task
from todo.mcp.tools import (
    add_task,
    get_tasks,
    get_task,
    update_task,
    complete_task,
    delete_task,
    TOOL_FUNCTIONS,
)


def _make_task(**overrides) -> Task:
    """Create a Task instance with defaults."""
    defaults = {
        "id": 1,
        "user_id": "user-1",
        "title": "Test Task",
        "description": None,
        "completed": False,
        "priority": PriorityEnum.LOW,
        "tags": [],
        "due_date": None,
        "recurrence": RecurrenceEnum.NONE,
        "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "updated_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
    }
    defaults.update(overrides)
    return Task(**defaults)


class TestToolFunctionsList:
    def test_all_tools_exported(self):
        assert len(TOOL_FUNCTIONS) == 6
        names = {f.__name__ for f in TOOL_FUNCTIONS}
        assert names == {"add_task", "get_tasks", "get_task", "update_task", "complete_task", "delete_task"}


@pytest.mark.asyncio
class TestAddTask:
    async def test_creates_task_with_defaults(self):
        task = _make_task(title="Buy groceries")
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.add = AsyncMock(return_value=task)
            result = await add_task(user_id="user-1", session=session, title="Buy groceries")

        assert result["task_id"] == 1
        assert result["title"] == "Buy groceries"
        assert "created" in result["message"].lower()

    async def test_creates_task_with_all_fields(self):
        task = _make_task(
            title="Laundry",
            priority=PriorityEnum.HIGH,
            recurrence=RecurrenceEnum.WEEKLY,
            due_date=datetime(2026, 3, 29, tzinfo=timezone.utc),
        )
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.add = AsyncMock(return_value=task)
            result = await add_task(
                user_id="user-1",
                session=session,
                title="Laundry",
                priority="HIGH",
                recurrence="WEEKLY",
                due_date="2026-03-29",
                tags=["#chores"],
            )

        assert result["task_id"] == 1
        # Verify the repo was called with correct priority
        call_kwargs = MockRepo.return_value.add.call_args
        assert call_kwargs.kwargs["priority"] == PriorityEnum.HIGH


@pytest.mark.asyncio
class TestGetTasks:
    async def test_returns_all_tasks(self):
        tasks = [_make_task(id=1, title="A"), _make_task(id=2, title="B")]
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get_all = AsyncMock(return_value=tasks)
            result = await get_tasks(user_id="user-1", session=session)

        assert result["count"] == 2
        assert len(result["tasks"]) == 2

    async def test_filters_by_priority(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get_all = AsyncMock(return_value=[])
            await get_tasks(user_id="user-1", session=session, priority="HIGH")

        call_kwargs = MockRepo.return_value.get_all.call_args
        assert call_kwargs.kwargs["filter_priority"] == PriorityEnum.HIGH

    async def test_filters_by_status_pending(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get_all = AsyncMock(return_value=[])
            await get_tasks(user_id="user-1", session=session, status="pending")

        call_kwargs = MockRepo.return_value.get_all.call_args
        assert call_kwargs.kwargs["filter_status"] is False

    async def test_user_id_filtering(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get_all = AsyncMock(return_value=[])
            await get_tasks(user_id="user-42", session=session)

        call_kwargs = MockRepo.return_value.get_all.call_args
        assert call_kwargs.kwargs["user_id"] == "user-42"


@pytest.mark.asyncio
class TestGetTask:
    async def test_returns_task_details(self):
        task = _make_task(id=5, title="Specific Task", description="Details")
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get = AsyncMock(return_value=task)
            result = await get_task(user_id="user-1", session=session, task_id=5)

        assert result["id"] == 5
        assert result["title"] == "Specific Task"

    async def test_returns_error_for_nonexistent(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get = AsyncMock(return_value=None)
            result = await get_task(user_id="user-1", session=session, task_id=999)

        assert "error" in result


@pytest.mark.asyncio
class TestUpdateTask:
    async def test_updates_task(self):
        task = _make_task(id=3, title="Updated Title")
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.update = AsyncMock(return_value=task)
            result = await update_task(
                user_id="user-1", session=session, task_id=3, title="Updated Title"
            )

        assert result["task_id"] == 3
        assert "updated" in result["message"].lower()

    async def test_returns_error_for_nonexistent(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.update = AsyncMock(return_value=None)
            result = await update_task(
                user_id="user-1", session=session, task_id=999, title="X"
            )

        assert "error" in result


@pytest.mark.asyncio
class TestCompleteTask:
    async def test_completes_task(self):
        task = _make_task(id=1, title="Done Task")
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get = AsyncMock(return_value=task)
            MockRepo.return_value.update = AsyncMock(return_value=task)
            result = await complete_task(user_id="user-1", session=session, task_id=1)

        assert result["task_id"] == 1
        assert "completed" in result["message"].lower()
        assert result["next_occurrence"] is None

    async def test_recurring_creates_next(self):
        due = datetime(2026, 3, 22, tzinfo=timezone.utc)
        task = _make_task(
            id=1,
            title="Weekly Task",
            recurrence=RecurrenceEnum.WEEKLY,
            due_date=due,
        )
        next_task = _make_task(id=2, title="Weekly Task")
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get = AsyncMock(return_value=task)
            MockRepo.return_value.update = AsyncMock(return_value=task)
            MockRepo.return_value.add = AsyncMock(return_value=next_task)
            result = await complete_task(user_id="user-1", session=session, task_id=1)

        assert result["next_occurrence"] is not None

    async def test_returns_error_for_nonexistent(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.get = AsyncMock(return_value=None)
            result = await complete_task(user_id="user-1", session=session, task_id=999)

        assert "error" in result


@pytest.mark.asyncio
class TestDeleteTask:
    async def test_deletes_task(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.delete = AsyncMock(return_value=True)
            result = await delete_task(user_id="user-1", session=session, task_id=1)

        assert result["task_id"] == 1
        assert "deleted" in result["message"].lower()

    async def test_returns_error_for_nonexistent(self):
        session = AsyncMock()

        with patch("todo.mcp.tools.SQLModelTaskRepository") as MockRepo:
            MockRepo.return_value.delete = AsyncMock(return_value=False)
            result = await delete_task(user_id="user-1", session=session, task_id=999)

        assert "error" in result
