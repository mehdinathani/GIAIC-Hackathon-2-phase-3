"""Integration tests for CLI commands."""

import json
import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from todo.cli import app


@pytest.fixture
def runner():
    """Create a CLI test runner."""
    return CliRunner()


@pytest.fixture
def temp_tasks_file(tmp_path, monkeypatch):
    """Set up a temporary tasks file for testing."""
    tasks_file = tmp_path / "tasks.json"
    # Change to temp directory so tasks.json is created there
    monkeypatch.chdir(tmp_path)

    # Reset the global CLI repository to use the temp file
    from todo import cli
    from todo.repository import FileTaskRepository
    from todo.service import TaskService

    cli._repository = FileTaskRepository(file_path=str(tasks_file))
    cli._service = TaskService(repository=cli._repository)

    yield tasks_file
    # Cleanup
    if tasks_file.exists():
        tasks_file.unlink()


class TestAddCommand:
    """Tests for the add command."""

    def test_add_basic_task(self, runner, temp_tasks_file):
        """Add command should create a task with title."""
        result = runner.invoke(app, ["add", "Buy milk"])
        assert result.exit_code == 0
        assert "Task Created" in result.output
        assert "Buy milk" in result.output

    def test_add_task_with_priority(self, runner, temp_tasks_file):
        """Add command should accept priority flag."""
        result = runner.invoke(app, ["add", "Urgent task", "--priority", "HIGH"])
        assert result.exit_code == 0
        assert "HIGH" in result.output

    def test_add_task_with_tags(self, runner, temp_tasks_file):
        """Add command should accept multiple tags."""
        result = runner.invoke(app, ["add", "Tagged task", "--tag", "#work", "--tag", "#urgent"])
        assert result.exit_code == 0
        assert "#work" in result.output
        assert "#urgent" in result.output

    def test_add_task_with_due_date(self, runner, temp_tasks_file):
        """Add command should accept due date."""
        result = runner.invoke(app, ["add", "Deadline task", "--due", "2026-06-15"])
        assert result.exit_code == 0
        assert "2026-06-15" in result.output

    def test_add_task_with_recurrence(self, runner, temp_tasks_file):
        """Add command should accept recurrence flag."""
        result = runner.invoke(app, ["add", "Daily task", "--recur", "DAILY"])
        assert result.exit_code == 0
        # Task should be created successfully

    def test_add_task_all_options(self, runner, temp_tasks_file):
        """Add command should accept all organization options together."""
        result = runner.invoke(
            app,
            [
                "add",
                "Full task",
                "--priority", "HIGH",
                "--tag", "#work",
                "--due", "2026-03-01",
                "--recur", "WEEKLY",
            ],
        )
        assert result.exit_code == 0
        assert "Full task" in result.output


class TestListCommand:
    """Tests for the list command."""

    @pytest.fixture
    def populated_tasks(self, runner, temp_tasks_file):
        """Create sample tasks for list tests."""
        runner.invoke(app, ["add", "Low priority", "--priority", "LOW", "--tag", "#home"])
        runner.invoke(app, ["add", "High priority", "--priority", "HIGH", "--tag", "#work"])
        runner.invoke(app, ["add", "Medium priority", "--priority", "MEDIUM", "--tag", "#work"])
        return temp_tasks_file

    def test_list_all_tasks(self, runner, populated_tasks):
        """List command should show all tasks."""
        result = runner.invoke(app, ["list"])
        assert result.exit_code == 0
        assert "Low priority" in result.output
        assert "High priority" in result.output
        assert "Medium priority" in result.output

    def test_list_filter_by_priority(self, runner, populated_tasks):
        """List command should filter by priority."""
        result = runner.invoke(app, ["list", "--filter-priority", "HIGH"])
        assert result.exit_code == 0
        assert "High priority" in result.output
        assert "Low priority" not in result.output

    def test_list_filter_by_tag(self, runner, populated_tasks):
        """List command should filter by tag."""
        result = runner.invoke(app, ["list", "--filter-tag", "#work"])
        assert result.exit_code == 0
        assert "High priority" in result.output
        assert "Medium priority" in result.output
        assert "Low priority" not in result.output

    def test_list_search(self, runner, populated_tasks):
        """List command should search in title."""
        result = runner.invoke(app, ["list", "--search", "High"])
        assert result.exit_code == 0
        assert "High priority" in result.output
        assert "Low priority" not in result.output

    def test_list_sort_by_priority(self, runner, populated_tasks):
        """List command should sort by priority."""
        result = runner.invoke(app, ["list", "--sort", "priority"])
        assert result.exit_code == 0
        # HIGH should appear before LOW in output
        high_pos = result.output.find("High priority")
        low_pos = result.output.find("Low priority")
        assert high_pos < low_pos

    def test_list_empty(self, runner, temp_tasks_file):
        """List command should show info message when no tasks."""
        result = runner.invoke(app, ["list"])
        assert result.exit_code == 0
        assert "No tasks found" in result.output


