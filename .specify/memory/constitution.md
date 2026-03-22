<!--
  Sync Impact Report
  ==================
  Version change: 1.0.0 → 2.0.0 (MAJOR - fundamental principle additions and redefinitions)

  Modified principles:
    - I. Library-First Architecture → I. MCP-First Architecture (redefined)
    - II. Multi-Interface Support → II. Agentic Tool-Use (redefined)
    - IV. Persistence with SQLModel + Neon PostgreSQL → IV. Stateless Backend / Stateful DB (expanded)
    - VII. Simplicity & YAGNI → VIII. Simplicity & YAGNI (renumbered)

  Added sections:
    - VII. Token Efficiency & Context Management (new principle)
    - AI Model & Protocol section under Technology Stack

  Removed sections: None (all prior principles retained or evolved)

  Templates requiring updates:
    - .specify/templates/plan-template.md: ✅ Constitution Check section exists, compatible
    - .specify/templates/spec-template.md: ✅ No changes required
    - .specify/templates/tasks-template.md: ✅ No changes required

  Follow-up TODOs: None
-->

# Todo Evolution Constitution

## Core Principles

### I. MCP-First Architecture

All backend task operations MUST be exposed as MCP (Model Context
Protocol) Tools. This ensures the application is model-agnostic and
ready for any LLM provider (Gemini, OpenAI, Anthropic, etc.).

- Every CRUD operation on tasks MUST have a corresponding MCP Tool
- MCP Tools MUST be the single source of truth for task mutations
- Direct database access from AI agents is FORBIDDEN; all state
  changes go through MCP Tools
- Tool definitions MUST include clear input/output schemas

**Rationale**: MCP decouples AI capabilities from specific model
providers, enabling swappable LLM backends without rewriting
business logic.

### II. Agentic Tool-Use

The AI MUST NOT merely "chat"; it MUST actively manage application
state by invoking MCP Tools based on user intent.

- The AI agent MUST parse user intent and map it to tool invocations
- Responses MUST reflect actual state changes (not hypothetical ones)
- Tool invocations MUST be auditable and traceable
- The agent MUST confirm destructive actions before execution

**Rationale**: An agentic approach delivers real value by executing
actions, not just generating text about them.

### III. Test-First Development (NON-NEGOTIABLE)

All features MUST follow TDD discipline:
- Tests written before implementation
- Red-Green-Refactor cycle strictly enforced
- Minimum 80% code coverage for business logic
- Integration tests for all API endpoints, CLI commands, and MCP Tools

**Rationale**: Prevents regressions, documents expected behavior,
and enables confident refactoring.

### IV. Stateless Backend / Stateful DB

The FastAPI server MUST remain stateless. All persistent data
(tasks, conversation history, messages, context) MUST be stored
in Neon PostgreSQL.

- **SQLModel** for database schema definitions and ORM operations
- **Neon PostgreSQL** as the production database (serverless)
- **Async database connections** via asyncpg for API performance
- **Atomic transactions** for data integrity
- Conversation history and AI context MUST be persisted in the DB,
  never held in server memory across requests

**Rationale**: Stateless backends enable horizontal scaling and
resilient deployments; Neon provides serverless PostgreSQL with
connection pooling.

### V. Authentication & Multi-Tenancy

Every authenticated endpoint MUST enforce:
- **Better Auth** for frontend session management
- **JWT Verification** for backend API authentication
- **User isolation**: Every database query MUST filter by `user_id`
- **No data leakage**: Users MUST NOT access other users' data
  under any circumstances
- MCP Tools MUST strictly enforce `user_id` filtering; the AI
  MUST NEVER see Task A if it belongs to User B

**Rationale**: Security and privacy are non-negotiable; multi-tenant
isolation prevents data breaches.

### VI. Observability & Error Handling

All services MUST implement:
- Structured logging with correlation IDs
- Clear error messages with actionable guidance
- Graceful degradation when external services (including AI
  providers) fail
- Health check endpoints for monitoring

**Rationale**: Production systems require visibility into behavior
and failures.

### VII. Token Efficiency & Context Management

Since the system uses Gemini's free quota, the AI subsystem MUST
optimize context windows:
- Old conversations MUST be summarized before inclusion in context
- Token usage MUST be tracked per request
- Context window MUST prioritize recent and relevant messages
- System MUST gracefully degrade when token limits are approached

**Rationale**: Free-tier LLM usage demands disciplined context
management to stay within quota while maintaining quality.

### VIII. Simplicity & YAGNI

Development MUST follow:
- Start with the simplest solution that works
- No speculative features or premature abstractions
- Complexity MUST be justified with documented rationale
- Maximum 3 architectural layers (API → Service → Repository)

**Rationale**: Complexity is the enemy of reliability; every
abstraction has a maintenance cost.

## Technology Stack

### AI Model & Protocol

| Component | Technology | Version |
|-----------|------------|---------|
| AI Model | Google Gemini 1.5 Flash | Free Tier |
| Protocol | MCP SDK (Python) | Latest |
| Agent Framework | Gemini Python SDK / OpenAI Agents SDK | Latest |
| Chat UI | OpenAI ChatKit (Next.js) | Latest |

### Backend (Python)

| Component | Technology | Version |
|-----------|------------|---------|
| Runtime | Python | 3.13+ |
| Framework | FastAPI | Latest |
| ORM | SQLModel | Latest |
| Database | Neon PostgreSQL | Serverless |
| Validation | Pydantic | v2+ |
| CLI | Typer + Rich | Latest |
| Testing | Pytest | Latest |
| Auth | JWT (PyJWT) | Latest |

### Frontend (TypeScript)

| Component | Technology | Version |
|-----------|------------|---------|
| Runtime | Node.js | 20+ LTS |
| Framework | Next.js | 15+ (App Router) |
| Auth | Better Auth | Latest |
| Styling | Tailwind CSS | Latest |
| Icons | Lucide React | Latest |
| State | React Query | Latest |
| Testing | Vitest + Playwright | Latest |

### Infrastructure

| Component | Technology |
|-----------|------------|
| Database | Neon PostgreSQL |
| Deployment | Vercel (Frontend) + Railway/Fly.io (Backend) |
| CI/CD | GitHub Actions |

## Development Workflow

### Branch Strategy

- `main`: Production-ready code only
- `develop`: Integration branch for features
- `###-feature-name`: Feature branches (e.g., `004-web-evolution`)

### Code Review Requirements

- All PRs MUST pass CI checks (tests, lint, type check)
- All PRs MUST be reviewed by at least one team member
- Constitution compliance MUST be verified before merge

### Quality Gates

1. **Pre-commit**: Formatting, linting, type checking
2. **CI Pipeline**: All tests pass, coverage thresholds met
3. **PR Review**: Code quality, constitution compliance
4. **Post-merge**: Smoke tests on staging environment

## Governance

### Amendment Process

1. Propose change with rationale and impact analysis
2. Document in ADR (Architecture Decision Record) if significant
3. Update constitution with version bump
4. Propagate changes to affected templates and documentation
5. Commit with message: `docs: amend constitution to vX.Y.Z`

### Version Policy

- **MAJOR**: Breaking changes to principles or governance
- **MINOR**: New principles or significant expansions
- **PATCH**: Clarifications and non-semantic refinements

### Compliance

- All PRs MUST verify alignment with constitution principles
- Violations MUST be documented in Complexity Tracking section of plan.md
- Runtime guidance available in `CLAUDE.md` for AI-assisted development

**Version**: 2.0.0 | **Ratified**: 2026-02-05 | **Last Amended**: 2026-03-22
