# Neon PostgreSQL for Python Backend - Production Research

**Date**: 2026-02-05
**Scope**: FastAPI + SQLModel + Neon PostgreSQL production patterns
**Target**: Multi-tenant SaaS with serverless compute and cold start mitigation

---

## 1. Connection String Format & Environment Variables

### Neon Connection String Format

Neon uses the standard PostgreSQL URI format with specific extensions:

```
postgresql://[user]:[password]@[neon_hostname]/[database_name]?[options]
```

**Neon-specific URI example:**
```
postgresql://username:password@ep-xxxxx.us-east-1.aws.neon.tech/todo_db?sslmode=require
```

### Environment Variable Setup

**Recommended `.env` structure:**
```bash
# Primary connection (for web requests)
DATABASE_URL="postgresql+asyncpg://user:password@ep-xxxx.us-east-1.aws.neon.tech/todo_db?sslmode=require"

# Backup connection (for background tasks, async workers)
DATABASE_URL_ASYNC="postgresql+asyncpg://user:password@ep-xxxx.us-east-1.aws.neon.tech/todo_db"

# Migration URL (for Alembic, uses sync driver)
DATABASE_URL_SYNC="postgresql://user:password@ep-xxxx.us-east-1.aws.neon.tech/todo_db"

# Connection pool parameters
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600
DB_ECHO=false
```

### Connection String Components

| Component | Required | Notes |
|-----------|----------|-------|
| `user` | Yes | Database user (default: `postgres`) |
| `password` | Yes | API key or password (URL-encode special chars: `%40` for `@`) |
| `host` | Yes | Neon endpoint: `ep-xxxxx.us-east-1.aws.neon.tech` |
| `port` | No | Default: `5432` |
| `database` | Yes | Database name (project-specific) |
| `sslmode=require` | **Yes** | Neon requires SSL connections (CRITICAL) |

**URL encoding example for passwords:**
```python
from urllib.parse import quote

password = "p@ss!word#123"
encoded = quote(password, safe='')  # p%40ss%21word%23123
connection_url = f"postgresql://user:{encoded}@host/db"
```

---

## 2. Connection Pooling with asyncpg / psycopg

### 2.1 FastAPI + SQLAlchemy Async Pool Configuration

**Production-ready connection pool setup:**

```python
# database.py
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.pool import NullPool, QueuePool
import os

# Connection URL
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://user:password@localhost/todo_db"
)

# For serverless/Lambda: use NullPool (no persistent connections)
# For traditional servers: use QueuePool with connection recycling
USE_NULL_POOL = os.getenv("USE_NULL_POOL", "false").lower() == "true"

if USE_NULL_POOL:
    # Serverless environments: create new connection per request
    engine = create_async_engine(
        DATABASE_URL,
        echo=bool(os.getenv("DB_ECHO", False)),
        poolclass=NullPool,  # No connection pooling
        connect_args={
            "ssl": "require",
            "command_timeout": 30,  # Neon default timeout
        },
    )
else:
    # Traditional servers: maintain connection pool
    engine = create_async_engine(
        DATABASE_URL,
        echo=bool(os.getenv("DB_ECHO", False)),
        poolclass=QueuePool,
        pool_size=int(os.getenv("DB_POOL_SIZE", 5)),
        max_overflow=int(os.getenv("DB_MAX_OVERFLOW", 10)),
        pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", 30)),
        pool_recycle=int(os.getenv("DB_POOL_RECYCLE", 3600)),  # Recycle connections after 1 hour
        pool_pre_ping=True,  # Verify connection before use
        connect_args={
            "ssl": "require",
            "command_timeout": 30,
            "timeout": 10,  # Connect timeout in seconds
        },
    )

# Session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Prevent lazy-load issues
    autoflush=False,
)

async def get_session() -> AsyncSession:
    """Dependency for FastAPI to inject async sessions."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

### 2.2 Connection Pool Parameters Explained

| Parameter | Recommended | Rationale |
|-----------|-------------|-----------|
| `pool_size` | 5-10 | Base connections kept open. Neon limits: start low |
| `max_overflow` | 10-20 | Temporary connections under load. Don't exceed compute limits |
| `pool_timeout` | 30s | Wait time to acquire connection from pool |
| `pool_recycle` | 3600s (1h) | Recycle idle connections (Neon compute resets after inactivity) |
| `pool_pre_ping` | True | Execute `SELECT 1` before using connection from pool |
| `ssl` | "require" | **MANDATORY for Neon** |
| `command_timeout` | 30s | Query execution timeout (Neon: 30s default) |

### 2.3 Neon-Specific Pool Tuning

**For compute isolation (multiple projects/branches):**
```python
# Neon uses separate compute instances per branch
# Adjust pool to avoid connection exhaustion on branch switches

