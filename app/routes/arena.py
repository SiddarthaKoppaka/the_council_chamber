"""
Arena Route - Council of Advisors endpoint.

This route provides a multi-LLM arena where Claude, GPT, and Gemini
independently provide their perspectives on any topic.
"""

import logging
from fastapi import APIRouter, HTTPException

from app.models.schemas import ArenaRequest, ArenaResponse, AdvisorName, AdvisorResponse
from app.agents.council import get_coordinator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/arena", tags=["arena"])


@router.post("", response_model=ArenaResponse)
async def arena(request: ArenaRequest) -> ArenaResponse:
    """
    Get perspectives from the Council of Advisors.
    
    Send a message to get independent perspectives from multiple AI models:
    - **Claude** - The Thoughtful One (notices risks, considers implications)
    - **GPT** - The Analytical One (data-driven, backs up with facts)
    - **Gemini** - The Practical One (real-world focus, pragmatic)
    
    Each advisor analyzes independently without seeing others' responses,
    giving you diverse, unbiased perspectives.
    
    **Parameters:**
    - `message`: Your question or topic
    - `session_id`: Optional - include to continue a conversation
    - `topic`: Optional - set a topic for focused discussion
    - `ask_advisors`: Optional - specific advisors to ask (default: all)
    
    **Example:**
    ```json
    {
        "message": "Should I learn Rust or Go in 2024?",
        "topic": "programming"
    }
    ```
    """
    try:
        logger.info(f"Arena request: {request.message[:100]}...")
        
        coordinator = await get_coordinator()
        
        # Convert advisor names to strings if provided
        advisors_to_ask = None
        if request.ask_advisors:
            advisors_to_ask = [a.value for a in request.ask_advisors]
        
        result = await coordinator.chat(
            message=request.message,
            session_id=request.session_id,
            topic=request.topic,
            advisors_to_ask=advisors_to_ask,
        )
        
        # Format responses
        formatted_responses = {}
        for name, data in result.get("responses", {}).items():
            formatted_responses[name] = AdvisorResponse(
                advisor=AdvisorName(name),
                emoji=data.get("emoji", ""),
                content=data["content"],
                research_performed=data.get("research", []),
            )
        
        return ArenaResponse(
            session_id=result["session_id"],
            topic=result.get("topic"),
            responses=formatted_responses,
            context_data=result.get("context_data"),
        )
    
    except Exception as e:
        logger.error(f"Arena error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing your request: {str(e)}"
        )


@router.get("/health")
async def health():
    """Health check for the arena route."""
    return {"status": "healthy", "route": "arena"}


@router.get("/advisors")
async def list_advisors():
    """List available advisors and their personalities."""
    return {
        "advisors": [
            {
                "name": AdvisorName.CLAUDE.value,
                "title": "The Thoughtful One",
                "focus": "Notices risks, considers long-term implications",
            },
            {
                "name": AdvisorName.GPT.value,
                "title": "The Analytical One",
                "focus": "Data-driven, backs things up with facts",
            },
            {
                "name": AdvisorName.GEMINI.value,
                "title": "The Practical One",
                "focus": "Real-world focus, pragmatic advice",
            },
        ]
    }
