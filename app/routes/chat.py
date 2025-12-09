"""
Chat Route - Single agent chatbot endpoint.

This route provides a conversational interface with a single AI assistant.
Sessions are persisted to SQLite.
"""

import logging
from typing import List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.schemas import ChatRequest, ChatResponse
from app.agents.single_agent import chat_with_agent, get_session_history

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


class SessionHistoryResponse(BaseModel):
    """Response for session history endpoint."""
    session_id: str
    messages: List[dict]


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Chat with the AI assistant.
    
    Send a message and receive a response. The assistant can research
    topics using web search and adapts to your conversation topic.
    
    **Parameters:**
    - `message`: Your message
    - `session_id`: Optional - include to continue a conversation
    - `topic`: Optional - set a topic for focused discussion
    
    **Examples:**
    - General: "What are the best practices for learning Python?"
    - With topic: {"message": "What should I focus on?", "topic": "machine learning"}
    """
    try:
        logger.info(f"Chat request: {request.message[:100]}...")
        
        result = await chat_with_agent(
            message=request.message,
            session_id=request.session_id,
            topic=request.topic,
        )
        
        return ChatResponse(
            response=result["response"],
            session_id=result["session_id"],
            topic=result.get("topic"),
            tool_calls=result["tool_calls"],
            context_data=result.get("context_data"),
        )
    
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing your message: {str(e)}"
        )


@router.get("/session/{session_id}", response_model=SessionHistoryResponse)
async def get_session(session_id: str) -> SessionHistoryResponse:
    """
    Get conversation history for a session.
    
    Retrieve all messages from a previous conversation session.
    """
    try:
        messages = await get_session_history(session_id)
        return SessionHistoryResponse(
            session_id=session_id,
            messages=messages,
        )
    except Exception as e:
        logger.error(f"Error getting session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving session: {str(e)}"
        )


@router.get("/health")
async def health():
    """Health check for the chat route."""
    return {"status": "healthy", "route": "chat"}
