"""ChatService: Gemini-powered agentic loop for task management.

Implements the core agent loop:
User message → save to DB → load context → Gemini → tool calls → response.
"""

import logging
import os
from typing import Any

from google import genai
from google.genai.types import AutomaticFunctionCallingConfig, Content, GenerateContentConfig, Part

from sqlalchemy.ext.asyncio import AsyncSession

from todo.mcp.tools import (
    TOOL_FUNCTIONS,
    add_task,
    complete_task,
    delete_task,
    get_task,
    get_tasks,
    update_task,
)
from todo.models import ChatResponse, MessageRole, ToolCallResult
from todo.repository import MessageRepository

logger = logging.getLogger(__name__)

# Map tool names to their async functions
_TOOL_MAP: dict[str, Any] = {
    "add_task": add_task,
    "get_tasks": get_tasks,
    "get_task": get_task,
    "update_task": update_task,
    "complete_task": complete_task,
    "delete_task": delete_task,
}

SYSTEM_INSTRUCTION = """You are a helpful task management assistant. You help users manage their todo tasks through natural language.

Available capabilities:
- Create tasks with title, description, priority (HIGH/MEDIUM/LOW), due dates, recurrence (DAILY/WEEKLY), and tags
- List and search tasks with filters (status, priority, tags, search text)
- Get details of specific tasks
- Update task fields (title, description, priority, due date, recurrence, tags)
- Mark tasks as completed (recurring tasks automatically create next occurrence)
- Delete tasks permanently

Rules:
- ALWAYS use tools to manage tasks. Never fabricate task data or IDs.
- When creating tasks, extract priority, due dates, and recurrence from natural language.
- Tags must start with '#'. If the user mentions categories, convert them to tags.
- When listing tasks, use appropriate filters based on the user's question.
- After performing actions, confirm what was done with a brief, friendly summary.
- If a tool returns an error, explain it clearly to the user.
- For bulk operations, query tasks first with get_tasks, then operate on each result.
- Be concise but informative in responses."""

MAX_TOOL_CALLS = 20


class ChatService:
    """Orchestrates the Gemini agent loop with MCP tool execution."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.msg_repo = MessageRepository(session)
        self.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

    async def process_message(self, user_id: str, message: str) -> ChatResponse:
        """Process a user message through the agentic loop."""
        # 1. Save user message
        await self.msg_repo.save_message(user_id, MessageRole.USER, message)

        # 2. Load context (last 10 messages)
        history = await self.msg_repo.get_recent(user_id, limit=10)

        # 3. Build Gemini contents from history
        contents = []
        for msg in history:
            role = "user" if msg.role == MessageRole.USER else "model"
            contents.append(Content(role=role, parts=[Part.from_text(text=msg.content)]))

        # 4. Agentic loop
        tool_calls_made: list[ToolCallResult] = []
        total_tool_calls = 0

        while True:
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        tools=TOOL_FUNCTIONS,
                        automatic_function_calling=AutomaticFunctionCallingConfig(disable=True),
                    ),
                )
            except Exception as e:
                logger.error("Gemini API error: %s", e, exc_info=True)
                error_reply = "I'm sorry, I'm having trouble processing your request right now. Please try again later."
                await self.msg_repo.save_message(
                    user_id, MessageRole.ASSISTANT, error_reply
                )
                return ChatResponse(reply=error_reply, tool_calls_made=tool_calls_made)

            # Check for function calls
            if not response.function_calls:
                break

            # Safety: cap tool call iterations
            total_tool_calls += len(response.function_calls)
            if total_tool_calls > MAX_TOOL_CALLS:
                logger.warning(
                    "Tool call limit reached for user %s (%d calls)",
                    user_id,
                    total_tool_calls,
                )
                break

            # Preserve model response in contents
            contents.append(response.candidates[0].content)

            # Execute each tool call
            fc_parts = []
            for fc in response.function_calls:
                logger.info(
                    "Executing tool: %s args=%s user=%s",
                    fc.name,
                    dict(fc.args) if fc.args else {},
                    user_id,
                )
                result = await self._execute_tool(fc.name, fc.args or {}, user_id)
                tool_calls_made.append(
                    ToolCallResult(
                        tool=fc.name,
                        args=dict(fc.args) if fc.args else {},
                        result=result,
                    )
                )
                fc_parts.append(
                    Part.from_function_response(name=fc.name, response=result)
                )

            contents.append(Content(role="user", parts=fc_parts))

        # 5. Extract reply text
        reply = response.text if response.text else "I've completed the requested actions."

        # 6. Save assistant response with tool call metadata
        tc_data = [tc.model_dump() for tc in tool_calls_made] if tool_calls_made else None
        await self.msg_repo.save_message(
            user_id, MessageRole.ASSISTANT, reply, tool_calls=tc_data
        )

        return ChatResponse(reply=reply, tool_calls_made=tool_calls_made)

    async def _execute_tool(
        self, name: str, args: dict[str, Any], user_id: str
    ) -> dict[str, Any]:
        """Execute a tool function by name, injecting user_id and session."""
        func = _TOOL_MAP.get(name)
        if func is None:
            return {"error": f"Unknown tool: {name}"}
        try:
            return await func(user_id=user_id, session=self.session, **args)
        except Exception as e:
            logger.error("Tool execution error: %s(%s) - %s", name, args, e, exc_info=True)
            return {"error": f"Tool execution failed: {str(e)}"}
