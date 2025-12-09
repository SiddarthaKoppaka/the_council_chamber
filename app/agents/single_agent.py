"""
Single Agent - LangGraph agent for the /chat route.

This is a conversational AI assistant that can discuss any topic.
It uses Claude and has access to web search and topic-specific tools.
Session memory is persisted to SQLite database.
"""

import logging
import uuid
from typing import Optional, Dict, Any, List
from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
import aiosqlite

from app.config import get_settings
from app.models.state import SingleAgentState
from app.tools import get_tools_for_topic

logger = logging.getLogger(__name__)


def get_system_prompt(topic: Optional[str] = None) -> str:
    """Generate a system prompt based on the topic."""
    base = """You are a helpful, knowledgeable AI assistant.

Your capabilities:
- Answer questions on any topic
- Research current information using web search
- Provide thoughtful, well-reasoned responses
- Adapt your communication style to match the user

Guidelines:
- Be conversational and friendly
- Use web search when you need current or factual information
- Ask clarifying questions when the user's needs aren't clear
- Provide actionable advice, not just information"""

    if topic:
        return f"""{base}

The user wants to discuss: **{topic}**

Focus your responses on this topic while remaining helpful with related questions."""
    
    return base


# Database path for session storage
DB_PATH = Path(__file__).parent.parent.parent / "data" / "sessions.db"


def get_db_path() -> str:
    """Get the database path, creating directory if needed."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return str(DB_PATH)


# Global connection and checkpointer
_db_connection = None
_checkpointer = None
_agents: Dict[str, Any] = {}  # Cache agents by topic


async def init_checkpointer():
    """Initialize the SQLite checkpointer with a persistent connection."""
    global _db_connection, _checkpointer
    
    if _checkpointer is None:
        db_path = get_db_path()
        logger.info(f"Initializing SQLite database for sessions: {db_path}")
        
        # Create a persistent connection
        _db_connection = await aiosqlite.connect(db_path)
        _checkpointer = AsyncSqliteSaver(_db_connection)
        
        # Setup tables
        await _checkpointer.setup()
    
    return _checkpointer


async def create_single_agent(topic: Optional[str] = None):
    """
    Create the LangGraph single agent with SQLite persistence.
    
    Args:
        topic: Optional topic to configure the agent for
        
    Returns:
        Compiled LangGraph workflow with SQLite checkpointer
    """
    settings = get_settings()
    
    # Initialize the LLM
    llm = ChatAnthropic(
        model=settings.default_model,
        api_key=settings.anthropic_api_key,
        max_tokens=4096,
    )
    
    # Get tools based on topic (lazy loading for car tools)
    tools = get_tools_for_topic(topic)
    llm_with_tools = llm.bind_tools(tools)
    
    # Get the system prompt for this topic
    system_prompt = get_system_prompt(topic)
    
    # Define the agent node
    async def agent_node(state: SingleAgentState) -> Dict[str, Any]:
        """Process messages and generate response."""
        messages = list(state["messages"])
        
        # Add system message at the start if not present
        if not messages or not isinstance(messages[0], SystemMessage):
            messages.insert(0, SystemMessage(content=system_prompt))
        
        # Call the LLM
        response = await llm_with_tools.ainvoke(messages)
        
        return {"messages": [response]}
    
    # Create tool node
    tool_node = ToolNode(tools)
    
    # Define the routing function
    def should_continue(state: SingleAgentState) -> str:
        """Determine if we should continue to tools or end."""
        messages = state["messages"]
        last_message = messages[-1]
        
        # If the LLM made tool calls, route to tools
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        
        # Otherwise, end the conversation turn
        return END
    
    # Build the graph
    workflow = StateGraph(SingleAgentState)
    
    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add conditional edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            END: END,
        }
    )
    
    # Tools always go back to agent
    workflow.add_edge("tools", "agent")
    
    # Get the checkpointer
    checkpointer = await init_checkpointer()
    
    # Compile the graph
    app = workflow.compile(checkpointer=checkpointer)
    
    return app


async def get_single_agent(topic: Optional[str] = None):
    """Get or create the single agent instance for a topic."""
    global _agents
    
    # Use topic as cache key (None for general)
    cache_key = topic or "__general__"
    
    if cache_key not in _agents:
        _agents[cache_key] = await create_single_agent(topic)
    
    return _agents[cache_key]


async def chat_with_agent(
    message: str,
    session_id: Optional[str] = None,
    topic: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Send a message to the single agent and get a response.
    
    Args:
        message: User message
        session_id: Optional session ID for conversation continuity
        topic: Optional topic context for the conversation
        
    Returns:
        Dict with response, session_id, topic, tool_calls, and context_data
    """
    agent = await get_single_agent(topic)
    
    # Generate session ID if not provided
    if not session_id:
        session_id = str(uuid.uuid4())
    
    # Configure the thread for this session
    config = {"configurable": {"thread_id": session_id}}
    
    # Create the input state
    input_state = {
        "messages": [HumanMessage(content=message)],
        "topic": topic,
        "context_data": None,
        "session_id": session_id,
    }
    
    # Run the agent
    logger.info(f"Processing message for session {session_id} (topic: {topic})")
    result = await agent.ainvoke(input_state, config=config)
    
    # Extract the final response
    messages = result["messages"]
    final_message = messages[-1]
    
    # Collect tool calls made during this turn
    tool_calls = []
    for msg in messages:
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls.append(tc["name"])
    
    return {
        "response": final_message.content,
        "session_id": session_id,
        "topic": topic,
        "tool_calls": list(set(tool_calls)),  # Dedupe
        "context_data": result.get("context_data"),
    }


async def get_session_history(session_id: str) -> list:
    """
    Get the conversation history for a session.
    
    Args:
        session_id: The session ID
        
    Returns:
        List of messages in the session
    """
    agent = await get_single_agent()
    config = {"configurable": {"thread_id": session_id}}
    
    try:
        state = await agent.aget_state(config)
        if state and state.values:
            return [
                {"role": msg.type, "content": msg.content}
                for msg in state.values.get("messages", [])
            ]
    except Exception as e:
        logger.error(f"Error getting session history: {e}")
    
    return []