engine = create_async_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=3,  # Lower for branch switching scenarios
    max_overflow=5,
    pool_pre_ping=True,
    connect_args={
        "ssl": "require",
        "application_name": "todo_app",  # Helps with Neon monitoring
    },
)
```

---

## 3. Handling Serverless Cold Starts

### 3.1 Cold Start Challenges

**Neon compute behavior:**
- Computes auto-suspend after 5 minutes of inactivity (free tier)
- Resume latency: 500ms - 2s (usually <1s)
- Connection initialization: ~100-300ms

**Total cold start impact:** 500ms - 2.3s per request

### 3.2 Mitigation Strategies

#### Strategy A: Connection Pooling (Not Direct Mitigation)

```python
# ❌ NullPool WORSENS cold starts
# Each request creates new connection to potentially-suspended compute

# ✅ QueuePool helps slightly (connections pre-warmed)
# But doesn't solve compute suspension

engine = create_async_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_pre_ping=True,  # Catches suspended computes early
    connect_args={"ssl": "require"},
)
```

#### Strategy B: Keep-Alive (Compute Pinning)

```python
# database.py
import asyncio
from contextlib import asynccontextmanager

class DatabaseKeepAlive:
    """Keeps Neon compute warm by periodic pings."""

    def __init__(self, engine, interval_seconds=240):
        self.engine = engine
        self.interval = interval_seconds
        self.task = None

    async def start(self):
        """Start background keep-alive task."""
        self.task = asyncio.create_task(self._ping_loop())

    async def stop(self):
        """Stop background keep-alive task."""
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    async def _ping_loop(self):
        """Periodically execute SELECT 1 to keep compute warm."""
        while True:
            try:
                async with self.engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))
                    print(f"[Keep-Alive] Neon compute pinged")
            except Exception as e:
                print(f"[Keep-Alive] Ping failed: {e}")

            await asyncio.sleep(self.interval)

# FastAPI startup/shutdown
@app.on_event("startup")
async def startup_event():
    keep_alive = DatabaseKeepAlive(engine, interval_seconds=240)
    await keep_alive.start()
    app.state.keep_alive = keep_alive

@app.on_event("shutdown")
async def shutdown_event():
    await app.state.keep_alive.stop()
```

**Keep-Alive Trade-offs:**
- **Pros**: Reduces compute wake-up latency from 500ms to negligible
- **Cons**: Costs 1 connection + queries (minimal compute usage, but non-zero)
- **Best for**: High-traffic SaaS (benefits > costs)

#### Strategy C: Optimize Query Execution

```python
# database.py - Pre-compile frequently-used queries

from sqlalchemy import select
from sqlalchemy.orm import selectinload

class OptimizedQueries:
    """Pre-compiled statements to reduce SQL parsing."""

    @staticmethod
    def user_with_todos(user_id: int):
        return (
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.todos))
        )

# Usage in route
@app.get("/users/{user_id}")
async def get_user(user_id: int, session: AsyncSession = Depends(get_session)):
    stmt = OptimizedQueries.user_with_todos(user_id)
    user = await session.scalar(stmt)
    return user
```

#### Strategy D: Lazy Connection Acquisition

```python
# Only create connection when first query runs (not on app startup)

@app.on_event("startup")
async def startup_event():
    # Do NOT connect on startup
    # Connections established on-demand in first request
    pass

