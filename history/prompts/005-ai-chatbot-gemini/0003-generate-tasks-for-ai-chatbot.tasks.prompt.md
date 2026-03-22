---
id: 0003
title: Generate Tasks for AI Chatbot
stage: tasks
date: 2026-03-22
surface: agent
model: claude-sonnet-4-6
feature: 005-ai-chatbot-gemini
branch: 005-ai-chatbot-gemini
user: human
command: /sp.tasks
labels: ["tasks", "ai-chatbot", "gemini", "mcp", "phase3"]
links:
  spec: specs/005-ai-chatbot-gemini/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/005-ai-chatbot-gemini/tasks.md
tests:
  - null
---

## Prompt

# Tasks: Phase III - AI Chatbot (Gemini)

## Phase 1: Foundational (Model & Tools)
- [ ] T001 Install dependencies: `uv add mcp google-generativeai langchain-google-genai`
- [ ] T002 Setup `.env` with `GEMINI_API_KEY`
- [ ] T003 Create `Conversation` and `Message` tables in `backend/models.py`
- [ ] T004 Define MCP tools in `backend/mcp/tools.py` mapping to `TaskService`

## Phase 2: The Agentic Loop
- [ ] T005 Implement `GeminiAgent` class with tool-calling capabilities
- [ ] T006 Create `ChatService` to handle database persistence for messages
- [ ] T007 Implement the `POST /api/chat` endpoint in FastAPI
- [ ] T008 [P] Test: Verify Gemini can call `add_task` with a simple prompt

## Phase 3: Frontend & ChatKit
- [ ] T009 Integrate OpenAI ChatKit components into the Next.js Dashboard
- [ ] T010 Create a `ChatComponent` that communicates with `/api/chat`
- [ ] T011 Implement "Streaming" responses (if supported by free quota) or loading states
- [ ] T012 Style the chat bubble with Tailwind CSS

## Phase 4: Polish (Intelligence)
- [ ] T013 System Prompt tuning: Teach Gemini to be a "Todo Productivity Coach"
- [ ] T014 Handle Gemini safety filters and rate limits gracefully
- [ ] T015 Final integration test: Full user journey from Chat -> DB -> UI Table

## Response snapshot

Generated 34 tasks organized into 7 phases aligned with 4 user stories from spec.md. Key corrections from user's initial task list: replaced deprecated `google-generativeai` with `google-genai`, replaced `langchain-google-genai` (unnecessary), removed `Conversation` table (YAGNI per research.md), replaced OpenAI ChatKit with custom components (per plan.md decision), added TDD test tasks per Constitution Principle III. Tasks organized by user story with parallel opportunities and dependency graph.

Task distribution: Phase 1 (3 setup), Phase 2 (9 foundational), Phase 3/US1 (4 tasks), Phase 4/US2 (2 tasks), Phase 5/US3 (3 tasks), Phase 6/US4 (8 tasks), Phase 7 (5 polish). MVP target: Phases 1-4 (US1+US2).

## Outcome

- ✅ Impact: 34 actionable tasks with exact file paths, organized by user story
- 🧪 Tests: 8 test tasks included (T011, T012, T015, T018, T021, T023, T033, T034)
- 📁 Files: specs/005-ai-chatbot-gemini/tasks.md
- 🔁 Next prompts: /sp.implement to begin execution
- 🧠 Reflection: User's draft tasks corrected for deprecated deps and over-engineering (ChatKit, Conversation table, LangChain). Tasks now align with plan.md research decisions.

## Evaluation notes (flywheel)

- Failure modes observed: User's initial task list used deprecated packages and unnecessary dependencies
- Graders run and results (PASS/FAIL): Format validation PASS (all tasks have checkbox, ID, story label where needed, file paths)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
