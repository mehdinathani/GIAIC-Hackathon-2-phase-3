---
description: "Task list for Gemini AI Chatbot feature implementation"
---

# Tasks: Gemini AI Chatbot

**Input**: Design documents from `/specs/005-ai-chatbot-gemini/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Integration and unit tests included per Constitution Principle III (Test-First Development).

**Organization**: Tasks grouped by user story. US1 and US2 are both P1 priority and share foundational infrastructure. US3 and US4 are P2 and build on US1/US2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/todo/`, `frontend/src/`
- Tests: `backend/tests/unit/`, `backend/tests/integration/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Install new dependencies and configure environment for AI integration

- [x] T001 Add `google-genai>=1.0` and `mcp[cli]>=1.0` to `backend/pyproject.toml` dependencies and install
- [x] T002 [P] Add `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-2.0-flash` to `backend/.env` and `backend/.env.example`
- [x] T003 [P] Create package directories: `backend/todo/mcp/__init__.py` and `backend/todo/agents/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Message model, repository, and MCP tools that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 Add `MessageRole` enum and `Message` SQLModel entity to `backend/todo/models.py` per data-model.md (fields: id, user_id, role, content, tool_calls JSON, tool_results JSON, created_at; indexes on user_id and (user_id, created_at DESC))
- [x] T005 Add `ChatRequest`, `ChatResponse`, `ToolCallResult`, `MessageResponse`, `MessageListResponse` Pydantic DTOs to `backend/todo/models.py` per contracts/chat-api.yaml
- [x] T006 Create Alembic migration `backend/alembic/versions/003_add_messages.py` for the `message` table with indexes
- [x] T007 Implement `MessageRepository` class in `backend/todo/repository.py` with methods: `save_message(user_id, role, content, tool_calls?, tool_results?)`, `get_recent(user_id, limit=10)`, `get_history(user_id, limit=50)`
- [x] T008 Define all 6 MCP tool functions in `backend/todo/mcp/tools.py`: `add_task`, `get_tasks`, `get_task`, `update_task`, `complete_task`, `delete_task` — each accepting `user_id` as first param, using the existing `SQLModelTaskRepository` for DB operations, per contracts/mcp-tools.md
- [x] T009 Register MCP tools via `FastMCP` server instance in `backend/todo/mcp/__init__.py` and export a `TOOL_FUNCTIONS` list for Gemini integration
- [x] T010 Implement `ChatService` class in `backend/todo/agents/chat_service.py` with the agentic loop: `process_message(user_id, message) -> ChatResponse` — initializes `genai.Client()`, builds contents from history, runs manual function calling loop (disable auto), executes tools, saves messages, returns response per plan.md architecture
- [x] T011 [P] Write unit tests for all 6 MCP tool functions in `backend/tests/unit/test_mcp_tools.py` — mock the repository, verify correct params are passed, verify user_id filtering, verify error handling for non-existent tasks
- [x] T012 [P] Write unit tests for `ChatService` in `backend/tests/unit/test_chat_service.py` — mock Gemini client and repository, test: (a) simple text response (no tool calls), (b) single tool call flow, (c) multi-turn tool call flow, (d) Gemini API error handling

**Checkpoint**: Foundation ready — MCP tools, ChatService, and Message persistence all functional

---

## Phase 3: User Story 1 — Natural Language Task Creation (Priority: P1)

**Goal**: Users type natural language requests to create tasks. The AI extracts title, priority, due date, recurrence and calls `add_task`.

**Independent Test**: Send "I need to do laundry every Sunday" via POST /api/v1/chat and verify a task is created with WEEKLY recurrence and next Sunday due date.

### Implementation for User Story 1

- [x] T013 [US1] Create chat API router in `backend/todo/api/chat.py` with `POST /api/v1/chat` endpoint — accepts `ChatRequest`, uses `CurrentUser` dependency for auth, instantiates `ChatService` with `MessageRepository` and `SQLModelTaskRepository`, returns `ChatResponse`
- [x] T014 [US1] Register the chat router in `backend/todo/api/__init__.py` (or wherever the FastAPI app mounts routers) so `/api/v1/chat` is accessible
- [x] T015 [US1] Write integration test in `backend/tests/integration/test_chat_api.py` for `POST /api/v1/chat` — test: (a) unauthenticated request returns 401, (b) empty message returns 400, (c) message over 10000 chars returns 400, (d) valid message returns 200 with reply and tool_calls_made fields
- [x] T016 [US1] Craft the system instruction in `ChatService` that teaches Gemini to be a task management assistant — include: available tools, how to extract priority/due_date/recurrence from natural language, instruction to never fabricate task data, instruction to confirm actions taken

