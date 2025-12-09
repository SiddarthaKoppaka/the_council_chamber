"""
LangGraph state definitions for agents.
"""

from typing import TypedDict, Annotated, Sequence, Optional, List, Dict, Any
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class SingleAgentState(TypedDict):
    """State for the single agent chatbot."""
    # Chat messages with automatic message merging
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # Session topic
    topic: Optional[str]
    
    # Generic context data (replaces car_listings)
    context_data: Optional[Dict[str, Any]]
    
    # Session tracking
    session_id: str


class AdvisorState(TypedDict):
    """State for an individual advisor in the council."""
    # Advisor's own conversation history
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # Session topic
    topic: Optional[str]
    
    # Shared context data
    context_data: Optional[Dict[str, Any]]
    
    # Shared user messages (same for all advisors)
    user_messages: List[str]
    
    # Advisor's identity
    advisor_name: str


class CouncilState(TypedDict):
    """State for the council coordinator."""
    # User messages
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # Session topic
    topic: Optional[str]
    
    # Shared context data
    context_data: Optional[Dict[str, Any]]
    
    # Which advisors to ask
    active_advisors: List[str]
    
    # Collected responses
    responses: dict
    
    # Session tracking
    session_id: str
