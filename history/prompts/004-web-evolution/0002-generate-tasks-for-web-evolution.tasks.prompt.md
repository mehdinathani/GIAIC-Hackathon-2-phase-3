---
id: "0002"
title: "Generate tasks for web evolution"
stage: tasks
date: 2026-02-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: 004-web-evolution
branch: 004-web-evolution
user: system
command: /sp.tasks
labels: ["task-generation", "web-evolution", "full-stack", "monorepo"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-web-evolution/tasks.md
tests:
  - null
---

## Prompt

```text
---
description: "Task list for Phase II: Full-Stack Web App & Neon DB Migration"
---

# Tasks: Phase II - Web & Persistence Evolution

**Input**: Design documents from `specs/004-web-evolution/plan.md`
**Prerequisites**: Neon DB URL, Better Auth configuration

## Phase 1: Setup & Monorepo Reorganization

**Purpose**: Transition from single-folder CLI to Monorepo structure.

- [ ] T001 Create `/backend` and `/frontend` directories
- [ ] T002 Move Phase I source code and tests into `/backend`
- [ ] T003 [P] Initialize Next.js 15+ in `/frontend` with Tailwind CSS
- [ ] T004 Update `pyproject.toml` and install new backend deps: `uv add fastapi sqlmodel psycopg2-binary pyjwt`
- [ ] T005 [P] Create `.env` template for `DATABASE_URL` and `BETTER_AUTH_SECRET`

---

## Phase 2: Foundational (Backend Persistence)

**Purpose**: Establish the database connection and security layer.

**⚠️ CRITICAL**: No web features can be built until the Database and Auth Middleware are verified.

- [ ] T006 [P] Setup `backend/database.py` with SQLModel engine for Neon DB
- [ ] T007 [P] Transform Pydantic models in `backend/models.py` into `SQLModel` entities
- [ ] T008 Implement `JWTAuthMiddleware` in `backend/auth.py` to verify Better Auth tokens
- [ ] T009 Implement `SQLModelRepository` in `backend/repository.py` (implementing the Phase I interface)
- [ ] T010 Create database migration logic (using `SQLModel.metadata.create_all`)

**Checkpoint**: Backend can now persist tasks to Neon DB and identify users via JWT.

---

## Phase 3: User Story 1 - Secure REST API (Priority: P1) 🎯 MVP

**Goal**: Expose Phase I intelligence (CRUD + Recurrence) via FastAPI.

**Independent Test**: Verify endpoints via FastAPI Swagger UI (`/docs`) using a test JWT.

- [ ] T011 [US1] Create FastAPI router for Tasks in `backend/router.py`
- [ ] T012 [US1] Implement `GET /api/tasks` with `user_id` filtering
- [ ] T013 [US1] Implement `POST /api/tasks` (ensure `user_id` is attached from JWT)
- [ ] T014 [US1] Implement `PATCH /api/tasks/{id}/complete` (triggering the Recurrence Engine)
- [ ] T015 [US1] Implement `DELETE /api/tasks/{id}` with ownership check
- [ ] T016 [US1] Add integration tests for API endpoints in `backend/tests/test_api.py`

**Checkpoint**: Backend API is fully functional and secure.

---

## Phase 4: User Story 2 - Frontend Authentication (Priority: P1)

**Goal**: Enable users to sign up and log in via the web.

**Independent Test**: Successfully sign up a user and see the session in the browser console.

- [ ] T017 [US2] Install and configure `Better Auth` in `frontend/lib/auth.ts`
- [ ] T018 [US2] Create Login and Signup pages in `frontend/app/(auth)/`
- [ ] T019 [US2] Implement Auth Guard to redirect unauthenticated users to `/login`

---

## Phase 5: User Story 3 - Task Dashboard UI (Priority: P2)

**Goal**: A beautiful, responsive dashboard to manage todos.

**Independent Test**: Logged-in user can add a task via the UI and see it persist after refresh.

- [ ] T020 [US3] Create `TaskCard` and `TaskTable` components using Tailwind
- [ ] T021 [US3] Implement `useTasks` hook for API communication (fetching/mutating)
- [ ] T022 [US3] Build the Main Dashboard layout in `frontend/app/dashboard/page.tsx`
- [ ] T023 [US3] Implement Priority-based color coding (matching Phase I logic)
- [ ] T024 [US3] Add "Overdue" visual indicators (Bold Red) in the UI

---

## Phase 6: User Story 4 - Advanced Web Features (Priority: P3)

**Goal**: Search, Filter, and Smart Recurrence visibility on the web.

- [ ] T025 [US4] Add Search bar and Priority filter to the Dashboard
- [ ] T026 [US4] Implement "Smart Toast" notifications when a recurring task auto-spawns
- [ ] T027 [US4] Implement Bulk Delete and Bulk Complete on the frontend

---

## Phase 7: Polish & Deployment

- [ ] T028 Optimize SQL queries (add indexes for `user_id` and `due_date`)
- [ ] T029 Create `docker-compose.yml` to run both services locally
- [ ] T030 [P] Final documentation update for Phase II setup

---

## Dependencies & Execution Order

1. **Phase 1 (Setup)**: Blocks everything.
2. **Phase 2 (Database)**: Blocks Phase 3.
3. **Phase 3 (API) & Phase 4 (Auth)**: Can run in parallel.
4. **Phase 5 (UI)**: Depends on Phase 3 and Phase 4 being stable.
```

## Response snapshot

Generated comprehensive `specs/004-web-evolution/tasks.md` with 51 tasks organized into 7 phases:

- **Phase 1 (Setup)**: 5 tasks - Monorepo structure, dependency installation
- **Phase 2 (Foundational)**: 10 tasks - Database, ORM, JWT auth, repository layer
- **Phase 3 (US1 - REST API)**: 9 tasks - All CRUD endpoints + recurrence + tests
- **Phase 4 (US2 - Auth)**: 6 tasks - Better Auth config, login/signup pages, auth guard
- **Phase 5 (US3 - Dashboard)**: 8 tasks - UI components, hooks, priority colors, overdue indicators
- **Phase 6 (US4 - Advanced)**: 8 tasks - Search, filter, toasts, bulk operations
- **Phase 7 (Polish)**: 5 tasks - Indexes, Docker, documentation

Tasks follow strict format: `- [ ] T### [P?] [US#?] Description with file path`

## Outcome

- ✅ Impact: Generated actionable task list covering full-stack web evolution from CLI
- 🧪 Tests: T024 (API integration tests), T051 (Phase I regression tests)
- 📁 Files: specs/004-web-evolution/tasks.md (1 file created)
- 🔁 Next prompts: `/sp.implement` to begin execution, `/sp.analyze` for validation
- 🧠 Reflection: User input provided helpful structure; adapted to include proper file paths and [P]/[US#] markers per template requirements

## Evaluation notes (flywheel)

- Failure modes observed: spec.md not present - derived user stories from user input and plan.md
- Graders run and results (PASS/FAIL): Format validation PASS (all tasks have checkbox, ID, file paths)
- Prompt variant (if applicable): User-provided task outline as input
- Next experiment (smallest change to try): Add explicit test tasks if TDD requested