**Checkpoint**: User can send a natural language message via API and get a task created. Acceptance scenarios US1-1 through US1-4 are testable.

---

## Phase 4: User Story 2 — Conversational Task Queries (Priority: P1)

**Goal**: Users ask about their tasks in natural language. AI queries via `get_tasks`/`get_task` and presents human-friendly results.

**Independent Test**: Create tasks manually, then ask "What are my high priority tasks?" and verify the AI lists exactly the right tasks.

### Implementation for User Story 2

- [x] T017 [US2] Enhance system instruction in `ChatService` to teach Gemini how to format task query results — include: use `get_tasks` with filters for priority/status queries, present results as a clear list with task details, handle empty results gracefully
- [x] T018 [US2] Write integration test in `backend/tests/integration/test_chat_api.py` for query scenarios — test: (a) "Show my tasks" triggers `get_tasks` tool call, (b) "high priority tasks" passes priority=HIGH filter, (c) empty result produces friendly "no tasks" message

**Checkpoint**: Users can create AND query tasks via chat. Both US1 and US2 acceptance scenarios pass.

---

## Phase 5: User Story 3 — Bulk Task Operations via Reasoning (Priority: P2)

**Goal**: Users describe complex multi-task operations. AI reasons over results and makes multiple sequential tool calls.

**Independent Test**: Create 3 high-priority tasks, ask "Move all my high priority tasks to next Monday", verify all 3 due dates updated.

### Implementation for User Story 3

- [x] T019 [US3] Enhance system instruction to teach Gemini bulk operation patterns — include: how to chain `get_tasks` → iterate results → `update_task`/`complete_task` for each, how to summarize bulk results to the user, max iteration safety (cap at 20 tool calls per request)
- [x] T020 [US3] Add safety guard in `ChatService.process_message()` to limit tool call iterations to a maximum of 20 per request — return a partial result with warning if limit reached
- [x] T021 [US3] Write integration test for bulk operations in `backend/tests/integration/test_chat_api.py` — test: (a) "move all high priority tasks to Monday" triggers get_tasks then multiple update_task calls, (b) tool call limit is respected

**Checkpoint**: AI can perform multi-step reasoning and bulk operations. US3 acceptance scenarios pass.

---

## Phase 6: User Story 4 — Conversation History & Context (Priority: P2)

**Goal**: Chat history persists across sessions. Last 10 messages loaded as AI context. Frontend displays message history.

**Independent Test**: Send messages, refresh page, verify previous messages appear and AI references prior context.

### Implementation for User Story 4

- [x] T022 [US4] Add `GET /api/v1/chat/messages` endpoint to `backend/todo/api/chat.py` — accepts `limit` query param (default 50, max 100), uses `CurrentUser` for auth, returns `MessageListResponse` from `MessageRepository.get_history()`
- [x] T023 [US4] Write integration test for `GET /api/v1/chat/messages` in `backend/tests/integration/test_chat_api.py` — test: (a) returns messages in chronological order, (b) respects limit param, (c) only returns current user's messages (multi-tenant isolation)
- [x] T024 [P] [US4] Add `sendChatMessage(message: string)` and `getChatHistory(limit?: number)` functions to `frontend/src/lib/api.ts` using the existing `apiClient` pattern with JWT auth
- [x] T025 [P] [US4] Create `useChat` hook in `frontend/src/hooks/useChat.ts` — state: messages array, loading boolean, error string; methods: sendMessage (POST /api/v1/chat, append user + AI messages), loadHistory (GET /api/v1/chat/messages on mount)
- [x] T026 [US4] Create `ChatMessage` component in `frontend/src/components/chat/ChatMessage.tsx` — renders a single message bubble (user right-aligned blue, assistant left-aligned gray), shows tool call badges if present, displays timestamp
- [x] T027 [US4] Create `ChatInput` component in `frontend/src/components/chat/ChatInput.tsx` — text input with send button, disables during loading, submit on Enter key, max 10000 chars
- [x] T028 [US4] Create `ChatWindow` component in `frontend/src/components/chat/ChatWindow.tsx` — scrollable message list using `ChatMessage`, auto-scrolls to bottom on new messages, shows loading indicator during AI response
- [x] T029 [US4] Create chat page at `frontend/src/app/(dashboard)/chat/page.tsx` — uses `useChat` hook, renders `ChatWindow` + `ChatInput`, protected by auth middleware (existing), add "Chat" link to dashboard navigation in `frontend/src/app/(dashboard)/layout.tsx`

