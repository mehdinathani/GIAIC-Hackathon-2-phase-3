# Todo Evolution - Phase II

A full-stack web application for task management with smart recurrence, evolved from a CLI application.

## Features

- **User Authentication**: Secure login/signup with Better Auth
- **Task Management**: Create, update, delete, and complete tasks
- **Smart Recurrence**: Daily and weekly recurring tasks auto-spawn on completion
- **Priority Levels**: High, Medium, Low with visual color coding
- **Overdue Indicators**: Visual alerts for past-due tasks
- **Search & Filter**: Find tasks by title, description, or priority
- **Bulk Operations**: Select and manage multiple tasks at once
- **Multi-tenant**: Each user has their own isolated task list

## Tech Stack

### Backend
- Python 3.13+
- FastAPI
- SQLModel (SQLAlchemy + Pydantic)
- Neon PostgreSQL
- JWT Authentication

### Frontend
- Next.js 15+
- TypeScript
- Tailwind CSS
- Better Auth
- Lucide React Icons

## Quick Start

### Prerequisites

- Python 3.13+
- Node.js 20+
- Neon PostgreSQL account (or local PostgreSQL)

### 1. Clone and Setup

```bash
git clone https://github.com/your-org/todo-evolution-phase2.git
cd todo-evolution-phase2
git checkout 004-web-evolution
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env with your DATABASE_URL and BETTER_AUTH_SECRET
```

### 3. Database Migration

```bash
# From backend directory
alembic upgrade head
```

### 4. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env.local
# Edit .env.local with matching BETTER_AUTH_SECRET
```

### 5. Run Development Servers

```bash
# Terminal 1: Backend
cd backend
uvicorn todo.api:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev
```

### 6. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Environment Variables

### Backend (.env)

```bash
DATABASE_URL=postgres://user:pass@host/db?sslmode=require
BETTER_AUTH_SECRET=your-32-char-secret-here
DEBUG=false
LOG_LEVEL=INFO
```

### Frontend (.env.local)

```bash
BETTER_AUTH_SECRET=your-32-char-secret-here  # Must match backend
BETTER_AUTH_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000
DATABASE_URL=postgres://user:pass@host/db?sslmode=require
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Health check |
| GET | /api/v1/tasks | List tasks (with filters) |
| POST | /api/v1/tasks | Create task |
| GET | /api/v1/tasks/{id} | Get task |
| PATCH | /api/v1/tasks/{id} | Update task |
| DELETE | /api/v1/tasks/{id} | Delete task |
| POST | /api/v1/tasks/{id}/complete | Complete (with recurrence) |
| POST | /api/v1/tasks/{id}/toggle | Toggle completion |

## Docker Development

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Testing

```bash
# Backend tests
cd backend
pytest

# With coverage
pytest --cov=todo --cov-report=html
```

## Project Structure

```
todo-evolution-phase2/
├── backend/
│   ├── todo/
│   │   ├── api/           # FastAPI routes and dependencies
│   │   ├── db/            # Database connection and sessions
│   │   ├── models.py      # SQLModel entities and DTOs
│   │   ├── repository.py  # Data access layer
│   │   └── service.py     # Business logic (preserved from Phase I)
│   ├── tests/
│   ├── alembic/           # Database migrations
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js pages
│   │   ├── components/    # React components
│   │   ├── hooks/         # Custom hooks
│   │   ├── lib/           # Auth and API clients
│   │   └── types/         # TypeScript types
│   └── package.json
├── specs/                 # Design documents
├── docker-compose.yml
└── README.md
```

## License

MIT
