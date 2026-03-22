# Research: Gemini AI Chatbot (005-ai-chatbot-gemini)

**Date**: 2026-03-22
**Status**: Complete

## Decision 1: Gemini Python SDK

**Decision**: Use `google-genai` (unified SDK, v1.x+)

**Rationale**: The legacy `google-generativeai` package is deprecated.
The new `google-genai` SDK provides a cleaner API with automatic
function introspection from Python type hints.

**Alternatives Considered**:
- `google-generativeai` — Deprecated, no longer maintained
- `langchain-google-genai` — Adds unnecessary LangChain dependency
- OpenAI-compatible proxy — Extra infrastructure, not needed

**Key API Patterns**:
```python
from google import genai
from google.genai import types

client = genai.Client()  # reads GEMINI_API_KEY from env

# Manual agentic loop (disable auto function calling)
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=contents,
    config=types.GenerateContentConfig(
        tools=[python_function],
        automatic_function_calling={"disable": True},
    ),
)

# Check for tool calls
if response.function_calls:
    for fc in response.function_calls:
        result = execute_tool(fc.name, fc.args)
        # Build Part.from_function_response and loop
```

**Free Tier Limits (2026)**:
| Model | RPM | RPD | TPM |
|---|---|---|---|
| Gemini 2.5 Flash | 10 | 250 | 250,000 |
| Gemini 2.5 Flash-Lite | 15 | 1,000 | 250,000 |

## Decision 2: MCP Integration Strategy

**Decision**: Define tools as plain Python async functions. Register
them as MCP tools via `FastMCP` for protocol compliance. Pass the
same functions to Gemini's `generate_content(tools=[...])` for AI
invocation.

**Rationale**: Gemini auto-introspects Python functions (type hints +
docstrings). MCP's `@mcp.tool()` decorator also introspects the same
way. By defining tools as plain functions, we avoid a translation
layer and satisfy both MCP and Gemini interfaces with one codebase.

**Alternatives Considered**:
- `fastapi-mcp` (auto-expose FastAPI endpoints) — Conflates HTTP API
  with tool semantics; tool names would be endpoint paths, not
  semantic names like `add_task`
- MCP-only with schema translation to Gemini — Extra complexity,
  violates YAGNI
- Gemini-only without MCP — Violates Constitution Principle I

**Packages**:
```
pip install "mcp[cli]"  # Official MCP SDK with FastMCP built-in
```

**MCP Tool Definition**:
```python
from mcp.server.fastmcp import FastMCP

mcp_server = FastMCP("Todo Tools")

@mcp_server.tool()
async def add_task(
    user_id: str,
    title: str,
    description: str | None = None,
    priority: str = "LOW",
    due_date: str | None = None,
    recurrence: str = "NONE",
) -> dict:
    """Create a new task for the user."""
    ...
```

## Decision 3: Agent Architecture

**Decision**: Custom agentic loop in `ChatService` using Gemini's
manual function calling mode.

**Rationale**: The agent loop is simple (5-20 lines): send message →
check for function_calls → execute → send results back → repeat.
No framework (LangChain, CrewAI, OpenAI Agents SDK) is needed for
this. Aligns with YAGNI.

**Flow**:
```
User Message
  → Save to DB
  → Load last 10 messages as context
  → Build Gemini `contents` (with system instruction)
  → client.models.generate_content(tools=TOOLS, auto_fc=disabled)
  → WHILE response.function_calls:
      Execute each tool call
      Build function_response parts
      Append to contents
      generate_content again
  → Save assistant response to DB
  → Return ChatResponse
```

## Decision 4: Conversation Persistence

**Decision**: Single conversation per user (MVP). Store messages
in a `Message` table with `user_id`, `role`, `content`,
`tool_calls`, `tool_results`.

**Rationale**: The spec assumes single conversation per user for MVP.
A `Conversation` table is unnecessary complexity at this stage — we
can query messages by `user_id` directly with ORDER BY + LIMIT.

**Alternatives Considered**:
- Separate Conversation table — Not needed for MVP (single convo)
- In-memory context — Violates Constitution Principle IV (Stateless
  Backend / Stateful DB)
- Redis for context caching — Over-engineering for free tier usage

## Decision 5: Frontend Chat UI

**Decision**: Custom chat component in Next.js using existing
`apiClient` patterns. No OpenAI ChatKit dependency for MVP.

**Rationale**: Adding ChatKit introduces a new dependency with its own
patterns and state management. A simple custom chat UI (message list +
input + loading state) is ~100 lines of React and uses the existing
fetch-based API client. ChatKit can be adopted later if needed.

**Alternatives Considered**:
- OpenAI ChatKit — Heavier dependency, learning curve, may not
  integrate well with our custom auth
- Vercel AI SDK — Good streaming support but adds complexity
- Custom with WebSocket — Over-engineering; HTTP POST is sufficient
  for MVP latency targets

## Decision 6: Model Selection

**Decision**: Use `gemini-2.5-flash` (or `gemini-2.0-flash` as
fallback) instead of the originally proposed `gemini-1.5-flash`.

**Rationale**: Gemini 1.5 models are deprecated in the new SDK.
Gemini 2.5 Flash offers better function calling, thinking support,
and is available on the free tier with 10 RPM / 250 RPD.

**Configuration**: Model name stored in environment variable
`GEMINI_MODEL` with default `gemini-2.0-flash` (most stable free
tier option).
