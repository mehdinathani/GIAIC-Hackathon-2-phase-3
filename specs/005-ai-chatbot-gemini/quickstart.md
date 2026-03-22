# Quickstart: Gemini AI Chatbot (005-ai-chatbot-gemini)

## Prerequisites

- Python 3.13+ with backend dependencies installed
- Node.js 20+ with frontend dependencies installed
- Neon PostgreSQL database (or local SQLite for dev)
- Gemini API key (free tier)

## Setup

### 1. Get a Gemini API Key

1. Go to https://aistudio.google.com/app/apikey
2. Click "Create API Key"
3. Copy the key

### 2. Configure Environment

Add to `backend/.env`:

```env
# Existing vars (unchanged)
DATABASE_URL=postgresql+asyncpg://...
BETTER_AUTH_SECRET=...

# New vars for AI chatbot
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.0-flash
```

### 3. Install New Dependencies

```bash
cd backend
pip install "google-genai>=1.0" "mcp[cli]>=1.0"
```

### 4. Run Database Migration

```bash
cd backend
alembic upgrade head  # applies 003_add_messages migration
```

### 5. Start Backend

```bash
cd backend
uvicorn todo.api:app --reload --port 8000
```

### 6. Start Frontend

```bash
cd frontend
npm run dev
```

### 7. Test the Chat

1. Open http://localhost:3000
2. Log in or register
3. Navigate to the Chat page
4. Type: "Create a task called Buy groceries with high priority"
5. Verify the task appears in your task list

## API Quick Test

```bash
# Get a JWT token (assumes you have a session)
TOKEN="your_jwt_token"

# Send a chat message
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Show me my tasks"}'

# Get chat history
curl http://localhost:8000/api/v1/chat/messages \
  -H "Authorization: Bearer $TOKEN"
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| 429 from Gemini | Free tier limit hit (10 RPM). Wait 60s. |
| "GEMINI_API_KEY not set" | Check `backend/.env` has the key |
| Import error `google.genai` | Run `pip install google-genai` |
| Chat returns 401 | JWT expired. Log in again in frontend. |
