# Quickstart: Web Evolution

**Feature**: 004-web-evolution
**Date**: 2026-02-05

## Prerequisites

- Python 3.13+
- Node.js 20+ LTS
- Neon PostgreSQL account (free tier available)
- Git

## Repository Setup

```bash
# Clone repository (if not already done)
git clone https://github.com/your-org/todo-evolution-phase2.git
cd todo-evolution-phase2

# Switch to feature branch
git checkout 004-web-evolution
```

---

## Backend Setup

### 1. Python Environment

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate (Linux/macOS)
source .venv/bin/activate

# Activate (Windows)
.venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"
```

### 2. Environment Configuration

Create `backend/.env`:
```bash
# Database (get from Neon dashboard)
DATABASE_URL=postgres://user:pass@ep-xxx.region.aws.neon.tech/dbname?sslmode=require

# Authentication (must match frontend)
BETTER_AUTH_SECRET=your-secure-secret-at-least-32-characters-long

# Optional
DEBUG=true
LOG_LEVEL=INFO
```

### 3. Database Migration

```bash
# Run migrations
alembic upgrade head

# Verify connection
python -c "from todo.db import engine; print('DB connected!')"
```

### 4. Run Backend Server

```bash
# Development server with hot reload
uvicorn todo.api:app --reload --port 8000

# Verify health
curl http://localhost:8000/health
# Expected: {"status": "healthy", "version": "2.0.0"}
```

### 5. Run Backend Tests

```bash
# All tests (including Phase I tests)
pytest

# API tests only
pytest tests/integration/test_api.py -v

# With coverage
pytest --cov=todo --cov-report=html
```

---

## Frontend Setup

### 1. Node.js Environment

```bash
cd frontend

# Install dependencies
npm install

# Or with pnpm (recommended)
pnpm install
```

### 2. Environment Configuration

Create `frontend/.env.local`:
```bash
# Better Auth
BETTER_AUTH_SECRET=your-secure-secret-at-least-32-characters-long
BETTER_AUTH_URL=http://localhost:3000

# API URL
NEXT_PUBLIC_API_URL=http://localhost:8000

# Database for Better Auth (can be separate or same as backend)
DATABASE_URL=postgres://user:pass@ep-xxx.region.aws.neon.tech/auth_db?sslmode=require
```

### 3. Database Setup (Better Auth)

```bash
# Generate Better Auth tables
npx better-auth db:push
```

### 4. Run Frontend Server

```bash
# Development server
npm run dev

# Open browser
open http://localhost:3000
```

### 5. Run Frontend Tests

```bash
# Unit tests
npm run test

# E2E tests (requires backend running)
npm run test:e2e
```

---

## Neon PostgreSQL Setup

### 1. Create Project

1. Go to [Neon Console](https://console.neon.tech)
2. Create new project: `todo-evolution`
3. Note the connection string

### 2. Create Databases

You may use a single database or separate:
- **Option A**: Single database for both backend and Better Auth
- **Option B**: Separate databases (recommended for production)

### 3. Connection String Format

```
# Direct connection (for migrations)
postgres://user:pass@ep-xxx.region.aws.neon.tech/dbname?sslmode=require

# Pooled connection (for application - add pgbouncer)
postgres://user:pass@ep-xxx.region.aws.neon.tech/dbname?sslmode=require&pgbouncer=true
```

---

## Development Workflow

### Typical Development Session

```bash
# Terminal 1: Backend
cd backend
source .venv/bin/activate
uvicorn todo.api:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev

# Terminal 3: Testing
cd backend
pytest --watch  # Auto-run tests on file changes
```

### Common Tasks

| Task | Command |
|------|---------|
| Run all backend tests | `cd backend && pytest` |
| Run specific test file | `pytest tests/unit/test_service.py -v` |
| Generate migration | `alembic revision --autogenerate -m "description"` |
| Apply migrations | `alembic upgrade head` |
| Rollback migration | `alembic downgrade -1` |
| Check API docs | Open http://localhost:8000/docs |
| Check coverage | `pytest --cov=todo --cov-report=html && open htmlcov/index.html` |

### API Testing with curl

```bash
# Create task (replace TOKEN with your JWT)
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Test task", "priority": "HIGH"}'

# List tasks
curl http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer $TOKEN"

# Complete task
curl -X POST http://localhost:8000/api/v1/tasks/1/complete \
  -H "Authorization: Bearer $TOKEN"
```

---

## Troubleshooting

### Backend Issues

**Database connection failed:**
```bash
# Check connection string
echo $DATABASE_URL

# Test connection
python -c "import asyncpg; asyncio.run(asyncpg.connect('$DATABASE_URL'))"
```

**JWT verification failed:**
```bash
# Ensure secrets match
# Frontend: BETTER_AUTH_SECRET in .env.local
# Backend: BETTER_AUTH_SECRET in .env
# They MUST be identical
```

**Module not found:**
```bash
# Reinstall in development mode
pip install -e ".[dev]"
```

### Frontend Issues

**Better Auth database error:**
```bash
# Regenerate schema
npx better-auth db:push --force
```

**API CORS error:**
```
# Check backend CORS configuration includes your frontend URL
# See backend/todo/api/middleware.py
```

**Session not persisting:**
```
# Ensure cookies are being set
# Check browser DevTools > Application > Cookies
# Verify HTTP-only, Secure (in prod), SameSite settings
```

---

## Deployment

### Backend (Railway/Fly.io)

1. Set environment variables in dashboard
2. Ensure DATABASE_URL uses pooled connection
3. Run migrations: `alembic upgrade head`

### Frontend (Vercel)

1. Import Git repository
2. Set environment variables
3. Deploy

### Environment Variables Checklist

| Variable | Backend | Frontend | Notes |
|----------|---------|----------|-------|
| DATABASE_URL | Yes | Yes | May be different DBs |
| BETTER_AUTH_SECRET | Yes | Yes | MUST match |
| BETTER_AUTH_URL | No | Yes | Frontend URL |
| NEXT_PUBLIC_API_URL | No | Yes | Backend URL |

---

## Next Steps

1. Run `/sp.tasks` to generate implementation tasks
2. Follow TDD: write tests first, then implement
3. Ensure all 74 Phase I tests continue passing
4. Add API integration tests for new endpoints
