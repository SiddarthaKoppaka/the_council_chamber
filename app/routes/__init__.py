"""
Routes package - FastAPI routers for chat and arena endpoints.
"""

from app.routes.chat import router as chat_router
from app.routes.arena import router as arena_router

__all__ = ["chat_router", "arena_router"]
