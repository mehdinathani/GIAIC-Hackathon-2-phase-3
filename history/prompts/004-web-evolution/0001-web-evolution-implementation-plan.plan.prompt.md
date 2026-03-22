---
id: "0001"
title: "Web Evolution Implementation Plan"
stage: plan
date: 2026-02-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: 004-web-evolution
branch: 004-web-evolution
user: developer
command: /sp.plan
labels: ["web-evolution", "full-stack", "fastapi", "nextjs", "neon", "better-auth"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-web-evolution/plan.md
  - specs/004-web-evolution/research.md
  - specs/004-web-evolution/data-model.md
  - specs/004-web-evolution/quickstart.md
  - specs/004-web-evolution/contracts/openapi.yaml
  - specs/004-web-evolution/contracts/auth-flow.md
tests:
  - null
---

## Prompt

1. Summary: Evolve the Phase I Todo CLI into a Full-Stack Web Application. We will migrate the storage from In-Memory to Neon Serverless PostgreSQL while maintaining the Service-Repository pattern and the 'Intelligence' (Recurrence/Priority) logic.
2. Tech Stack:
Backend: Python 3.13, FastAPI, SQLModel (ORM), Pydantic V2.
Frontend: Next.js 15+ (App Router), Tailwind CSS, Lucide React.
Database: Neon (PostgreSQL).
Authentication: Better Auth on Frontend; JWT verification middleware on Backend.
3. Architecture & Monorepo:
Structure the project as a monorepo with /backend and /frontend directories.
Implement a JWT-based Stateless Auth: The backend will verify JWTs issued by Better Auth to identify the user_id.
Data Isolation: All Repository methods must now accept a user_id to ensure users only access their own data.
4. Migration Strategy:
Transform existing Pydantic models into SQLModels.
Replace InMemoryRepository with SQLModelRepository.
Expose the TaskService logic via FastAPI REST endpoints instead of Typer CLI commands.
5. Database Schema:
Table tasks: id, user_id (string, indexed), title, description, priority (Enum), status, due_date, recurrence (Enum), created_at, updated_at.
Please generate the plan.md inside specs/004-web-evolution/ now.

## Response snapshot

Generated comprehensive implementation plan for Phase II web evolution:

**Artifacts Created:**
- `plan.md` - Full implementation plan with constitution check, project structure, architecture decisions
- `research.md` - Technology research findings (SQLModel, Better Auth, Neon, JWT patterns)
- `data-model.md` - SQLModel schemas with migration from Pydantic
- `quickstart.md` - Developer setup guide for backend and frontend
- `contracts/openapi.yaml` - OpenAPI 3.1 specification for REST API
- `contracts/auth-flow.md` - JWT authentication sequence diagrams

**Key Architecture Decisions:**
1. ADR-001: SQLModel for ORM (hybrid Pydantic + SQLAlchemy)
2. ADR-002: JWT-based stateless authentication
3. ADR-003: Multi-tenant data isolation via user_id

**Constitution Compliance:** All 7 principles verified (PASS)

## Outcome

- ✅ Impact: Created complete Phase II architecture with 6 planning artifacts
- 🧪 Tests: No tests run (planning phase)
- 📁 Files: 6 new files in specs/004-web-evolution/
- 🔁 Next prompts: /sp.tasks to generate implementation tasks, /sp.adr for formal ADR documents
- 🧠 Reflection: Plan preserves 74 Phase I tests by keeping service layer intact, only adding user_id parameter

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Constitution Check PASS (7/7 principles)
- Prompt variant (if applicable): Standard /sp.plan execution
- Next experiment (smallest change to try): Run /sp.tasks to validate task breakdown
