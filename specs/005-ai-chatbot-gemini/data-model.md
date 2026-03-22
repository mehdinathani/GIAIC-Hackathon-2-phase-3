# Data Model: Gemini AI Chatbot (005-ai-chatbot-gemini)

**Date**: 2026-03-22

## Existing Entities (No Changes)

### Task

Already exists in `backend/todo/models.py`. No schema changes needed.

| Field | Type | Notes |
|-------|------|-------|
| id | int (PK) | Auto-increment |
| user_id | str (indexed) | Multi-tenant isolation |
| title | str (1-255) | Required |
| description | str | Optional, max 1000 |
| completed | bool | Default false |
| priority | PriorityEnum | HIGH, MEDIUM, LOW |
| tags | list[str] (JSON) | Must start with # |
| due_date | datetime | Optional |
| recurrence | RecurrenceEnum | NONE, DAILY, WEEKLY |
| created_at | datetime | Auto-set |
| updated_at | datetime | Auto-updated |

## New Entities

### Message

Persists chat messages for conversation history and context injection.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | int (PK) | Auto-increment | |
| user_id | str | NOT NULL, indexed | Multi-tenant isolation |
| role | MessageRole | NOT NULL | "user", "assistant", "tool" |
| content | str | NOT NULL | Message text content |
| tool_calls | JSON | Optional | Serialized tool call requests from AI |
| tool_results | JSON | Optional | Serialized tool execution results |
| created_at | datetime | NOT NULL, default now | Ordering and context window |

**Indexes**:
- `ix_message_user_id` on `user_id` (filter by user)
- `ix_message_user_created` on `(user_id, created_at DESC)` (context
  injection query: last N messages per user)

**State Transitions**: None — messages are append-only, never updated
or deleted (conversation history is immutable).

### MessageRole (Enum)

| Value | Description |
|-------|-------------|
| USER | Message from the human user |
| ASSISTANT | Response from the AI |

## Relationships

```
User (1) ──── (N) Message    [via user_id, no FK — user lives in frontend DB]
User (1) ──── (N) Task       [existing relationship, unchanged]
```

Messages reference Tasks only indirectly through tool call content
(e.g., tool_calls may contain `{"name": "add_task", "args": {...}}`).
No direct foreign key between Message and Task.

## DTOs (Pydantic Models)

### ChatRequest

```
{
  "message": str (1-10000 chars, required)
}
```

### ChatResponse

```
{
  "reply": str (AI's final text response),
  "tool_calls_made": [
    {
      "tool": str (tool name),
      "args": dict (tool arguments),
      "result": dict (tool execution result)
    }
  ]
}
```

### MessageResponse

```
{
  "id": int,
  "role": "user" | "assistant",
  "content": str,
  "tool_calls_made": list | null,
  "created_at": datetime (ISO 8601)
}
```

### MessageListResponse

```
{
  "messages": [MessageResponse],
  "count": int
}
```

## Migration Plan

- **Migration 003**: Add `message` table with all fields and indexes
- Backward-compatible: no changes to existing `task` table
- Rollback: DROP TABLE `message`
