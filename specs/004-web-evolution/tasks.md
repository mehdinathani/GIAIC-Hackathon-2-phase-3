# Tasks: 004 Web Evolution

**Input**: Design documents from `/specs/004-web-evolution/`
**Prerequisites**: Neon DB URL, Better Auth configuration (BETTER_AUTH_SECRET)

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4)

## Path Conventions

- **Backend**: `backend/todo/` (Python FastAPI)
- **Frontend**: `frontend/src/` (Next.js 15+)

---

## Phase 1: Setup & Monorepo Reorganization

**Purpose**: Transition from single-folder CLI to Monorepo structure

- [X] T001 Create `/backend` and `/frontend` directories at repository root
- [X] T002 Move Phase I source code (`todo/`, `tests/`) into `/backend`
- [X] T003 [P] Update `backend/pyproject.toml` with new deps: `uv add fastapi sqlmodel psycopg2-binary pyjwt asyncpg`
- [X] T004 [P] Initialize Next.js 15+ in `/frontend` with TypeScript and Tailwind CSS
- [X] T005 [P] Create `.env.example` template with `DATABASE_URL` and `BETTER_AUTH_SECRET` placeholders

---

## Phase 2: Foundational (Backend Persistence)

**Purpose**: Establish database connection, ORM, and security layer

**⚠️ CRITICAL**: No web features can be built until Database and Auth are verified

### Database Layer

- [X] T006 Setup async SQLModel engine in `backend/todo/db/__init__.py` for Neon PostgreSQL
- [X] T007 Create session management in `backend/todo/db/session.py` with async_sessionmaker
- [X] T008 [P] Transform Pydantic `Task` model into SQLModel entity in `backend/todo/models.py` (add `user_id`, `updated_at`, `table=True`)
- [X] T009 [P] Create `TaskCreate`, `TaskUpdate`, `TaskResponse`, `TaskListResponse` DTOs in `backend/todo/models.py`
- [X] T010 Create Alembic migration for `tasks` table in `backend/alembic/versions/001_initial_tasks.py`

### Repository Layer

- [X] T011 Define `ITaskRepository` protocol with `user_id` on all methods in `backend/todo/repository.py`
- [X] T012 Implement `SQLModelTaskRepository` class in `backend/todo/repository.py`

### Authentication Layer

- [X] T013 Implement JWT verification dependency `get_current_user` in `backend/todo/api/deps.py`
- [X] T014 [P] Create CORS and security middleware in `backend/todo/api/middleware.py`

### Application Bootstrap

- [X] T015 Create FastAPI app factory in `backend/todo/api/__init__.py` with middleware and router registration

**Checkpoint**: Backend can now persist tasks to Neon DB and identify users via JWT

---

## Phase 3: User Story 1 - Secure REST API (Priority: P1) 🎯 MVP

**Goal**: Expose Phase I intelligence (CRUD + Recurrence) via FastAPI endpoints

**Independent Test**: Verify all endpoints via FastAPI Swagger UI (`/docs`) using a test JWT

### Implementation for US1

- [X] T016 [US1] Create health check endpoint `/health` in `backend/todo/api/routes.py`
- [X] T017 [US1] Implement `GET /api/v1/tasks` with filtering (priority, completed, tag, search) in `backend/todo/api/routes.py`
- [X] T018 [US1] Implement `POST /api/v1/tasks` with `user_id` attached from JWT in `backend/todo/api/routes.py`
- [X] T019 [US1] Implement `GET /api/v1/tasks/{task_id}` with ownership check in `backend/todo/api/routes.py`
- [X] T020 [US1] Implement `PATCH /api/v1/tasks/{task_id}` with ownership check in `backend/todo/api/routes.py`
- [X] T021 [US1] Implement `DELETE /api/v1/tasks/{task_id}` with ownership check in `backend/todo/api/routes.py`
- [X] T022 [US1] Implement `POST /api/v1/tasks/{task_id}/complete` triggering Recurrence Engine in `backend/todo/api/routes.py`
- [X] T023 [US1] Implement `POST /api/v1/tasks/{task_id}/toggle` for completion toggle in `backend/todo/api/routes.py`
- [X] T024 [US1] Add integration tests for API endpoints in `backend/tests/integration/test_api.py`

**Checkpoint**: Backend API is fully functional and secure. Testable via Swagger UI

---

## Phase 4: User Story 2 - Frontend Authentication (Priority: P1)

**Goal**: Enable users to sign up and log in via the web

**Independent Test**: Successfully sign up a user and verify session in browser DevTools

### Implementation for US2

- [X] T025 [P] [US2] Install and configure Better Auth server in `frontend/lib/auth.ts`
- [X] T026 [P] [US2] Create Better Auth client in `frontend/lib/auth-client.ts`
- [X] T027 [P] [US2] Create API client with JWT attachment in `frontend/lib/api.ts`
- [X] T028 [US2] Create Login page in `frontend/src/app/(auth)/login/page.tsx`
- [X] T029 [US2] Create Signup page in `frontend/src/app/(auth)/register/page.tsx`
- [X] T030 [US2] Implement Auth Guard middleware in `frontend/src/middleware.ts` to redirect unauthenticated users

**Checkpoint**: Users can register and login. Session persists across page refreshes

---

## Phase 5: User Story 3 - Task Dashboard UI (Priority: P2)

**Goal**: A responsive dashboard to manage todos with Phase I business logic