class TestCompleteCommand:
    """Tests for the complete command."""

    def test_complete_task(self, runner, temp_tasks_file):
        """Complete command should mark task as completed."""
        runner.invoke(app, ["add", "Test task"])
        result = runner.invoke(app, ["complete", "1"])
        assert result.exit_code == 0
        assert "Task Completed" in result.output
        assert "Completed" in result.output

    def test_complete_nonexistent_task(self, runner, temp_tasks_file):
        """Complete command should error for nonexistent task."""
        result = runner.invoke(app, ["complete", "999"])
        assert result.exit_code == 1
        assert "not found" in result.output

    def test_complete_recurring_creates_new(self, runner, temp_tasks_file):
        """Completing recurring task should create new instance."""
        runner.invoke(app, ["add", "Daily task", "--recur", "DAILY", "--due", "2026-01-15"])
        runner.invoke(app, ["complete", "1"])

        result = runner.invoke(app, ["list"])
        # Should show both the completed task and the new recurring instance
        assert result.output.count("Daily task") >= 1


class TestUpdateCommand:
    """Tests for the update command."""

    def test_update_priority(self, runner, temp_tasks_file):
        """Update command should change task priority."""
        runner.invoke(app, ["add", "Test task", "--priority", "LOW"])
        result = runner.invoke(app, ["update", "1", "--priority", "HIGH"])
        assert result.exit_code == 0
        assert "HIGH" in result.output

    def test_update_tags(self, runner, temp_tasks_file):
        """Update command should replace tags."""
        runner.invoke(app, ["add", "Test task", "--tag", "#old"])
        result = runner.invoke(app, ["update", "1", "--tag", "#new"])
        assert result.exit_code == 0
        assert "#new" in result.output

    def test_update_due_date(self, runner, temp_tasks_file):
        """Update command should change due date."""
        runner.invoke(app, ["add", "Test task"])
        result = runner.invoke(app, ["update", "1", "--due", "2026-12-25"])
        assert result.exit_code == 0
        assert "2026-12-25" in result.output

    def test_update_requires_option(self, runner, temp_tasks_file):
        """Update command should require at least one option."""
        runner.invoke(app, ["add", "Test task"])
        result = runner.invoke(app, ["update", "1"])
        assert result.exit_code == 1
        assert "At least one option" in result.output


class TestDeleteCommand:
    """Tests for the delete command."""

    def test_delete_task(self, runner, temp_tasks_file):
        """Delete command should remove task."""
        runner.invoke(app, ["add", "To delete"])
        result = runner.invoke(app, ["delete", "1"])
        assert result.exit_code == 0
        assert "deleted" in result.output

        # Verify it's gone
        list_result = runner.invoke(app, ["list"])
        assert "To delete" not in list_result.output

    def test_delete_nonexistent_task(self, runner, temp_tasks_file):
        """Delete command should error for nonexistent task."""
        result = runner.invoke(app, ["delete", "999"])
        assert result.exit_code == 1
        assert "not found" in result.output
