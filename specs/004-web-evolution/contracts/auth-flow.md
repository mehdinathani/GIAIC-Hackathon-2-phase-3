# Authentication Flow: Web Evolution

**Feature**: 004-web-evolution
**Date**: 2026-02-05

## Overview

This document describes the JWT-based stateless authentication flow between the Next.js frontend (Better Auth) and the FastAPI backend.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                        │
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐   │
│  │   Browser    │    │  Better Auth │    │   API Client     │   │
│  │   (User)     │◄──►│   Session    │◄──►│  (Bearer Token)  │   │
│  └──────────────┘    └──────────────┘    └────────┬─────────┘   │
│                                                    │             │
└────────────────────────────────────────────────────┼─────────────┘
                                                     │
                        Authorization: Bearer <JWT>  │
                                                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Backend (FastAPI)                         │
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐   │
│  │ JWT Verify   │───►│  Extract     │───►│   Repository     │   │
│  │ Middleware   │    │  user_id     │    │   (user_id)      │   │
│  └──────────────┘    └──────────────┘    └────────┬─────────┘   │
│                                                    │             │
│                                                    ▼             │
│                                            ┌──────────────┐      │
│                                            │   Neon DB    │      │
│                                            │  (filtered)  │      │
│                                            └──────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Sequence Diagrams

### 1. User Registration

```
User                Frontend               Better Auth              Backend
 │                     │                       │                       │
 │  Fill Register Form │                       │                       │
 │────────────────────►│                       │                       │
 │                     │                       │                       │
 │                     │  auth.signUp(email,   │                       │
 │                     │  password, name)      │                       │
 │                     │──────────────────────►│                       │
 │                     │                       │                       │
 │                     │                       │  Create user in       │
 │                     │                       │  Better Auth DB       │
 │                     │                       │                       │
 │                     │  Session + JWT        │                       │
 │                     │◄──────────────────────│                       │
 │                     │                       │                       │
 │  Redirect to        │                       │                       │
 │  Dashboard          │                       │                       │
 │◄────────────────────│                       │                       │
```

### 2. User Login

```
User                Frontend               Better Auth              Backend
 │                     │                       │                       │
 │  Submit Login Form  │                       │                       │
 │────────────────────►│                       │                       │
 │                     │                       │                       │
 │                     │  auth.signIn(email,   │                       │
 │                     │  password)            │                       │
 │                     │──────────────────────►│                       │
 │                     │                       │                       │
 │                     │                       │  Verify credentials   │
 │                     │                       │  Generate JWT         │
 │                     │                       │                       │
 │                     │  Session {            │                       │
 │                     │    token: <JWT>,      │                       │
 │                     │    user: {...}        │                       │
 │                     │  }                    │                       │
 │                     │◄──────────────────────│                       │
 │                     │                       │                       │
 │  Store session      │                       │                       │
 │  (HTTP-only cookie) │                       │                       │
 │◄────────────────────│                       │                       │
```

### 3. Authenticated API Request

```
User                Frontend               Backend                  Neon DB
 │                     │                       │                       │
 │  View Tasks         │                       │                       │
 │────────────────────►│                       │                       │
 │                     │                       │                       │
 │                     │  GET /api/v1/tasks    │                       │
 │                     │  Authorization:       │                       │
 │                     │    Bearer <JWT>       │                       │
 │                     │──────────────────────►│                       │
 │                     │                       │                       │
 │                     │                       │  1. Verify JWT        │
 │                     │                       │     signature         │
 │                     │                       │  2. Extract user_id   │
 │                     │                       │     from 'sub' claim  │
 │                     │                       │  3. Check expiry      │
 │                     │                       │                       │
 │                     │                       │  SELECT * FROM tasks  │
 │                     │                       │  WHERE user_id = ?    │
 │                     │                       │──────────────────────►│
 │                     │                       │                       │
 │                     │                       │  [Task rows]          │
 │                     │                       │◄──────────────────────│
 │                     │                       │                       │
 │                     │  200 OK               │                       │
 │                     │  { tasks: [...] }     │                       │
 │                     │◄──────────────────────│                       │
 │                     │                       │                       │
 │  Render Task List   │                       │                       │
 │◄────────────────────│                       │                       │
```