**Independent Test**: Logged-in user can add a task via UI and see it persist after refresh

### Implementation for US3

- [X] T031 [P] [US3] Create `TaskCard` component in `frontend/src/components/tasks/TaskCard.tsx`
- [X] T032 [P] [US3] Create `TaskTable` component in `frontend/src/components/tasks/TaskTable.tsx`
- [X] T033 [P] [US3] Create `TaskForm` component for add/edit in `frontend/src/components/tasks/TaskForm.tsx`
- [X] T034 [US3] Implement `useTasks` hook for API communication in `frontend/src/hooks/useTasks.ts`
- [X] T035 [US3] Build dashboard layout with header and navigation in `frontend/src/app/(dashboard)/layout.tsx`
- [X] T036 [US3] Build main task list page in `frontend/src/app/(dashboard)/tasks/page.tsx`
- [X] T037 [US3] Implement priority-based color coding (HIGH=red, MEDIUM=yellow, LOW=green) in `TaskCard`
- [X] T038 [US3] Add "Overdue" visual indicators (bold red border/text) for tasks past due_date in `TaskCard`

**Checkpoint**: Full task management UI functional. Create, complete, delete tasks

---

## Phase 6: User Story 4 - Advanced Web Features (Priority: P3)

**Goal**: Search, filter, and smart recurrence visibility on the web

**Independent Test**: User can search tasks by title, filter by priority, and see recurrence notifications

### Implementation for US4

- [X] T039 [P] [US4] Add search bar component in `frontend/src/components/tasks/SearchBar.tsx`
- [X] T040 [P] [US4] Add priority filter dropdown in `frontend/src/components/tasks/PriorityFilter.tsx`
- [X] T041 [US4] Integrate search and filter into dashboard in `frontend/src/app/(dashboard)/tasks/page.tsx`
- [X] T042 [US4] Implement toast notification system in `frontend/src/components/ui/Toast.tsx`
- [X] T043 [US4] Show "Smart Toast" when recurring task auto-spawns on completion
- [X] T044 [P] [US4] Add bulk selection UI in `TaskTable` component
- [X] T045 [US4] Implement bulk delete functionality with confirmation
- [X] T046 [US4] Implement bulk complete functionality

**Checkpoint**: Advanced features complete. Full feature parity with Phase I CLI

---

## Phase 7: Polish & Deployment

**Purpose**: Optimization, documentation, and deployment readiness

- [X] T047 [P] Add database indexes for `user_id` and `due_date` in `backend/alembic/versions/002_add_indexes.py`
- [X] T048 [P] Create `docker-compose.yml` for local development (backend + frontend)
- [X] T049 [P] Update README.md with Phase II setup instructions
- [X] T050 Validate quickstart.md instructions end-to-end
- [X] T051 Run all Phase I tests to ensure no regressions in `backend/tests/`

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup)
    ↓
Phase 2 (Foundational) ─────────────────────┐
    ↓                                        │
Phase 3 (US1: REST API) ←── MVP Checkpoint   │
    ↓                                        │
Phase 4 (US2: Auth) ←─── Can run parallel ───┤
    ↓                    with Phase 3        │
Phase 5 (US3: Dashboard) ←── Needs US1 + US2 │
    ↓                                        │
Phase 6 (US4: Advanced) ←── Needs US3        │
    ↓                                        │
Phase 7 (Polish) ←─────────────────────────────
```

### User Story Dependencies

- **US1 (REST API)**: Depends on Phase 2 (Foundational) only
- **US2 (Auth)**: Depends on Phase 2 - can run parallel with US1
- **US3 (Dashboard)**: Depends on US1 (API) + US2 (Auth) being stable
- **US4 (Advanced)**: Depends on US3 being complete

### Within Each Phase

- Setup tasks marked [P] can run in parallel
- Model tasks before service/repository tasks
- Repository before API routes
- Core implementation before integration tests

---

## Parallel Execution Examples

### Phase 2 Parallel Tasks (after T007):

```bash
# Launch in parallel (different files, no deps):
T008: Transform Task model
T009: Create DTOs
T013: JWT verification
T014: CORS middleware
```

### Phase 4 Parallel Tasks:

```bash
# Launch in parallel:
T025: Better Auth server config
T026: Better Auth client config
T027: API client with JWT
```

### Phase 5 Parallel Tasks:

```bash
# Launch in parallel (different components):
T031: TaskCard component
T032: TaskTable component
T033: TaskForm component
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup (monorepo structure)
2. Complete Phase 2: Foundational (database + auth)
3. Complete Phase 3: US1 - REST API (backend complete)
4. Complete Phase 4: US2 - Auth (frontend auth complete)
5. **STOP and VALIDATE**: Test API via Swagger + Auth via browser
6. Deploy backend to Railway/Fly.io, ready for frontend

### Incremental Delivery

1. Setup + Foundational → Infrastructure ready
2. Add US1 (API) → Backend deployable, testable via curl/Postman
3. Add US2 (Auth) → Users can authenticate
4. Add US3 (Dashboard) → Full CRUD UI → **Deploy MVP!**
5. Add US4 (Advanced) → Enhanced UX → Final release

---

## Notes

- [P] tasks = different files, no dependencies
- [US#] label maps task to specific user story
- Each user story independently testable
- Commit after each task or logical group
- Phase I's 74 tests must continue passing (T051)
- All API endpoints require JWT (except /health)
