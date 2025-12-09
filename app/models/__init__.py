"""
Models package - Pydantic schemas and LangGraph state definitions.
"""

from app.models.schemas import (
    # Chat models
    ChatMessage,
    ChatRequest,
    ChatResponse,
    # Arena models
    AdvisorName,
    AdvisorResponse,
    ArenaRequest,
    ArenaResponse,
    # Session models
    SessionInfo,
    SessionListResponse,
    # Legacy car models (for optional car module)
    CarFaxInfo,
    CarListing,
    CarSearchParams,
)
from app.models.state import (
    SingleAgentState,
    AdvisorState,
    CouncilState,
)

__all__ = [
    # Chat
    "ChatMessage",
    "ChatRequest",
    "ChatResponse",
    # Arena
    "AdvisorName",
    "AdvisorResponse",
    "ArenaRequest",
    "ArenaResponse",
    # Session
    "SessionInfo",
    "SessionListResponse",
    # State
    "SingleAgentState",
    "AdvisorState",
    "CouncilState",
    # Legacy car
    "CarFaxInfo",
    "CarListing",
    "CarSearchParams",
]
