"""Unit tests for TaskService."""

from datetime import datetime, timedelta

import pytest

from todo.models import PriorityEnum, RecurrenceEnum, TaskCreate, TaskUpdate
from todo.repository import FileTaskRepository
from todo.service import TaskService
from todo.exceptions import TaskNotFoundError


@pytest.fixture
def temp_repo(tmp_path):
    """Create a temporary repository for testing."""
    return FileTaskRepository(file_path=str(tmp_path / "tasks.json"))


@pytest.fixture
def service(temp_repo):
    """Create a TaskService with temporary repository."""
    return TaskService(repository=temp_repo)


class TestTaskCreation:
    """Tests for task creation with organization fields."""

    def test_create_task_with_priority(self, service):
        """Creating a task with priority should persist the priority."""
        data = TaskCreate(title="High priority task", priority=PriorityEnum.HIGH)
        task = service.create_task(data)
        assert task.priority == PriorityEnum.HIGH

    def test_create_task_with_tags(self, service):
        """Creating a task with tags should persist the tags."""
        data = TaskCreate(title="Tagged task", tags=["#work", "#urgent"])
        task = service.create_task(data)
        assert task.tags == ["#work", "#urgent"]

    def test_create_task_with_due_date(self, service):
        """Creating a task with due date should persist the due date."""
        due = datetime(2026, 3, 15, 10, 0, 0)
        data = TaskCreate(title="Deadline task", due_date=due)
        task = service.create_task(data)
        assert task.due_date == due

    def test_create_task_with_recurrence(self, service):
        """Creating a task with recurrence should persist the recurrence."""
        data = TaskCreate(title="Recurring task", recurrence=RecurrenceEnum.DAILY)
        task = service.create_task(data)
        assert task.recurrence == RecurrenceEnum.DAILY

    def test_create_task_with_all_fields(self, service):
        """Creating a task with all fields should persist everything."""
        due = datetime(2026, 4, 1)
        data = TaskCreate(
            title="Complete task",
            description="Full description",
            priority=PriorityEnum.MEDIUM,
            tags=["#project", "#milestone"],
            due_date=due,
            recurrence=RecurrenceEnum.WEEKLY,
        )
        task = service.create_task(data)
        assert task.title == "Complete task"
        assert task.priority == PriorityEnum.MEDIUM
        assert task.tags == ["#project", "#milestone"]
        assert task.due_date == due
        assert task.recurrence == RecurrenceEnum.WEEKLY


class TestTaskUpdate:
    """Tests for task update with organization fields."""

    def test_update_priority(self, service):
        """Updating priority should change the task priority."""
        create_data = TaskCreate(title="Test", priority=PriorityEnum.LOW)
        task = service.create_task(create_data)

        update_data = TaskUpdate(priority=PriorityEnum.HIGH)
        updated = service.update_task(task.id, update_data)
        assert updated.priority == PriorityEnum.HIGH

    def test_update_tags(self, service):
        """Updating tags should replace the existing tags."""
        create_data = TaskCreate(title="Test", tags=["#old"])
        task = service.create_task(create_data)

        update_data = TaskUpdate(tags=["#new", "#updated"])
        updated = service.update_task(task.id, update_data)
        assert updated.tags == ["#new", "#updated"]

    def test_update_due_date(self, service):
        """Updating due date should change the task due date."""
        create_data = TaskCreate(title="Test")
        task = service.create_task(create_data)

        new_due = datetime(2026, 5, 1)
        update_data = TaskUpdate(due_date=new_due)
        updated = service.update_task(task.id, update_data)
        assert updated.due_date == new_due


class TestOverdueDetection:
    """Tests for overdue task detection."""

    def test_task_without_due_date_not_overdue(self, service):
        """Task without due date should not be overdue."""
        data = TaskCreate(title="No deadline")
        task = service.create_task(data)
        assert not service.is_overdue(task)

    def test_completed_task_not_overdue(self, service):
        """Completed task should not be overdue even if past due date."""
        past_due = datetime.now() - timedelta(days=5)
        data = TaskCreate(title="Done task", due_date=past_due)
        task = service.create_task(data)
        service.complete_task(task.id)
        completed_task = service.get_task(task.id)
        assert not service.is_overdue(completed_task)

    def test_past_due_task_is_overdue(self, service):
        """Incomplete task past due date should be overdue."""
        past_due = datetime.now() - timedelta(days=1)
        data = TaskCreate(title="Late task", due_date=past_due)
        task = service.create_task(data)
        assert service.is_overdue(task)

    def test_future_due_task_not_overdue(self, service):
        """Task with future due date should not be overdue."""
        future_due = datetime.now() + timedelta(days=7)
        data = TaskCreate(title="Future task", due_date=future_due)
        task = service.create_task(data)
        assert not service.is_overdue(task)


