"""MCP (Model Context Protocol) tools for AI-powered task management.

Exports TOOL_FUNCTIONS for Gemini function-calling integration.
"""

from todo.mcp.tools import (
    TOOL_FUNCTIONS,
    add_task,
    complete_task,
    delete_task,
    get_task,
    get_tasks,
    update_task,
)

__all__ = [
    "TOOL_FUNCTIONS",
    "add_task",
    "complete_task",
    "delete_task",
    "get_task",
    "get_tasks",
    "update_task",
]