# In route handlers
@app.get("/health")
async def health(session: AsyncSession = Depends(get_session)):
    # Connection acquired here (lazy initialization)
    try:
        await session.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "reason": str(e)}, 500
```

#### Strategy E: Timeout Adjustments

```python
# Handle compute suspension gracefully

from sqlalchemy.exc import DBAPIError
import time

async def execute_with_retry(session, statement, max_retries=2):
    """Execute query with retry on compute suspension."""
    for attempt in range(max_retries):
        try:
            result = await session.execute(statement)
            return result
        except DBAPIError as e:
            if "timeout" in str(e).lower() and attempt < max_retries - 1:
                print(f"Compute suspended, retrying in 1s...")
                await asyncio.sleep(1)
            else:
                raise
```

### 3.3 Cold Start Mitigation Summary

| Strategy | Latency Reduction | Cost | Complexity |
|----------|-------------------|------|-----------|
| QueuePool | Minimal (50-100ms) | None | Low |
| Keep-Alive | High (400-500ms saved) | ~1 compute unit/hour | Medium |
| Lazy Connection | Varies | None | Low |
| Query Optimization | Low (10-50ms) | None | Low |
| Retry Logic | High (on second attempt) | None | Medium |

**Recommendation**: For production SaaS:
1. Use **QueuePool** + **Keep-Alive** (best ROI)
2. Add **Retry logic** for transparent resilience
3. Monitor actual latencies via CloudWatch/Datadog

---

## 4. Database Migration Strategies: Alembic vs Manual

### 4.1 Alembic (Recommended for Production)

**Why Alembic:**
- Version control for schema changes
- Automatic diff generation (SQLModel → migration)
- Rollback capability
- Multi-environment support (dev/staging/prod)
- Lock mechanism prevents concurrent migrations

#### Setup with SQLModel

```bash
# Install
pip install alembic

# Initialize in project
alembic init migrations
```

**Configuration: `alembic.ini`**
```ini
sqlalchemy.url = postgresql://user:password@localhost/todo_db

[loggers]
keys = root,sqlalchemy

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

**Environment configuration: `env.py`**
```python
# alembic/env.py
import asyncio
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context
from app.models import Base  # Import SQLModel Base

config = context.config
fileConfig(config.config_file_name)

target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = os.environ.get("DATABASE_URL_SYNC")

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=StaticPool,
    )

    async with connectable.begin() as connection:
        await connection.run_sync(do_run_migrations)

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

**Creating migrations:**
```bash
# Auto-generate from SQLModel changes
alembic revision --autogenerate -m "Add user table"

# Manual migration
alembic revision -m "Create indexes"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1

# Check current version
alembic current
```

**Migration file example: `alembic/versions/001_initial.py`**
```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade() -> None:
    op.create_table(
        'user',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
    )
    op.create_index(op.f('ix_user_email'), 'user', ['email'], unique=True)

def downgrade() -> None:
    op.drop_index(op.f('ix_user_email'), table_name='user')
    op.drop_table('user')
```

### 4.2 Manual Migrations

**When to use manual:**
- Complex schema changes requiring procedural SQL
- Data transformations during migration
- Custom PostgreSQL extensions

**Script structure:**
```bash
migrations/
├── 001_initial_schema.sql
├── 002_add_user_status.sql
├── 003_data_migration.sql
└── apply.sh  # Version tracking and execution
```

**`migrations/apply.sh`:**
```bash
#!/bin/bash
set -e

# Track applied migrations in schema_version table
psql $DATABASE_URL << EOF
CREATE TABLE IF NOT EXISTS schema_version (
    id SERIAL PRIMARY KEY,
    version VARCHAR(50) UNIQUE NOT NULL,
    applied_at TIMESTAMPTZ DEFAULT NOW()
);
EOF

