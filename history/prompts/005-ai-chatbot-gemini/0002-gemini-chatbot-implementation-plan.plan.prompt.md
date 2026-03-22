---
id: 0002
title: Gemini Chatbot Implementation Plan
stage: plan
date: 2026-03-22
surface: agent
model: claude-sonnet-4-6
feature: 005-ai-chatbot-gemini
branch: 005-ai-chatbot-gemini
user: human
command: /sp.plan
labels: ["plan", "gemini", "mcp", "architecture", "ai-chatbot"]
links:
  spec: specs/005-ai-chatbot-gemini/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/005-ai-chatbot-gemini/plan.md
  - specs/005-ai-chatbot-gemini/research.md
  - specs/005-ai-chatbot-gemini/data-model.md
  - specs/005-ai-chatbot-gemini/quickstart.md
  - specs/005-ai-chatbot-gemini/contracts/chat-api.yaml
  - specs/005-ai-chatbot-gemini/contracts/mcp-tools.md
  - CLAUDE.md
tests:
  - null
---

## Prompt

# Implementation Plan: Phase III (Gemini + MCP)

## Summary
We will build a FastAPI-based AI Orchestrator. We will use the **Official MCP SDK** to define tools. To use Gemini's free quota while following OpenAI patterns, we will use the `langchain-google-genai` or `google-generativeai` library but wrap it in an **Agent class** that mimics the OpenAI Agents SDK behavior.

## Technical Context
- **Gemini Integration**: Use `GEMINI_API_KEY` from environment variables.
- **MCP Tools**:
    - `add_task(title, description, priority, due_date, recurrence)`
    - `get_tasks(status, priority)`
    - `mark_complete(task_id)`
    - `delete_task(task_id)`

## Project Structure
- `backend/todo/mcp/tools.py`: Python functions decorated as MCP tools.
- `backend/todo/agents/gemini_agent.py`: Logic for Gemini to pick and execute tools.
- `backend/todo/api/chat.py`: API routes for the chatbot.

## Success Criteria
- AI successfully completes a task when told "I'm done with the grocery list."
- AI correctly refuses to modify tasks belonging to other users.

## Response snapshot

Generated full implementation plan with 6 artifacts:
1. **research.md** — 6 technology decisions (google-genai SDK, MCP integration strategy, custom agent loop, single-conversation persistence, custom chat UI, model selection gemini-2.0-flash)
2. **data-model.md** — Message entity with user_id isolation, MessageRole enum, 4 DTOs
3. **contracts/chat-api.yaml** — OpenAPI spec for POST /api/v1/chat and GET /api/v1/chat/messages
4. **contracts/mcp-tools.md** — 6 MCP tool schemas (add_task, get_tasks, get_task, update_task, complete_task, delete_task)
5. **quickstart.md** — Setup guide for Gemini API key, dependencies, migration, and testing
6. **plan.md** — Full plan with constitution check (all 8 principles PASS), architecture diagram, agent loop pseudocode, project structure

Key architectural decisions: Use `google-genai` (not deprecated google-generativeai); define tools as plain Python functions shared between MCP and Gemini; custom agent loop (no LangChain/CrewAI); single conversation per user for MVP.

## Outcome

- ✅ Impact: Complete implementation plan with all Phase 0 + Phase 1 artifacts
- 🧪 Tests: N/A (planning phase)
- 📁 Files: plan.md, research.md, data-model.md, quickstart.md, contracts/chat-api.yaml, contracts/mcp-tools.md
- 🔁 Next prompts: /sp.tasks to generate implementation task list
- 🧠 Reflection: Research revealed gemini-1.5-flash is deprecated; updated to gemini-2.0-flash. MCP+Gemini dual-registration pattern avoids translation layer complexity.

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
