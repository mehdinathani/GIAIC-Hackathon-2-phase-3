# Research: Web Evolution

**Feature**: 004-web-evolution
**Date**: 2026-02-05
**Status**: Complete

## Research Questions

This document captures technology decisions and research findings for the Phase II web evolution.

---

## 1. SQLModel with Async PostgreSQL

### Decision
Use SQLModel with async support via `asyncpg` driver for Neon PostgreSQL.

### Rationale
- SQLModel combines SQLAlchemy's ORM with Pydantic's validation
- Phase I already uses Pydantic V2 models - minimal migration
- Async support enables non-blocking database operations in FastAPI

### Key Patterns

**Model Definition:**
```python
from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional
from enum import Enum

class PriorityEnum(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)  # Multi-tenant isolation
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    priority: PriorityEnum = Field(default=PriorityEnum.LOW)
    completed: bool = Field(default=False)
    due_date: Optional[datetime] = None
    recurrence: RecurrenceEnum = Field(default=RecurrenceEnum.NONE)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

**Async Session Management:**
```python
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

DATABASE_URL = "postgresql+asyncpg://user:pass@host/db"

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session
```

### Alternatives Considered
| Alternative | Rejected Because |
|-------------|------------------|
| Pure SQLAlchemy | Loses Pydantic validation semantics |
| Tortoise ORM | Less mature, different paradigm |
| Raw asyncpg | No ORM features, more boilerplate |

---

## 2. Better Auth with Next.js 15+ App Router

### Decision
Use Better Auth for frontend authentication with JWT tokens passed to FastAPI backend.

### Rationale
- Better Auth is designed for Next.js App Router
- Handles session management, refresh tokens automatically
- Issues JWTs that can be verified by Python backend

### Key Patterns

**Better Auth Setup (Frontend):**
```typescript
// lib/auth.ts
import { betterAuth } from "better-auth";
import { nextCookies } from "better-auth/next-js";
import { prismaAdapter } from "better-auth/adapters/prisma";

export const auth = betterAuth({
  database: prismaAdapter(prisma),
  plugins: [nextCookies()],
  secret: process.env.BETTER_AUTH_SECRET,
  session: {
    expiresIn: 60 * 60 * 24 * 7, // 7 days
    updateAge: 60 * 60 * 24, // Update every 24 hours
  },
});
```

**Client Usage:**
```typescript
// lib/auth-client.ts
import { createAuthClient } from "better-auth/client";

export const authClient = createAuthClient({
  baseURL: process.env.NEXT_PUBLIC_APP_URL,
});

// In components
const { data: session } = authClient.useSession();
```

**API Client with JWT:**
```typescript
// lib/api.ts
export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const session = await authClient.getSession();

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${session?.token}`,
      ...options.headers,
    },
  });

  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }

  return response.json();
}
```

### Alternatives Considered
| Alternative | Rejected Because |
|-------------|------------------|
| NextAuth.js | More complex setup, overkill for JWT-only backend |
| Clerk | Adds external dependency, not self-hosted |
| Auth0 | External service, cost at scale |

---

## 3. Neon PostgreSQL Configuration

### Decision
Use Neon serverless PostgreSQL with connection pooling.

### Rationale
- Serverless scales to zero (cost-effective)
- Built-in connection pooling handles cold starts
- PostgreSQL compatibility for SQLModel/SQLAlchemy

### Key Patterns

**Connection String:**
```
# Direct connection (for migrations)
DATABASE_URL=postgres://user:pass@ep-xxx.region.aws.neon.tech/dbname?sslmode=require

# Pooled connection (for application)
DATABASE_URL=postgres://user:pass@ep-xxx.region.aws.neon.tech/dbname?sslmode=require&pgbouncer=true
```

**Environment Configuration:**
```python
# backend/todo/db/session.py
import os

NEON_DATABASE_URL = os.getenv("DATABASE_URL")

# For async SQLModel
ASYNC_DATABASE_URL = NEON_DATABASE_URL.replace(
    "postgres://", "postgresql+asyncpg://"
)

# Connection pool settings for serverless
engine = create_async_engine(
    ASYNC_DATABASE_URL,
    pool_pre_ping=True,  # Handle connection drops
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
)
```