**Checkpoint**: Full end-to-end flow works — user chats in frontend, messages persist, history loads on refresh. All US4 acceptance scenarios pass.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Error handling, rate limiting, security hardening, and final validation

- [x] T030 Add Gemini API error handling in `ChatService`: catch `google.genai.errors.APIError`, return user-friendly 503 for connection errors, 429 for rate limit errors (Gemini HTTP 429), log full error details server-side
- [x] T031 [P] Add request validation in `POST /api/v1/chat`: reject messages > 10000 chars with 400, reject empty messages with 400
- [x] T032 [P] Add structured logging to `ChatService`: log each tool call with name/args/duration, log Gemini response latency, log total tool calls per request, include user_id as correlation context
- [x] T033 Write end-to-end integration test in `backend/tests/integration/test_chat_api.py` — full user journey: create task via chat → query tasks via chat → update task via chat → verify task state in DB
- [x] T034 Run `specs/005-ai-chatbot-gemini/quickstart.md` validation — verify all setup steps work, test the curl examples, confirm frontend chat page loads and functions

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 completion — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 — first user story, MVP target
- **US2 (Phase 4)**: Depends on Phase 2; enhances US1's system instruction
- **US3 (Phase 5)**: Depends on Phase 2; enhances system instruction from US1+US2
- **US4 (Phase 6)**: Depends on Phase 2 (backend) + US1 (need chat endpoint); frontend tasks are parallelizable
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (P1)**: Depends on Foundational only — creates the chat endpoint and first tool flow
- **US2 (P1)**: Depends on Foundational only — uses same endpoint, adds query instruction
- **US3 (P2)**: Depends on Foundational only — adds bulk reasoning to same service
- **US4 (P2)**: Backend depends on Foundational; frontend depends on US1 (needs working chat endpoint to test against)

### Within Each User Story

- Models → Repository → Service → API Route → Tests
- System instruction enhancements are incremental (each story adds to it)

### Parallel Opportunities

- T002 + T003 can run in parallel (no file overlap)
- T011 + T012 can run in parallel (different test files)
- T024 + T025 can run in parallel with T022 + T023 (frontend vs backend)
- T026 + T027 can run in parallel (different component files)
- T030 + T031 + T032 can run in parallel (different concerns, different files)

---

## Parallel Example: Phase 2 (Foundational)

```bash
# Sequential: models → migration → repo → tools → service
T004 → T005 → T006 → T007 → T008 → T009 → T010

# Parallel tests (after T008-T010):
T011 (test_mcp_tools.py) | T012 (test_chat_service.py)
```

## Parallel Example: User Story 4 (Frontend)

```bash
# Backend (sequential):
T022 → T023

# Frontend (parallel after T024):
T024 (api.ts) → T025 (useChat.ts) → T026 | T027 (components) → T028 → T029
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup (install deps, configure env)
2. Complete Phase 2: Foundational (models, tools, ChatService)
3. Complete Phase 3: US1 — Natural Language Task Creation
4. Complete Phase 4: US2 — Conversational Task Queries
5. **STOP and VALIDATE**: Test via curl/API — tasks can be created and queried via chat
6. Deploy backend for demo

### Incremental Delivery

1. Setup + Foundational → Core infrastructure ready
2. US1 → Create tasks via chat (MVP!) → Demo
3. US2 → Query tasks via chat → Demo
4. US3 → Bulk operations → Demo
5. US4 → Full frontend + history → Production-ready demo
6. Polish → Error handling, logging, validation → Release

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story
- Each user story is independently testable at its checkpoint
- MCP tool functions are shared between MCP server and Gemini — define once, use twice
- System instruction is built incrementally: US1 adds creation, US2 adds querying, US3 adds bulk patterns
- Gemini client is stateless — no `chats.create()`, all context built from DB messages
- Frontend is last priority — backend can be fully validated via curl/API first
