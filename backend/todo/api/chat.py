"""Chat API routes for Gemini-powered task management."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from todo.agents.chat_service import ChatService
from todo.api.deps import CurrentUser, DbSession
from todo.models import ChatRequest, ChatResponse, MessageListResponse, MessageResponse
from todo.repository import MessageRepository

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def send_message(
    body: ChatRequest,
    user_id: CurrentUser,
    session: DbSession,
) -> ChatResponse:
    """Send a message to the AI assistant and get a response."""
    service = ChatService(session)
    return await service.process_message(user_id, body.message)


@router.get("/messages", response_model=MessageListResponse)
async def get_messages(
    user_id: CurrentUser,
    session: DbSession,
    limit: int = Query(default=50, ge=1, le=100),
) -> MessageListResponse:
    """Get chat message history for the current user."""
    repo = MessageRepository(session)
    messages = await repo.get_history(user_id, limit=limit)
    return MessageListResponse(
        messages=[MessageResponse.from_message(m) for m in messages],
        count=len(messages),
    )