class TestRecurrence:
    """Tests for recurring task functionality."""

    def test_complete_daily_recurring_task(self, service):
        """Completing a daily recurring task should create next instance."""
        today = datetime.now()
        data = TaskCreate(
            title="Daily exercise",
            due_date=today,
            recurrence=RecurrenceEnum.DAILY,
        )
        task = service.create_task(data)
        original_id = task.id

        # Complete the task
        service.complete_task(original_id)

        # Should now have 2 tasks
        all_tasks = service.list_tasks()
        assert len(all_tasks) == 2

        # Find the new recurring task
        new_task = next(t for t in all_tasks if t.id != original_id)
        assert new_task.title == "Daily exercise"
        assert new_task.completed is False
        assert new_task.recurrence == RecurrenceEnum.DAILY

        # New due date should be tomorrow
        expected_due = today + timedelta(days=1)
        assert new_task.due_date.date() == expected_due.date()

    def test_complete_weekly_recurring_task(self, service):
        """Completing a weekly recurring task should create next instance."""
        today = datetime.now()
        data = TaskCreate(
            title="Weekly review",
            due_date=today,
            recurrence=RecurrenceEnum.WEEKLY,
        )
        task = service.create_task(data)

        service.complete_task(task.id)

        all_tasks = service.list_tasks()
        new_task = next(t for t in all_tasks if t.id != task.id)

        expected_due = today + timedelta(weeks=1)
        assert new_task.due_date.date() == expected_due.date()

    def test_complete_non_recurring_task(self, service):
        """Completing a non-recurring task should not create new instance."""
        data = TaskCreate(title="One-time task", recurrence=RecurrenceEnum.NONE)
        task = service.create_task(data)

        service.complete_task(task.id)

        all_tasks = service.list_tasks()
        assert len(all_tasks) == 1

    def test_recurring_task_preserves_priority_and_tags(self, service):
        """New recurring instance should preserve priority and tags."""
        data = TaskCreate(
            title="Important weekly",
            priority=PriorityEnum.HIGH,
            tags=["#work", "#important"],
            due_date=datetime.now(),
            recurrence=RecurrenceEnum.WEEKLY,
        )
        task = service.create_task(data)

        service.complete_task(task.id)

        all_tasks = service.list_tasks()
        new_task = next(t for t in all_tasks if t.id != task.id)

        assert new_task.priority == PriorityEnum.HIGH
        assert new_task.tags == ["#work", "#important"]


class TestSearchFilterSort:
    """Tests for search, filter, and sort functionality."""

    @pytest.fixture
    def populated_service(self, service):
        """Create a service with sample tasks."""
        tasks = [
            TaskCreate(title="Buy groceries", priority=PriorityEnum.LOW, tags=["#home"]),
            TaskCreate(title="Fix critical bug", priority=PriorityEnum.HIGH, tags=["#work", "#urgent"]),
            TaskCreate(title="Write documentation", priority=PriorityEnum.MEDIUM, tags=["#work"]),
            TaskCreate(title="Call mom", priority=PriorityEnum.MEDIUM, tags=["#personal"]),
        ]
        for t in tasks:
            service.create_task(t)
        return service

    def test_search_by_title(self, populated_service):
        """Search should find tasks by title substring."""
        results = populated_service.list_tasks(search_query="bug")
        assert len(results) == 1
        assert results[0].title == "Fix critical bug"

    def test_search_case_insensitive(self, populated_service):
        """Search should be case-insensitive."""
        results = populated_service.list_tasks(search_query="BUY")
        assert len(results) == 1
        assert results[0].title == "Buy groceries"

    def test_filter_by_priority(self, populated_service):
        """Filter should return only tasks with specified priority."""
        results = populated_service.list_tasks(filter_priority=PriorityEnum.MEDIUM)
        assert len(results) == 2
        assert all(t.priority == PriorityEnum.MEDIUM for t in results)

    def test_filter_by_tag(self, populated_service):
        """Filter should return only tasks with specified tag."""
        results = populated_service.list_tasks(filter_tag="#work")
        assert len(results) == 2
        assert all("#work" in t.tags for t in results)

    def test_sort_by_priority(self, populated_service):
        """Sort by priority should order HIGH first."""
        results = populated_service.list_tasks(sort_by="priority")
        assert results[0].priority == PriorityEnum.HIGH
        assert results[-1].priority == PriorityEnum.LOW

    def test_combined_filter_and_search(self, populated_service):
        """Filter and search should work together."""
        results = populated_service.list_tasks(
            filter_tag="#work",
            search_query="doc",
        )
        assert len(results) == 1
        assert results[0].title == "Write documentation"


class TestErrorHandling:
    """Tests for error handling."""

    def test_get_nonexistent_task(self, service):
        """Getting a nonexistent task should raise TaskNotFoundError."""
        with pytest.raises(TaskNotFoundError):
            service.get_task(9999)

    def test_complete_nonexistent_task(self, service):
        """Completing a nonexistent task should raise TaskNotFoundError."""
        with pytest.raises(TaskNotFoundError):
            service.complete_task(9999)

    def test_update_nonexistent_task(self, service):
        """Updating a nonexistent task should raise TaskNotFoundError."""
        with pytest.raises(TaskNotFoundError):
            service.update_task(9999, TaskUpdate(title="New title"))

    def test_delete_nonexistent_task(self, service):
        """Deleting a nonexistent task should raise TaskNotFoundError."""
        with pytest.raises(TaskNotFoundError):
            service.delete_task(9999)
