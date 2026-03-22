# Implementation Plan: Web Evolution

**Branch**: `004-web-evolution` | **Date**: 2026-02-05 | **Spec**: [/specs/004-web-evolution/spec.md]
**Input**: Feature specification from user requirements (web evolution of Phase I CLI)

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Evolve the Phase I Todo CLI application into a full-stack web application while preserving the existing Service-Repository architecture and Intelligence logic (recurrence, priority). The migration involves:

1. **Backend**: Transform Python CLI → FastAPI REST API with SQLModel ORM on Neon PostgreSQL
2. **Frontend**: Build Next.js 15+ App Router UI with Better Auth authentication
3. **Architecture**: JWT-based stateless authentication with multi-tenant data isolation

## Technical Context

**Language/Version**: Python 3.13 (Backend), TypeScript/Node.js 20+ (Frontend)
**Primary Dependencies**: FastAPI, SQLModel, Pydantic V2 (Backend); Next.js 15+, Better Auth, Tailwind CSS, Lucide React (Frontend)
**Storage**: Neon PostgreSQL (serverless, connection pooling via asyncpg)
**Testing**: pytest + httpx (Backend); Vitest + Playwright (Frontend)
**Target Platform**: Web (Vercel frontend, Railway/Fly.io backend)
**Project Type**: Web application (monorepo: /backend, /frontend)
**Performance Goals**: <200ms p95 API latency, 60fps UI, <3s initial page load
**Constraints**: Stateless authentication, user data isolation, preserve Phase I business logic
**Scale/Scope**: 1000+ users, 100k tasks, 2 deployment environments (staging, production)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Library-First Architecture | ✅ PASS | Service layer from Phase I preserved, wrapped in FastAPI routes |
| II. Multi-Interface Support | ✅ PASS | CLI preserved, REST API added, future mobile ready |
| III. Test-First Development | ✅ PASS | 74 Phase I tests maintained, API/frontend tests added |
| IV. Persistence with SQLModel + Neon | ✅ PASS | SQLModel ORM + Neon PostgreSQL as specified |
| V. Authentication & Multi-Tenancy | ✅ PASS | Better Auth + JWT verification + user_id isolation |
| VI. Observability & Error Handling | ✅ PASS | Structured logging, health endpoints, correlation IDs |
| VII. Simplicity & YAGNI | ✅ PASS | 3-layer architecture maintained (API → Service → Repository) |

**Pre-Design Gate**: PASSED
**Post-Design Gate**: PASSED (re-evaluated after Phase 1 design)

## Project Structure

### Documentation (this feature)

```text
specs/004-web-evolution/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (technology decisions)
├── data-model.md        # Phase 1 output (SQLModel schemas)
├── quickstart.md        # Phase 1 output (developer setup)
├── contracts/           # Phase 1 output (OpenAPI spec)
│   ├── openapi.yaml     # REST API contract
│   └── auth-flow.md     # Authentication sequence
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── todo/
│   ├── __init__.py           # Public API exports (preserved)
│   ├── models.py             # SQLModel domain models (evolved from Pydantic)
│   ├── repository.py         # SQLModelRepository (replaces FileTaskRepository)
│   ├── service.py            # TaskService (preserved, user_id aware)
│   ├── api/
│   │   ├── __init__.py       # FastAPI app factory
│   │   ├── routes.py         # REST endpoints
│   │   ├── deps.py           # Dependency injection (auth, db)
│   │   └── middleware.py     # JWT verification, CORS
│   ├── db/
│   │   ├── __init__.py       # Database connection
│   │   └── session.py        # Async session management
│   ├── cli.py                # CLI commands (preserved)
│   ├── interactive.py        # Interactive mode (preserved)
│   ├── ui.py                 # Rich formatting (preserved)
│   └── exceptions.py         # Custom exceptions (preserved)
├── tests/
│   ├── unit/
│   │   ├── test_models.py    # Model validation tests
│   │   ├── test_service.py   # Business logic tests (preserved)
│   │   └── test_recurrence.py # Intelligence tests (preserved)
│   ├── integration/
│   │   ├── test_cli.py       # CLI tests (preserved)
│   │   └── test_api.py       # REST API tests (new)
│   └── conftest.py           # Shared fixtures
├── pyproject.toml            # Python dependencies
├── alembic/                  # Database migrations
│   ├── env.py
│   └── versions/
└── alembic.ini

frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx        # Root layout
│   │   ├── page.tsx          # Landing page
│   │   ├── (auth)/
│   │   │   ├── login/page.tsx
│   │   │   └── register/page.tsx
│   │   └── (dashboard)/
│   │       ├── layout.tsx    # Dashboard layout
│   │       └── tasks/
│   │           ├── page.tsx  # Task list
│   │           └── [id]/page.tsx
│   ├── components/
│   │   ├── ui/               # Reusable UI components
│   │   ├── tasks/            # Task-specific components
│   │   └── auth/             # Auth components
│   ├── lib/
│   │   ├── auth.ts           # Better Auth client
│   │   ├── api.ts            # API client with JWT
│   │   └── utils.ts          # Utilities
│   └── types/
│       └── index.ts          # TypeScript types
├── tests/
│   ├── unit/                 # Component tests
│   └── e2e/                  # Playwright tests
├── package.json
├── tailwind.config.ts
├── next.config.ts
└── tsconfig.json
```

