"""FastAPI application factory for Todo backend."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from todo.db import init_db, close_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager for startup/shutdown events."""
    # Startup: Initialize database
    try:
        await init_db()
    except RuntimeError as e:
        # Log but don't fail startup if DB not configured (for local dev)
        print(f"Warning: Database initialization skipped: {e}")

    yield

    # Shutdown: Close database connections
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Todo Evolution API",
        description="REST API for the Todo Evolution web application",
        version="2.0.0",
        lifespan=lifespan,
    )

    # Configure CORS for frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "https://todo-evolution.vercel.app",
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # Import and register routes
    from todo.api.routes import router
    from todo.api.chat import router as chat_router
    app.include_router(router)
    app.include_router(chat_router)

    return app


# Default app instance for uvicorn
app = create_app()


__all__ = ["app", "create_app"]