**Migration Strategy (Alembic):**
```python
# alembic/env.py
from sqlmodel import SQLModel
from todo.models import Task  # Import all models

target_metadata = SQLModel.metadata

def run_migrations_online():
    connectable = create_engine(DATABASE_URL)  # Sync for migrations
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
```

### Alternatives Considered
| Alternative | Rejected Because |
|-------------|------------------|
| Supabase | More opinionated, different auth model |
| PlanetScale | MySQL-based, not PostgreSQL |
| Railway PostgreSQL | Not serverless, always-on cost |

---

## 4. JWT Verification on FastAPI

### Decision
Use PyJWT for JWT verification with shared secret.

### Rationale
- Same `BETTER_AUTH_SECRET` used by both frontend and backend
- Stateless verification (no database lookup needed)
- Standard JWT claims (`sub` for user_id)

### Key Patterns

**JWT Middleware:**
```python
# backend/todo/api/deps.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import os

security = HTTPBearer()
JWT_SECRET = os.getenv("BETTER_AUTH_SECRET")
JWT_ALGORITHM = "HS256"

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """Extract and verify user_id from JWT."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user ID",
            )
        return user_id
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {e}",
        )
```

**Protected Route:**
```python
@router.get("/tasks")
async def list_tasks(
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
    service: TaskService = Depends(get_service),
):
    return await service.list_tasks(user_id=user_id)
```

---

## 5. Multi-Tenant Data Isolation

### Decision
Enforce `user_id` filtering at repository layer for all queries.

### Rationale
- Constitution Principle V requires user data isolation
- Repository abstraction ensures consistent filtering
- No way to accidentally query without user_id

### Key Patterns

**Repository Interface:**
```python
# backend/todo/repository.py
from typing import Protocol

class ITaskRepository(Protocol):
    async def add(self, user_id: str, task: TaskCreate) -> Task: ...
    async def get(self, user_id: str, task_id: int) -> Task | None: ...
    async def get_all(self, user_id: str, filters: TaskFilters) -> list[Task]: ...
    async def update(self, user_id: str, task_id: int, data: TaskUpdate) -> Task | None: ...
    async def delete(self, user_id: str, task_id: int) -> bool: ...
```

**SQLModel Repository:**
```python
class SQLModelTaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_all(self, user_id: str, filters: TaskFilters) -> list[Task]:
        statement = select(Task).where(Task.user_id == user_id)

        if filters.priority:
            statement = statement.where(Task.priority == filters.priority)
        if filters.completed is not None:
            statement = statement.where(Task.completed == filters.completed)

        result = await self.session.exec(statement)
        return result.all()
```

---

## 6. Phase I Code Preservation Strategy

### Decision
Keep Phase I service logic intact; adapt for async and user_id.

### Rationale
- 74 passing tests represent proven business logic
- Recurrence and priority intelligence already implemented
- Only change: add `user_id` parameter and async wrappers

### Migration Path

| Phase I | Phase II | Change Required |
|---------|----------|-----------------|
| `TaskService.create_task(data)` | `TaskService.create_task(user_id, data)` | Add user_id parameter |
| `TaskService.complete_task(id)` | `TaskService.complete_task(user_id, id)` | Add user_id parameter |
| `ITaskRepository` (Protocol) | `ITaskRepository` (Protocol) | Add user_id to all methods |
| `FileTaskRepository` | `SQLModelTaskRepository` | Replace implementation |
| Pydantic `Task` | SQLModel `Task` | Add `table=True`, `user_id` field |

### Test Strategy
- Phase I unit tests continue testing service logic
- New integration tests verify API layer
- Repository tests use test database fixtures

---

## Research Sources

1. SQLModel Documentation: https://sqlmodel.tiangolo.com/
2. Better Auth Documentation: https://better-auth.com/docs
3. Neon Documentation: https://neon.tech/docs
4. FastAPI Security: https://fastapi.tiangolo.com/tutorial/security/
5. PyJWT Documentation: https://pyjwt.readthedocs.io/