# Apply each migration in order
for file in migrations/*.sql; do
    version=$(basename "$file" .sql)

    if ! psql $DATABASE_URL -c "SELECT 1 FROM schema_version WHERE version='$version'" | grep -q 1; then
        echo "Applying $version..."
        psql $DATABASE_URL -f "$file"
        psql $DATABASE_URL -c "INSERT INTO schema_version (version) VALUES ('$version')"
    else
        echo "Already applied: $version"
    fi
done
```

### 4.3 Comparison Matrix

| Aspect | Alembic | Manual SQL |
|--------|---------|-----------|
| Version Control | Automatic | Manual tracking |
| Rollback | Built-in | Requires explicit script |
| Complex Changes | Generated (sometimes needs tweaking) | Full control |
| Team Collaboration | Cleaner (Python-based) | Harder to review |
| Learning Curve | Medium | Low |
| Recommended | Yes (>90% of cases) | For complex migrations |

**Production Recommendation:** **Alembic with manual review**
```python
# CI/CD process
1. Developer runs: alembic revision --autogenerate
2. Developer reviews generated migration
3. If needed, add custom SQL or data transformation
4. Commit migration file to git
5. CI applies: alembic upgrade head
```

---

## 5. Multi-Tenant User Isolation (RLS Pattern)

### 5.1 Architecture Overview

**Isolation levels (choose one or combine):**

1. **Application-level filtering** (recommended for 80% of cases)
   - Every query adds `WHERE user_id = $1`
   - Simple, explicit, debuggable
   - App responsible for compliance

2. **Row-Level Security (RLS)** (recommended for sensitive data)
   - PostgreSQL enforces access at database level
   - Prevents accidental data leakage
   - Added security layer

3. **Separate databases** (for extreme isolation)
   - One database per tenant
   - Complex to manage, ops nightmare

### 5.2 Application-Level Filtering (Recommended)

**SQLModel + SQLAlchemy pattern:**

```python
# models.py
from sqlmodel import SQLModel, Field
from datetime import datetime

class Todo(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    title: str
    description: str | None = None
    completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

**Repository pattern with user isolation:**

```python
# repository.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlmodel import Session

class TodoRepository:
    """All queries enforce user_id filtering."""

    def __init__(self, session: AsyncSession, user_id: int):
        self.session = session
        self.user_id = user_id

    async def get_todos(self) -> list[Todo]:
        """Fetch all user's todos."""
        stmt = select(Todo).where(Todo.user_id == self.user_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_todo(self, todo_id: int) -> Todo | None:
        """Fetch specific todo (with ownership check)."""
        stmt = (
            select(Todo)
            .where(Todo.id == todo_id)
            .where(Todo.user_id == self.user_id)  # CRITICAL: ownership check
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_todo(self, title: str, description: str | None = None) -> Todo:
        """Create todo for current user."""
        todo = Todo(
            user_id=self.user_id,
            title=title,
            description=description,
        )
        self.session.add(todo)
        await self.session.flush()
        return todo

    async def update_todo(self, todo_id: int, **updates) -> Todo:
        """Update todo (with ownership check)."""
        todo = await self.get_todo(todo_id)  # Ownership check embedded
        if not todo:
            raise ValueError(f"Todo {todo_id} not found")

        for key, value in updates.items():
            setattr(todo, key, value)

        await self.session.flush()
        return todo

    async def delete_todo(self, todo_id: int) -> bool:
        """Delete todo (with ownership check)."""
        todo = await self.get_todo(todo_id)  # Ownership check embedded
        if not todo:
            return False

        await self.session.delete(todo)
        await self.session.flush()
        return True
```

**FastAPI endpoint integration:**

```python
# dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthCredential
import jwt

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthCredential = Depends(security),
) -> dict:
    """Extract and verify JWT token."""
    token = credentials.credentials
    try:
        payload = jwt.decode(
            token,
            os.getenv("JWT_SECRET"),
            algorithms=["HS256"],
        )
        user_id: int = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )
        return {"user_id": user_id, "email": payload.get("email")}
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

# routes.py
@app.get("/todos")
async def list_todos(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List all todos for authenticated user."""
    repo = TodoRepository(session, current_user["user_id"])
    todos = await repo.get_todos()
    return todos

@app.get("/todos/{todo_id}")
async def get_todo(
    todo_id: int,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get specific todo (auto-filtered by user_id)."""
    repo = TodoRepository(session, current_user["user_id"])
    todo = await repo.get_todo(todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo

@app.post("/todos")
async def create_todo(
    data: TodoCreate,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create todo for current user."""
    repo = TodoRepository(session, current_user["user_id"])
    todo = await repo.create_todo(
        title=data.title,
        description=data.description,
    )
    await session.commit()
    return todo
```

### 5.3 Row-Level Security (RLS) - Database-Level Enforcement

**When to add RLS:**
- Highly sensitive data (healthcare, finance)
- Regulatory requirements (GDPR, HIPAA)
- Defense-in-depth strategy

**PostgreSQL RLS setup:**

```sql
-- Enable RLS on todo table
ALTER TABLE todo ENABLE ROW LEVEL SECURITY;

-- Create policy for SELECT (users see only their todos)
CREATE POLICY todo_select_policy ON todo
    FOR SELECT
    USING (user_id = current_user_id());

-- Create policy for INSERT (users can only insert their own todos)
CREATE POLICY todo_insert_policy ON todo
    FOR INSERT
    WITH CHECK (user_id = current_user_id());

-- Create policy for UPDATE (users can only update their own todos)
CREATE POLICY todo_update_policy ON todo
    FOR UPDATE
    USING (user_id = current_user_id())
    WITH CHECK (user_id = current_user_id());

-- Create policy for DELETE (users can only delete their own todos)
CREATE POLICY todo_delete_policy ON todo
    FOR DELETE
    USING (user_id = current_user_id());

-- Grant access to authenticated users
GRANT SELECT, INSERT, UPDATE, DELETE ON todo TO authenticated_user;
```

**Setting user context in connection:**

```python
# database.py
class RLSSessionFactory:
    """AsyncSession with RLS support."""

    def __init__(self, engine):
        self.engine = engine

    async def get_session_with_rls(self, user_id: int) -> AsyncSession:
        """Get session with RLS context set."""
        async with self.engine.begin() as conn:
            # Set user context for RLS policies
            await conn.execute(
                text(f"SELECT set_config('app.current_user_id', '{user_id}', false)")
            )

        # Create session with RLS user set
        async_session = async_sessionmaker(self.engine)
        session = async_session()
        await session.execute(
            text(f"SELECT set_config('app.current_user_id', '{user_id}', false)")
        )
        return session
```

### 5.4 Audit Logging for Multi-Tenant Access

**Track all data access for compliance:**

```python
# models.py
class AuditLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    entity_type: str  # "todo", "user", etc.
    entity_id: int
    action: str  # "select", "insert", "update", "delete"
    old_values: dict | None = None  # JSON
    new_values: dict | None = None  # JSON
    created_at: datetime = Field(default_factory=datetime.utcnow)

# audit.py
class AuditService:
    """Log all data modifications."""

    @staticmethod
    async def log_action(
        session: AsyncSession,
        user_id: int,
        entity_type: str,
        entity_id: int,
        action: str,
        old_values: dict | None = None,
        new_values: dict | None = None,
    ):
        """Create audit log entry."""
        log_entry = AuditLog(
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            old_values=old_values,
            new_values=new_values,
        )
        session.add(log_entry)

# In repository
class TodoRepository:
    async def update_todo(self, todo_id: int, **updates) -> Todo:
        todo = await self.get_todo(todo_id)
        old_values = {k: getattr(todo, k) for k in updates.keys()}

        for key, value in updates.items():
            setattr(todo, key, value)

        # Audit the change
        await AuditService.log_action(
            self.session,
            self.user_id,
            "todo",
            todo_id,
            "update",
            old_values=old_values,
            new_values=updates,
        )

        await self.session.flush()
        return todo
```

### 5.5 Testing Multi-Tenant Isolation

**Critical test: verify users can't access other users' data**

```python
# tests/test_isolation.py
import pytest
from app.models import User, Todo
from app.repository import TodoRepository

@pytest.mark.asyncio
async def test_user_cannot_access_other_user_todo(session, user1, user2):
    """Verify user1 cannot access user2's todo."""
    # Setup: user2 creates a todo
    todo = Todo(user_id=user2.id, title="User2's secret todo")
    session.add(todo)
    await session.flush()

    # Attempt: user1 tries to access user2's todo
    repo = TodoRepository(session, user1.id)
    retrieved = await repo.get_todo(todo.id)

    # Assert: user1 gets nothing (ownership check fails)
    assert retrieved is None

@pytest.mark.asyncio
async def test_user_can_only_update_own_todo(session, user1, user2):
    """Verify user1 cannot update user2's todo."""
    # Setup: user2 creates a todo
    todo = Todo(user_id=user2.id, title="User2's todo")
    session.add(todo)
    await session.flush()

    # Attempt: user1 tries to update user2's todo
    repo = TodoRepository(session, user1.id)
    with pytest.raises(ValueError):
        await repo.update_todo(todo.id, title="Hacked!")

    # Assert: todo unchanged
    await session.refresh(todo)
    assert todo.title == "User2's todo"

@pytest.mark.asyncio
async def test_list_todos_returns_only_user_todos(session, user1, user2):
    """Verify list_todos only returns current user's todos."""
    # Setup: mix todos from both users
    todos_u1 = [
        Todo(user_id=user1.id, title=f"User1 todo {i}") for i in range(3)
    ]
    todos_u2 = [
        Todo(user_id=user2.id, title=f"User2 todo {i}") for i in range(2)
    ]
    session.add_all(todos_u1 + todos_u2)
    await session.flush()

    # Execute: user1 lists todos
    repo = TodoRepository(session, user1.id)
    result = await repo.get_todos()

    # Assert: only user1's todos returned
    assert len(result) == 3
    assert all(todo.user_id == user1.id for todo in result)
```

---

## 6. Production Deployment Checklist

### 6.1 Environment Configuration

```python
# config.py
from pydantic import BaseSettings

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str  # postgresql+asyncpg://...
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600
    USE_NULL_POOL: bool = False  # For serverless

    # Authentication
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_SECONDS: int = 3600

    # API
    API_TITLE: str = "Todo API"
    API_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ALLOWED_ORIGINS: list[str] = ["https://example.com"]

    # Observability
    LOG_LEVEL: str = "INFO"
    SENTRY_DSN: str | None = None

    class Config:
        env_file = ".env"

settings = Settings()
```

### 6.2 Health Checks

```python
# health.py
@app.get("/health")
async def health_check(session: AsyncSession = Depends(get_session)):
    """Verify database connectivity."""
    try:
        await session.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e),
        }, 503

@app.get("/ready")
async def readiness_check():
    """Verify app is ready to receive traffic."""
    # Check migrations applied
    # Check external services
    return {"ready": True}
```

### 6.3 Logging & Monitoring

```python
# logging_config.py
import logging
import structlog

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Middleware for correlation IDs
from fastapi import Request
import uuid

@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    request.state.correlation_id = correlation_id

    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response
```

---

## Summary Table: Neon PostgreSQL Production Patterns

| Area | Pattern | Rationale |
|------|---------|-----------|
| **Connection Strings** | URL-encode passwords; require SSL | Security + compatibility |
| **Pool Configuration** | QueuePool (5-10 size, 3600s recycle, pre-ping) | Balance availability + resource usage |
| **Cold Starts** | Keep-Alive task + Retry logic | Reduces latency without breaking changes |
| **Migrations** | Alembic + manual review | Version control + flexibility |
| **Multi-Tenancy** | Application filtering + optional RLS | Security at app + DB level |
| **User Isolation** | Repository pattern with `user_id` checks | Simple, explicit, testable |
| **Audit Trail** | AuditLog table + middleware | Compliance + debugging |
| **Health Checks** | `/health` (DB) + `/ready` (app readiness) | Observability + graceful degradation |

---

## References & Resources

- [Neon Documentation](https://neon.com/docs)
- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [asyncpg Connection Pool](https://magicstack.github.io/asyncpg/current/api/index.html#connection-pools)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- [PostgreSQL Row-Level Security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [SQLModel Documentation](https://sqlmodel.tiangolo.com/)

---

**Last Updated**: 2026-02-05
**Status**: Production Ready
**Next Review**: When Neon, FastAPI, or SQLAlchemy releases major updates
