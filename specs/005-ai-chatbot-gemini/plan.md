# Implementation Plan: Gemini AI Chatbot

**Branch**: `005-ai-chatbot-gemini` | **Date**: 2026-03-22 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/005-ai-chatbot-gemini/spec.md`

## Summary

Build an AI-powered chat interface that enables natural language task
management using Google Gemini 2.0 Flash and the MCP protocol. Users
type requests like "Create a task to buy groceries tomorrow" and the
AI creates, queries, updates, and deletes tasks by invoking MCP tools
backed by the existing Task repository. Conversation history is
persisted in Neon PostgreSQL for context continuity.

## Technical Context

**Language/Version**: Python 3.13+ (Backend), TypeScript/Node.js 20+ (Frontend)
**Primary Dependencies**: FastAPI, google-genai, mcp[cli], SQLModel (Backend); Next.js 15+, Tailwind CSS (Frontend)
**Storage**: Neon PostgreSQL (async via asyncpg) — new `message` table
**Testing**: pytest + pytest-asyncio (Backend); manual testing (Frontend MVP)
**Target Platform**: Linux server (Backend), Vercel (Frontend)
**Project Type**: web (backend + frontend)
**Performance Goals**: <5s end-to-end for single tool call; <15s for bulk (up to 20 tasks)
**Constraints**: Gemini free tier (10 RPM, 250 RPD, 250K TPM); max 10 messages context window
**Scale/Scope**: Single user at a time (free tier); single conversation per user (MVP)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Evidence |
|---|-----------|--------|----------|
| I | MCP-First Architecture | PASS | All 6 task tools defined as MCP tools via `@mcp.tool()`. Same functions passed to Gemini. See `contracts/mcp-tools.md`. |
| II | Agentic Tool-Use | PASS | `ChatService` implements manual agentic loop: parse intent → tool calls → execute → respond. No hypothetical responses. |
| III | Test-First Development | PASS | Integration tests planned for all tools and the chat endpoint. Unit tests for tool functions and message persistence. |
| IV | Stateless Backend / Stateful DB | PASS | All conversation history persisted in `message` table. No in-memory state across requests. Gemini client is stateless (no `chats.create`). |
| V | Authentication & Multi-Tenancy | PASS | Chat endpoint uses existing `CurrentUser` JWT dependency. All tools receive `user_id` injected by service layer. MCP tools filter by `user_id`. |
| VI | Observability & Error Handling | PASS | Structured logging in ChatService. Gemini failures caught with user-friendly error responses (503). Tool call errors logged with correlation. |
| VII | Token Efficiency | PASS | Context limited to last 10 messages. System instruction is compact (~200 tokens). No summarization needed for MVP (10 messages ≈ 2K tokens). |
| VIII | Simplicity & YAGNI | PASS | 3 layers only (API → ChatService → Repository). No framework (LangChain, CrewAI). No ChatKit dependency. Custom chat UI ~100 lines. |

## Project Structure

### Documentation (this feature)

```text
specs/005-ai-chatbot-gemini/
├── plan.md              # This file
├── research.md          # Phase 0: Technology decisions
├── data-model.md        # Phase 1: Entity definitions
├── quickstart.md        # Phase 1: Setup guide
├── contracts/
│   ├── chat-api.yaml    # OpenAPI contract for chat endpoints
│   └── mcp-tools.md     # MCP tool schemas
└── tasks.md             # Phase 2 (/sp.tasks - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── todo/
│   ├── api/
│   │   ├── routes.py        # Existing task CRUD endpoints
│   │   ├── chat.py          # NEW: Chat API routes (POST /chat, GET /chat/messages)
│   │   └── deps.py          # Existing auth deps (reused)
│   ├── mcp/
│   │   ├── __init__.py      # NEW: MCP server instance
│   │   └── tools.py         # NEW: MCP tool definitions (6 tools)
│   ├── agents/
│   │   ├── __init__.py      # NEW: Package init
│   │   └── chat_service.py  # NEW: Gemini agent loop orchestration
│   ├── models.py            # MODIFIED: Add Message model + DTOs
│   ├── repository.py        # MODIFIED: Add MessageRepository
│   ├── db/
│   │   └── session.py       # Existing (unchanged)
│   └── ...                  # Existing files (unchanged)
├── alembic/
│   └── versions/
│       └── 003_add_messages.py  # NEW: Migration for message table
└── tests/
    ├── unit/
    │   ├── test_mcp_tools.py    # NEW: Unit tests for tool functions
    │   └── test_chat_service.py # NEW: Unit tests for agent loop
    └── integration/
        └── test_chat_api.py     # NEW: Integration tests for chat endpoints

