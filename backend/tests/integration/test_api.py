"""Integration tests for REST API endpoints."""

import os
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, AsyncMock, MagicMock

import jwt
from httpx import AsyncClient, ASGITransport

# Set test environment variables before importing app
os.environ["BETTER_AUTH_SECRET"] = "test-secret-at-least-32-characters-long"
os.environ["DATABASE_URL"] = ""  # Will be mocked

from todo.api import create_app
from todo.models import Task, PriorityEnum, RecurrenceEnum


# =============================================================================
# Test Fixtures
# =============================================================================


def create_test_jwt(user_id: str = "test-user-123") -> str:
    """Create a valid JWT for testing."""
    payload = {
        "sub": user_id,
        "email": f"{user_id}@test.com",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, os.environ["BETTER_AUTH_SECRET"], algorithm="HS256")


@pytest.fixture
def auth_headers():
    """Create authorization headers with valid JWT."""
    token = create_test_jwt()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_tasks():
    """Sample tasks for testing."""
    now = datetime.now(timezone.utc)
    return [
        Task(
            id=1,
            user_id="test-user-123",
            title="Test Task 1",
            priority=PriorityEnum.HIGH,
            completed=False,
            tags=["#test"],
            created_at=now,
            updated_at=now,
        ),
        Task(
            id=2,
            user_id="test-user-123",
            title="Test Task 2",
            priority=PriorityEnum.LOW,
            completed=True,
            tags=["#done"],
            created_at=now,
            updated_at=now,
        ),
    ]


# =============================================================================
# Health Check Tests
# =============================================================================


@pytest.mark.asyncio
async def test_health_check():
    """Test health endpoint returns healthy status."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "2.0.0"


# =============================================================================
# Authentication Tests
# =============================================================================


@pytest.mark.asyncio
async def test_list_tasks_requires_auth():
    """Test that listing tasks requires authentication."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/tasks")

    assert response.status_code == 401
    assert "Authorization header required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_token_rejected():
    """Test that invalid JWT tokens are rejected."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/tasks",
            headers={"Authorization": "Bearer invalid-token"},
        )

    assert response.status_code == 401
    assert "Invalid token" in response.json()["detail"]


@pytest.mark.asyncio
async def test_expired_token_rejected():
    """Test that expired JWT tokens are rejected."""
    # Create an expired token
    payload = {
        "sub": "test-user",
        "iat": datetime.now(timezone.utc) - timedelta(hours=2),
        "exp": datetime.now(timezone.utc) - timedelta(hours=1),
    }
    expired_token = jwt.encode(
        payload,
        os.environ["BETTER_AUTH_SECRET"],
        algorithm="HS256"
    )

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {expired_token}"},
        )

    assert response.status_code == 401
    assert "Token expired" in response.json()["detail"]


# =============================================================================
# Task CRUD Tests (with mocked repository)
# =============================================================================


@pytest.mark.asyncio
async def test_list_tasks_returns_empty_list(auth_headers):
    """Test listing tasks returns empty list when no tasks exist."""
    app = create_app()

    mock_repo = MagicMock()
    mock_repo.get_all = AsyncMock(return_value=[])

    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/tasks", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["tasks"] == []
        assert data["total"] == 0
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_task_validates_title(auth_headers):
    """Test that task creation validates title field."""
    app = create_app()

    mock_repo = MagicMock()
    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/tasks",
                headers=auth_headers,
                json={"title": ""},  # Empty title should fail
            )

        assert response.status_code == 422  # Validation error
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_task_validates_tags(auth_headers):
    """Test that task creation validates tag format."""
    app = create_app()

    mock_repo = MagicMock()
    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/tasks",
                headers=auth_headers,
                json={
                    "title": "Test Task",
                    "tags": ["invalid-tag"],  # Missing # prefix
                },
            )

        assert response.status_code == 422  # Validation error
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_nonexistent_task_returns_404(auth_headers):
    """Test getting a non-existent task returns 404."""
    app = create_app()

    mock_repo = MagicMock()
    mock_repo.get = AsyncMock(return_value=None)

    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/tasks/99999",
                headers=auth_headers,
            )

        assert response.status_code == 404
    finally:
        app.dependency_overrides.clear()


# =============================================================================
# Request Validation Tests
# =============================================================================


@pytest.mark.asyncio
async def test_invalid_priority_rejected(auth_headers):
    """Test that invalid priority values are rejected."""
    app = create_app()

    mock_repo = MagicMock()
    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/tasks",
                headers=auth_headers,
                json={
                    "title": "Test Task",
                    "priority": "INVALID",
                },
            )

        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_invalid_recurrence_rejected(auth_headers):
    """Test that invalid recurrence values are rejected."""
    app = create_app()

    mock_repo = MagicMock()
    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/tasks",
                headers=auth_headers,
                json={
                    "title": "Test Task",
                    "recurrence": "MONTHLY",  # Not supported
                },
            )

        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


# =============================================================================
# Query Parameter Tests
# =============================================================================


@pytest.mark.asyncio
async def test_pagination_parameters(auth_headers):
    """Test that pagination parameters are validated."""
    app = create_app()

    mock_repo = MagicMock()
    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Test invalid page number
            response = await client.get(
                "/api/v1/tasks?page=0",  # Must be >= 1
                headers=auth_headers,
            )

        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_per_page_limit(auth_headers):
    """Test that per_page has a maximum limit."""
    app = create_app()

    mock_repo = MagicMock()
    from todo.api.deps import get_repository
    app.dependency_overrides[get_repository] = lambda: mock_repo

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Test exceeding max per_page
            response = await client.get(
                "/api/v1/tasks?per_page=200",  # Max is 100
                headers=auth_headers,
            )

        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()