**Structure Decision**: Monorepo with `/backend` and `/frontend` directories. The existing Phase I code in `backend/todo/` is preserved and extended with `api/` and `db/` modules. Frontend is a new Next.js 15+ application.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Repository pattern | Multi-tenant isolation + DB swap | Direct DB access doesn't support user_id filtering at service layer |
| JWT middleware | Stateless auth requirement | Session-based auth requires backend state storage |
| SQLModel hybrid | Preserve Pydantic validation | Pure SQLAlchemy loses Phase I type safety |

## Architecture Decisions

### ADR-001: SQLModel for ORM (Hybrid Approach)

**Decision**: Use SQLModel instead of raw SQLAlchemy to preserve Pydantic validation semantics from Phase I.

**Rationale**:
- SQLModel models inherit from both SQLAlchemy Table and Pydantic BaseModel
- Phase I `TaskCreate` and `TaskUpdate` DTOs remain pure Pydantic
- `Task` model becomes SQLModel for database operations
- Zero migration needed for validation logic

**Alternatives Rejected**:
- Pure SQLAlchemy: Loses Pydantic validation semantics
- Tortoise ORM: Less mature, different model paradigm

### ADR-002: JWT-Based Stateless Authentication

**Decision**: Better Auth on frontend, JWT verification on backend (no session store).

**Rationale**:
- Frontend manages session lifecycle (Better Auth handles refresh)
- Backend only verifies JWT signature and extracts `user_id`
- Enables horizontal scaling without session affinity
- Single shared secret (`BETTER_AUTH_SECRET`) for JWT signing

**Flow**:
1. User authenticates via Better Auth (frontend)
2. Better Auth issues JWT with `user_id` claim
3. Frontend sends `Authorization: Bearer <token>` to backend
4. Backend verifies JWT, extracts `user_id`, filters data

### ADR-003: Multi-Tenant Data Isolation

**Decision**: All repository methods require `user_id` parameter; enforced at database query level.

**Rationale**:
- Users MUST NOT access other users' data (Constitution Principle V)
- `user_id` column indexed on `tasks` table
- Repository layer filters all queries by `user_id`
- Service layer receives `user_id` from JWT middleware

**Pattern**:
```python
# Repository method signature
async def get_all(self, user_id: str, filters: TaskFilters) -> list[Task]

# SQL query always includes user_id
SELECT * FROM tasks WHERE user_id = :user_id AND ...
```

## Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| JWT secret mismatch | Medium | High | Environment variable validation at startup |
| Neon cold starts | Medium | Low | Connection pooling, health check warmup |
| Phase I test breakage | Low | High | Run Phase I tests in CI before merge |

## Follow-up Actions

1. Run `/sp.tasks` to generate implementation tasks
2. Create ADR documents for architecture decisions above
3. Set up CI/CD pipeline with Phase I test preservation