frontend/
├── src/
│   ├── app/
│   │   └── (dashboard)/
│   │       └── chat/
│   │           └── page.tsx     # NEW: Chat page
│   ├── components/
│   │   └── chat/
│   │       ├── ChatWindow.tsx   # NEW: Message list + scroll
│   │       ├── ChatInput.tsx    # NEW: Message input + send button
│   │       └── ChatMessage.tsx  # NEW: Single message bubble
│   ├── hooks/
│   │   └── useChat.ts           # NEW: Chat state management hook
│   └── lib/
│       └── api.ts               # MODIFIED: Add chat API functions
```

**Structure Decision**: Web application pattern (backend/ + frontend/)
as established in Phase II. New files added within existing directory
structure. No new top-level directories.

## Architecture

### Backend Flow

```
┌─────────┐     ┌──────────┐     ┌─────────────┐     ┌──────────┐
│  Client  │────▶│ chat.py  │────▶│ ChatService │────▶│  Gemini  │
│ (POST)   │     │ (route)  │     │ (agent loop)│     │   API    │
└─────────┘     └──────────┘     └─────────────┘     └──────────┘
                     │                  │                    │
                     │                  │    ┌───────────┐   │
                     │                  ├───▶│ MCP Tools │◀──┘
                     │                  │    └───────────┘  (function_calls)
                     │                  │         │
                     │                  │    ┌─────────┐
                     │                  └───▶│  Task   │
                     │                       │  Repo   │
                     │                       └─────────┘
                     │                            │
                     │           ┌────────────────┘
                     │           ▼
                     │    ┌─────────────┐
                     └───▶│  Message    │
                          │  Repo      │
                          └─────────────┘
                               │
                          ┌────▼────┐
                          │ Neon DB │
                          └─────────┘
```

### Agent Loop Detail

```python
# Pseudocode for ChatService.process_message()
async def process_message(user_id, user_message):
    # 1. Save user message to DB
    await msg_repo.save(user_id, "user", user_message)

    # 2. Load context (last 10 messages)
    history = await msg_repo.get_recent(user_id, limit=10)

    # 3. Build Gemini contents from history
    contents = build_contents(history)

    # 4. System instruction
    system = "You are a task management assistant. Use tools to manage
              the user's tasks. Never fabricate task data."

    # 5. Agentic loop
    tool_calls_made = []
    while True:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=GenerateContentConfig(
                system_instruction=system,
                tools=TOOL_FUNCTIONS,
                automatic_function_calling={"disable": True},
            ),
        )

        if not response.function_calls:
            break  # Final text response

        # Preserve model response in contents
        contents.append(response.candidates[0].content)

        # Execute each tool call
        fc_parts = []
        for fc in response.function_calls:
            result = await execute_tool(fc.name, fc.args, user_id)
            tool_calls_made.append({"tool": fc.name, "args": dict(fc.args), "result": result})
            fc_parts.append(Part.from_function_response(
                name=fc.name, response=result
            ))

        contents.append(Content(role="user", parts=fc_parts))

    # 6. Save assistant response to DB
    reply = response.text
    await msg_repo.save(user_id, "assistant", reply, tool_calls_made)

    return ChatResponse(reply=reply, tool_calls_made=tool_calls_made)
```

### New Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| google-genai | >=1.0 | Gemini AI SDK (function calling) |
| mcp[cli] | >=1.0 | MCP protocol SDK (tool definitions) |

Added to `backend/pyproject.toml` under `[project.dependencies]`.

## Complexity Tracking

> No constitution violations. All gates pass.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| N/A | N/A | N/A |
