"""Unit tests for Pydantic models."""

from datetime import datetime

import pytest

from todo.models import (
    PriorityEnum,
    RecurrenceEnum,
    Task,
    TaskCreate,
    TaskUpdate,
)


class TestPriorityEnum:
    """Tests for PriorityEnum."""

    def test_priority_values(self):
        """Priority enum should have HIGH, MEDIUM, LOW values."""
        assert PriorityEnum.HIGH.value == "HIGH"
        assert PriorityEnum.MEDIUM.value == "MEDIUM"
        assert PriorityEnum.LOW.value == "LOW"

    def test_priority_from_string(self):
        """Priority enum should be constructible from string."""
        assert PriorityEnum("HIGH") == PriorityEnum.HIGH
        assert PriorityEnum("MEDIUM") == PriorityEnum.MEDIUM
        assert PriorityEnum("LOW") == PriorityEnum.LOW


class TestRecurrenceEnum:
    """Tests for RecurrenceEnum."""

    def test_recurrence_values(self):
        """Recurrence enum should have NONE, DAILY, WEEKLY values."""
        assert RecurrenceEnum.NONE.value == "NONE"
        assert RecurrenceEnum.DAILY.value == "DAILY"
        assert RecurrenceEnum.WEEKLY.value == "WEEKLY"


class TestTaskCreate:
    """Tests for TaskCreate model."""

    def test_minimal_task_create(self):
        """TaskCreate should accept just a title."""
        task = TaskCreate(title="Test task")
        assert task.title == "Test task"
        assert task.priority == PriorityEnum.LOW
        assert task.tags == []
        assert task.due_date is None
        assert task.recurrence == RecurrenceEnum.NONE

    def test_task_create_with_all_fields(self):
        """TaskCreate should accept all organization fields."""
        due = datetime(2026, 1, 15)
        task = TaskCreate(
            title="Complete feature",
            description="Finish the implementation",
            priority=PriorityEnum.HIGH,
            tags=["#work", "#urgent"],
            due_date=due,
            recurrence=RecurrenceEnum.DAILY,
        )
        assert task.title == "Complete feature"
        assert task.priority == PriorityEnum.HIGH
        assert task.tags == ["#work", "#urgent"]
        assert task.due_date == due
        assert task.recurrence == RecurrenceEnum.DAILY

    def test_title_whitespace_stripped(self):
        """Title should be stripped of leading/trailing whitespace."""
        task = TaskCreate(title="  Needs trimming  ")
        assert task.title == "Needs trimming"

    def test_empty_title_rejected(self):
        """Empty title should raise validation error."""
        with pytest.raises(ValueError, match="Title cannot be empty"):
            TaskCreate(title="   ")

    def test_tags_must_start_with_hash(self):
        """Tags without # prefix should raise validation error."""
        with pytest.raises(ValueError, match="must start with '#'"):
            TaskCreate(title="Test", tags=["work", "#home"])

    def test_valid_tags_accepted(self):
        """Tags with # prefix should be accepted."""
        task = TaskCreate(title="Test", tags=["#work", "#home", "#urgent"])
        assert task.tags == ["#work", "#home", "#urgent"]


class TestTaskUpdate:
    """Tests for TaskUpdate model."""

    def test_empty_update(self):
        """TaskUpdate should accept no fields (all None)."""
        update = TaskUpdate()
        assert update.title is None
        assert update.priority is None
        assert update.tags is None

    def test_partial_update(self):
        """TaskUpdate should accept partial field updates."""
        update = TaskUpdate(priority=PriorityEnum.HIGH, tags=["#important"])
        assert update.title is None
        assert update.priority == PriorityEnum.HIGH
        assert update.tags == ["#important"]

    def test_tags_validation_on_update(self):
        """Tags in update should still require # prefix."""
        with pytest.raises(ValueError, match="must start with '#'"):
            TaskUpdate(tags=["invalid"])


class TestTask:
    """Tests for Task domain model."""

    def test_task_with_defaults(self):
        """Task should have sensible defaults."""
        task = Task(id=1, title="Test task")
        assert task.id == 1
        assert task.completed is False
        assert task.priority == PriorityEnum.LOW
        assert task.tags == []
        assert task.recurrence == RecurrenceEnum.NONE
        assert task.created_at is not None

    def test_task_with_all_fields(self):
        """Task should store all organization and intelligence fields."""
        due = datetime(2026, 2, 1)
        created = datetime(2026, 1, 1)
        task = Task(
            id=42,
            title="Full task",
            description="With all fields",
            completed=False,
            priority=PriorityEnum.MEDIUM,
            tags=["#test", "#full"],
            due_date=due,
            recurrence=RecurrenceEnum.WEEKLY,
            created_at=created,
        )
        assert task.id == 42
        assert task.priority == PriorityEnum.MEDIUM
        assert task.tags == ["#test", "#full"]
        assert task.due_date == due
        assert task.recurrence == RecurrenceEnum.WEEKLY
