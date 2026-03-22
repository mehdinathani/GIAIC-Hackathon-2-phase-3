"""FastAPI dependencies for authentication and database access."""

import os
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
import jwt

from todo.db.session import get_session
from todo.repository import SQLModelTaskRepository

# JWT Configuration
JWT_ALGORITHM = "HS256"


def _get_jwt_secret() -> str:
    return os.getenv("BETTER_AUTH_SECRET", "")

# Security scheme for Swagger UI
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> str:
    """Extract and verify user_id from JWT token.

    Raises HTTPException 401 if:
    - No token provided
    - Token is expired
    - Token signature is invalid
    - Token doesn't contain user ID
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    secret = _get_jwt_secret()
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server misconfiguration: BETTER_AUTH_SECRET not set",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=[JWT_ALGORITHM],
        )
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user ID",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user_id

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_repository(
    session: AsyncSession = Depends(get_session),
) -> SQLModelTaskRepository:
    """Create a repository instance with the current database session."""
    return SQLModelTaskRepository(session)


# Type aliases for cleaner route signatures
CurrentUser = Annotated[str, Depends(get_current_user)]
TaskRepository = Annotated[SQLModelTaskRepository, Depends(get_repository)]
DbSession = Annotated[AsyncSession, Depends(get_session)]


__all__ = [
    "get_current_user",
    "get_repository",
    "CurrentUser",
    "TaskRepository",
    "DbSession",
]
