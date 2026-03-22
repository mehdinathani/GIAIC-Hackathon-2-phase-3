"""Unit tests for ChatService agent loop."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from todo.agents.chat_service import ChatService, MAX_TOOL_CALLS
from todo.models import ChatResponse, Message, MessageRole


def _make_message(role: MessageRole, content: str, **kwargs) -> Message:
    defaults = {
        "id": 1,
        "user_id": "user-1",
        "role": role,
        "content": content,
        "tool_calls": None,
        "tool_results": None,
        "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
    }
    defaults.update(kwargs)
    return Message(**defaults)


def _mock_gemini_text_response(text: str):
    """Create a mock Gemini response with text only (no function calls)."""
    response = MagicMock()
    response.function_calls = None
    response.text = text
    return response


def _mock_gemini_fc_response(calls: list[dict]):
    """Create a mock Gemini response with function calls."""
    response = MagicMock()
    fc_mocks = []
    for call in calls:
        fc = MagicMock()
        fc.name = call["name"]
        fc.args = call.get("args", {})
        fc_mocks.append(fc)
    response.function_calls = fc_mocks
    response.text = None
    # For contents append
    response.candidates = [MagicMock()]
    response.candidates[0].content = MagicMock()
    return response


@pytest.mark.asyncio
class TestChatServiceSimpleResponse:
    """Test simple text response (no tool calls)."""

    async def test_returns_text_response(self):
        session = AsyncMock()

        with patch("todo.agents.chat_service.genai") as mock_genai, \
             patch.object(ChatService, "__init__", lambda self, s: None):
            service = ChatService.__new__(ChatService)
            service.session = session
            service.msg_repo = AsyncMock()
            service.msg_repo.get_recent = AsyncMock(return_value=[])
            service.msg_repo.save_message = AsyncMock(return_value=_make_message(MessageRole.USER, "hi"))
            service.client = MagicMock()
            service.model = "gemini-2.0-flash"

            service.client.models.generate_content = MagicMock(
                return_value=_mock_gemini_text_response("Hello! How can I help?")
            )

            result = await service.process_message("user-1", "hi")

        assert isinstance(result, ChatResponse)
        assert result.reply == "Hello! How can I help?"
        assert result.tool_calls_made == []
        # Verify messages saved (user + assistant)
        assert service.msg_repo.save_message.call_count == 2


@pytest.mark.asyncio
class TestChatServiceSingleToolCall:
    """Test single tool call flow."""

    async def test_executes_tool_and_returns_response(self):
        session = AsyncMock()

        with patch.object(ChatService, "__init__", lambda self, s: None):
            service = ChatService.__new__(ChatService)
            service.session = session
            service.msg_repo = AsyncMock()
            service.msg_repo.get_recent = AsyncMock(return_value=[])
            service.msg_repo.save_message = AsyncMock(return_value=_make_message(MessageRole.USER, "test"))
            service.client = MagicMock()
            service.model = "gemini-2.0-flash"

            # First call returns function call, second returns text
            fc_response = _mock_gemini_fc_response([
                {"name": "add_task", "args": {"title": "Buy groceries"}}
            ])
            text_response = _mock_gemini_text_response("I've created 'Buy groceries' for you!")

            service.client.models.generate_content = MagicMock(
                side_effect=[fc_response, text_response]
            )

            # Mock tool execution via _TOOL_MAP
            with patch.dict("todo.agents.chat_service._TOOL_MAP", {
                "add_task": AsyncMock(return_value={"task_id": 1, "title": "Buy groceries", "message": "Created"}),
                "get_tasks": AsyncMock(), "get_task": AsyncMock(),
                "update_task": AsyncMock(), "complete_task": AsyncMock(), "delete_task": AsyncMock(),
            }):
                result = await service.process_message("user-1", "Add buy groceries")

        assert result.reply == "I've created 'Buy groceries' for you!"
        assert len(result.tool_calls_made) == 1
        assert result.tool_calls_made[0].tool == "add_task"


@pytest.mark.asyncio
class TestChatServiceMultiTurnToolCalls:
    """Test multi-turn tool call flow."""

    async def test_multiple_sequential_tool_calls(self):
        session = AsyncMock()

        with patch.object(ChatService, "__init__", lambda self, s: None):
            service = ChatService.__new__(ChatService)
            service.session = session
            service.msg_repo = AsyncMock()
            service.msg_repo.get_recent = AsyncMock(return_value=[])
            service.msg_repo.save_message = AsyncMock(return_value=_make_message(MessageRole.USER, "test"))
            service.client = MagicMock()
            service.model = "gemini-2.0-flash"

            # Turn 1: get_tasks, Turn 2: update_task, Turn 3: text
            fc1 = _mock_gemini_fc_response([{"name": "get_tasks", "args": {"priority": "HIGH"}}])
            fc2 = _mock_gemini_fc_response([{"name": "update_task", "args": {"task_id": 1, "due_date": "2026-03-29"}}])
            text = _mock_gemini_text_response("Done! Moved your task to Monday.")

            service.client.models.generate_content = MagicMock(side_effect=[fc1, fc2, text])

            with patch.dict("todo.agents.chat_service._TOOL_MAP", {
                "get_tasks": AsyncMock(return_value={"tasks": [{"id": 1, "title": "A"}], "count": 1}),
                "update_task": AsyncMock(return_value={"task_id": 1, "message": "Updated"}),
                "add_task": AsyncMock(), "get_task": AsyncMock(),
                "complete_task": AsyncMock(), "delete_task": AsyncMock(),
            }):
                result = await service.process_message("user-1", "Move high priority to Monday")

        assert len(result.tool_calls_made) == 2
        assert result.tool_calls_made[0].tool == "get_tasks"
        assert result.tool_calls_made[1].tool == "update_task"


@pytest.mark.asyncio
class TestChatServiceErrorHandling:
    """Test Gemini API error handling."""

    async def test_gemini_error_returns_friendly_message(self):
        session = AsyncMock()

        with patch.object(ChatService, "__init__", lambda self, s: None):
            service = ChatService.__new__(ChatService)
            service.session = session
            service.msg_repo = AsyncMock()
            service.msg_repo.get_recent = AsyncMock(return_value=[])
            service.msg_repo.save_message = AsyncMock(return_value=_make_message(MessageRole.USER, "test"))
            service.client = MagicMock()
            service.model = "gemini-2.0-flash"

            service.client.models.generate_content = MagicMock(
                side_effect=Exception("API Error: rate limit exceeded")
            )

            result = await service.process_message("user-1", "hello")

        assert "sorry" in result.reply.lower() or "trouble" in result.reply.lower()
        # Should still save the error response
        assert service.msg_repo.save_message.call_count == 2
