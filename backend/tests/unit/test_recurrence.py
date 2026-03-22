"""Unit tests for recurrence logic."""

from datetime import datetime, timedelta

import pytest

from todo.models import RecurrenceEnum, TaskCreate
from todo.repository import FileTaskRepository
from todo.service import TaskService


@pytest.fixture
def temp_repo(tmp_path):
    """Create a temporary repository for testing."""
    return FileTaskRepository(file_path=str(tmp_path / "tasks.json"))


@pytest.fixture
def service(temp_repo):
    """Create a TaskService with temporary repository."""
    return TaskService(repository=temp_repo)


class TestRecurrenceCalculation:
    """Tests for recurrence date calculation."""

    def test_daily_recurrence_adds_one_day(self, service):
        """Daily recurrence should add exactly 1 day."""
        base_date = datetime(2026, 1, 15, 10, 0, 0)
        next_date = service._calculate_next_due(base_date, RecurrenceEnum.DAILY)
        expected = base_date + timedelta(days=1)
        assert next_date == expected

    def test_weekly_recurrence_adds_seven_days(self, service):
        """Weekly recurrence should add exactly 7 days."""
        base_date = datetime(2026, 1, 15, 10, 0, 0)
        next_date = service._calculate_next_due(base_date, RecurrenceEnum.WEEKLY)
        expected = base_date + timedelta(weeks=1)
        assert next_date == expected

    def test_none_recurrence_returns_same_date(self, service):
        """NONE recurrence should return the same date."""
        base_date = datetime(2026, 1, 15, 10, 0, 0)
        next_date = service._calculate_next_due(base_date, RecurrenceEnum.NONE)
        assert next_date == base_date

    def test_null_due_date_uses_now(self, service):
        """If due date is None, should use current time as base."""
        before = datetime.now()
        next_date = service._calculate_next_due(None, RecurrenceEnum.DAILY)
        after = datetime.now()

        # Next date should be approximately tomorrow
        assert next_date >= before + timedelta(days=1) - timedelta(seconds=1)
        assert next_date <= after + timedelta(days=1) + timedelta(seconds=1)


class TestLeapYearRecurrence:
    """Tests for recurrence around leap year dates."""

    def test_daily_recurrence_feb_28_leap_year(self, service):
        """Daily recurrence on Feb 28 of leap year should go to Feb 29."""
        feb_28_2028 = datetime(2028, 2, 28, 12, 0, 0)  # 2028 is a leap year
        next_date = service._calculate_next_due(feb_28_2028, RecurrenceEnum.DAILY)
        assert next_date.month == 2
        assert next_date.day == 29

    def test_daily_recurrence_feb_29_leap_year(self, service):
        """Daily recurrence on Feb 29 should go to Mar 1."""
        feb_29_2028 = datetime(2028, 2, 29, 12, 0, 0)
        next_date = service._calculate_next_due(feb_29_2028, RecurrenceEnum.DAILY)
        assert next_date.month == 3
        assert next_date.day == 1

    def test_weekly_recurrence_feb_22_leap_year(self, service):
        """Weekly recurrence on Feb 22 of leap year should include Feb 29."""
        feb_22_2028 = datetime(2028, 2, 22, 12, 0, 0)
        next_date = service._calculate_next_due(feb_22_2028, RecurrenceEnum.WEEKLY)
        assert next_date.month == 2
        assert next_date.day == 29


class TestMonthEndRecurrence:
    """Tests for recurrence at month boundaries."""

    def test_daily_recurrence_jan_31(self, service):
        """Daily recurrence on Jan 31 should go to Feb 1."""
        jan_31 = datetime(2026, 1, 31, 12, 0, 0)
        next_date = service._calculate_next_due(jan_31, RecurrenceEnum.DAILY)
        assert next_date.month == 2
        assert next_date.day == 1

    def test_daily_recurrence_dec_31(self, service):
        """Daily recurrence on Dec 31 should go to Jan 1 next year."""
        dec_31 = datetime(2026, 12, 31, 12, 0, 0)
        next_date = service._calculate_next_due(dec_31, RecurrenceEnum.DAILY)
        assert next_date.year == 2027
        assert next_date.month == 1
        assert next_date.day == 1

    def test_weekly_recurrence_crosses_month(self, service):
        """Weekly recurrence should correctly cross month boundary."""
        jan_28 = datetime(2026, 1, 28, 12, 0, 0)
        next_date = service._calculate_next_due(jan_28, RecurrenceEnum.WEEKLY)
        assert next_date.month == 2
        assert next_date.day == 4

    def test_weekly_recurrence_crosses_year(self, service):
        """Weekly recurrence should correctly cross year boundary."""
        dec_28 = datetime(2026, 12, 28, 12, 0, 0)
        next_date = service._calculate_next_due(dec_28, RecurrenceEnum.WEEKLY)
        assert next_date.year == 2027
        assert next_date.month == 1
        assert next_date.day == 4


class TestRecurrenceIdempotency:
    """Tests to ensure recurrence only triggers once."""

    def test_completing_already_completed_task(self, service):
        """Completing an already completed task should not create duplicates."""
        data = TaskCreate(
            title="Recurring task",
            due_date=datetime.now(),
            recurrence=RecurrenceEnum.DAILY,
        )
        task = service.create_task(data)

        # Complete once
        service.complete_task(task.id)
        count_after_first = len(service.list_tasks())

        # Try to complete again - should not create another
        service.complete_task(task.id)
        count_after_second = len(service.list_tasks())

        assert count_after_first == count_after_second == 2

    def test_toggle_does_not_duplicate_recurrence(self, service):
        """Toggle complete/incomplete should not create duplicate recurring tasks."""
        data = TaskCreate(
            title="Toggle test",
            due_date=datetime.now(),
            recurrence=RecurrenceEnum.DAILY,
        )
        task = service.create_task(data)

        # Toggle to complete
        service.toggle_complete_task(task.id)
        count_after_complete = len(service.list_tasks())

        # Toggle back to incomplete
        service.toggle_complete_task(task.id)
        count_after_incomplete = len(service.list_tasks())

        # Recurrence should have been triggered once when completed
        assert count_after_complete == 2
        # Toggling back should not change count
        assert count_after_incomplete == 2