### 4. Token Refresh (Handled by Better Auth)

```
User                Frontend               Better Auth              Backend
 │                     │                       │                       │
 │  Any Action         │                       │                       │
 │────────────────────►│                       │                       │
 │                     │                       │                       │
 │                     │  Check session age    │                       │
 │                     │  (updateAge: 24h)     │                       │
 │                     │                       │                       │
 │                     │  [If session old]     │                       │
 │                     │  auth.refreshSession()│                       │
 │                     │──────────────────────►│                       │
 │                     │                       │                       │
 │                     │                       │  Generate new JWT     │
 │                     │                       │  with new expiry      │
 │                     │                       │                       │
 │                     │  New Session          │                       │
 │                     │◄──────────────────────│                       │
 │                     │                       │                       │
 │                     │  Continue with new    │                       │
 │                     │  token                │                       │
 │                     │──────────────────────────────────────────────►│
```

---

## JWT Token Structure

### Header
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

### Payload (Claims)
```json
{
  "sub": "user_abc123",          // User ID (used for data isolation)
  "email": "user@example.com",   // User email
  "name": "John Doe",            // User display name
  "iat": 1738800000,             // Issued at (Unix timestamp)
  "exp": 1739404800,             // Expiration (Unix timestamp)
  "iss": "todo-evolution"        // Issuer
}
```

### Signature
```
HMACSHA256(
  base64UrlEncode(header) + "." + base64UrlEncode(payload),
  BETTER_AUTH_SECRET
)
```

---

## Security Considerations

### Token Storage
- **Frontend**: HTTP-only, Secure, SameSite=Strict cookies
- **Never**: localStorage, sessionStorage, or accessible JS variables

### Token Validation (Backend)
```python
# Required checks
1. Verify signature with BETTER_AUTH_SECRET
2. Check 'exp' claim is in the future
3. Extract 'sub' claim as user_id
4. Reject if any check fails
```

### Environment Variables
```bash
# Frontend (.env.local)
BETTER_AUTH_SECRET=<shared-secret-min-32-chars>
BETTER_AUTH_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000

# Backend (.env)
BETTER_AUTH_SECRET=<same-shared-secret>
DATABASE_URL=postgres://...@neon.tech/...
```

### CORS Configuration
```python
# Backend CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://todo-evolution.vercel.app"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
```

---

## Error Handling

### 401 Unauthorized Responses

| Scenario | Error Message | Frontend Action |
|----------|---------------|-----------------|
| No token | "Authorization header required" | Redirect to /login |
| Invalid token | "Invalid token signature" | Clear session, redirect to /login |
| Expired token | "Token expired" | Attempt refresh, then redirect if fails |
| Missing 'sub' | "Invalid token: missing user ID" | Clear session, redirect to /login |

### Frontend Error Handler
```typescript
// lib/api.ts
async function handleApiError(response: Response) {
  if (response.status === 401) {
    // Clear invalid session
    await authClient.signOut();
    // Redirect to login
    window.location.href = '/login';
    throw new AuthError('Session expired');
  }
  throw new ApiError(response.status, await response.text());
}
```

---

## Implementation Checklist

- [ ] Better Auth configured with JWT session type
- [ ] BETTER_AUTH_SECRET set in both frontend and backend
- [ ] Frontend API client attaches Bearer token to requests
- [ ] Backend JWT middleware extracts and validates tokens
- [ ] All repository methods require user_id parameter
- [ ] CORS configured for production and development origins
- [ ] Token refresh mechanism tested
- [ ] Error handling for expired/invalid tokens
