"""Integration tests for Chat API endpoints."""

import os
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, AsyncMock, MagicMock

import jwt
from httpx import AsyncClient, ASGITransport

# Set test environment variables before importing app
os.environ["BETTER_AUTH_SECRET"] = "test-secret-at-least-32-characters-long"
os.environ["DATABASE_URL"] = ""
os.environ["GEMINI_API_KEY"] = "test-key"

from todo.api import create_app
from todo.models import ChatResponse, Message, MessageRole


def create_test_jwt(user_id: str = "test-user-123") -> str:
    payload = {
        "sub": user_id,
        "email": f"{user_id}@test.com",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, os.environ["BETTER_AUTH_SECRET"], algorithm="HS256")


@pytest.fixture
def auth_headers():
    token = create_test_jwt()
    return {"Authorization": f"Bearer {token}"}


def _mock_gemini_text_response(text: str):
    response = MagicMock()
    response.function_calls = None
    response.text = text
    return response


def _mock_gemini_fc_response(calls: list[dict]):
    response = MagicMock()
    fc_mocks = []
    for call in calls:
        fc = MagicMock()
        fc.name = call["name"]
        fc.args = call.get("args", {})
        fc_mocks.append(fc)
    response.function_calls = fc_mocks
    response.text = None
    response.candidates = [MagicMock()]
    response.candidates[0].content = MagicMock()
    return response


# =============================================================================
# Authentication Tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_requires_auth():
    """POST /api/v1/chat requires authentication."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/chat", json={"message": "hello"}
        )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_chat_messages_requires_auth():
    """GET /api/v1/chat/messages requires authentication."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/chat/messages")
    assert response.status_code == 401


# =============================================================================
# Validation Tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_empty_message_returns_422(auth_headers):
    """Empty message should be rejected."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/chat", json={"message": ""}, headers=auth_headers
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_chat_overlong_message_returns_422(auth_headers):
    """Message over 10000 chars should be rejected."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/chat",
            json={"message": "x" * 10001},
            headers=auth_headers,
        )
    assert response.status_code == 422


# =============================================================================
# Chat Endpoint Tests (mocked Gemini + DB)
# =============================================================================


@pytest.mark.asyncio
async def test_chat_valid_message_returns_response(auth_headers):
    """Valid message returns 200 with reply and tool_calls_made."""
    app = create_app()

    mock_session = AsyncMock()

    with patch("todo.api.chat.ChatService") as MockService:
        mock_instance = AsyncMock()
        mock_instance.process_message = AsyncMock(
            return_value=ChatResponse(
                reply="Hello! How can I help you manage your tasks?",
                tool_calls_made=[],
            )
        )
        MockService.return_value = mock_instance

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/chat",
                json={"message": "hello"},
                headers=auth_headers,
            )

    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert "tool_calls_made" in data
    assert data["reply"] == "Hello! How can I help you manage your tasks?"


@pytest.mark.asyncio
async def test_chat_with_tool_calls(auth_headers):
    """Chat response includes tool call data when tools are used."""
    app = create_app()

    with patch("todo.api.chat.ChatService") as MockService:
        from todo.models import ToolCallResult

        mock_instance = AsyncMock()
        mock_instance.process_message = AsyncMock(
            return_value=ChatResponse(
                reply="I've created 'Buy groceries' for you!",
                tool_calls_made=[
                    ToolCallResult(
                        tool="add_task",
                        args={"title": "Buy groceries"},
                        result={"task_id": 1, "title": "Buy groceries", "message": "Created"},
                    )
                ],
            )
        )
        MockService.return_value = mock_instance

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/chat",
                json={"message": "Add buy groceries task"},
                headers=auth_headers,
            )

    assert response.status_code == 200
    data = response.json()
    assert len(data["tool_calls_made"]) == 1
    assert data["tool_calls_made"][0]["tool"] == "add_task"


# =============================================================================
# Message History Tests
# =============================================================================


@pytest.mark.asyncio
async def test_get_messages_returns_history(auth_headers):
    """GET /api/v1/chat/messages returns message history."""
    app = create_app()
    now = datetime.now(timezone.utc)

    mock_messages = [
        Message(
            id=1,
            user_id="test-user-123",
            role=MessageRole.USER,
            content="hello",
            created_at=now,
        ),
        Message(
            id=2,
            user_id="test-user-123",
            role=MessageRole.ASSISTANT,
            content="Hi there!",
            created_at=now,
        ),
    ]

    with patch("todo.api.chat.MessageRepository") as MockRepo:
        MockRepo.return_value.get_history = AsyncMock(return_value=mock_messages)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/chat/messages", headers=auth_headers
            )

    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 2
    assert len(data["messages"]) == 2
    assert data["messages"][0]["role"] == "user"
    assert data["messages"][1]["role"] == "assistant"
