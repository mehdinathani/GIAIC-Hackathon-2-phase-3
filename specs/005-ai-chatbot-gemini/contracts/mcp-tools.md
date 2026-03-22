# MCP Tool Definitions: Gemini AI Chatbot

All tools receive `user_id` injected by the orchestration layer
(never passed by the AI). The AI sees simplified schemas without
`user_id`.

## add_task

**Description**: Create a new task for the user.

**Parameters** (AI-visible):

| Name | Type | Required | Description |
|------|------|----------|-------------|
| title | string | Yes | Task title (1-255 chars) |
| description | string | No | Task description |
| priority | string | No | HIGH, MEDIUM, or LOW (default: LOW) |
| due_date | string | No | ISO 8601 date (e.g., "2026-03-25") |
| recurrence | string | No | NONE, DAILY, or WEEKLY (default: NONE) |
| tags | list[string] | No | Tags (each must start with #) |

**Returns**: `{ "task_id": int, "title": str, "message": str }`

---

## get_tasks

**Description**: List tasks with optional filters.

**Parameters** (AI-visible):

| Name | Type | Required | Description |
|------|------|----------|-------------|
| status | string | No | "pending" or "completed" |
| priority | string | No | HIGH, MEDIUM, or LOW |
| search | string | No | Search in title/description |
| tag | string | No | Filter by tag |

**Returns**: `{ "tasks": [{ "id", "title", "priority", "due_date", "completed", "recurrence" }], "count": int }`

---

## get_task

**Description**: Get details of a specific task by ID.

**Parameters** (AI-visible):

| Name | Type | Required | Description |
|------|------|----------|-------------|
| task_id | int | Yes | The task ID |

**Returns**: `{ "id", "title", "description", "priority", "due_date", "completed", "recurrence", "tags", "created_at" }`

---

## update_task

**Description**: Update a task's fields.

**Parameters** (AI-visible):

| Name | Type | Required | Description |
|------|------|----------|-------------|
| task_id | int | Yes | The task ID to update |
| title | string | No | New title |
| description | string | No | New description |
| priority | string | No | New priority |
| due_date | string | No | New due date (ISO 8601) |
| recurrence | string | No | New recurrence rule |
| tags | list[string] | No | New tags |

**Returns**: `{ "task_id": int, "message": str }`

---

## complete_task

**Description**: Mark a task as completed.

**Parameters** (AI-visible):

| Name | Type | Required | Description |
|------|------|----------|-------------|
| task_id | int | Yes | The task ID to complete |

**Returns**: `{ "task_id": int, "message": str, "next_occurrence": str | null }`

Note: If the task has recurrence, a new task is created for the next
occurrence and `next_occurrence` contains the new due date.

---

## delete_task

**Description**: Delete a task permanently.

**Parameters** (AI-visible):

| Name | Type | Required | Description |
|------|------|----------|-------------|
| task_id | int | Yes | The task ID to delete |

**Returns**: `{ "task_id": int, "message": str }`

---

## Security

- All tools receive `user_id` from the authenticated JWT, injected
  by `ChatService` before tool execution.
- Tools MUST filter all database queries by `user_id`.
- If a task_id does not belong to the user, return an error (not a
  404 — to prevent enumeration).
