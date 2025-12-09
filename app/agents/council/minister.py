"""
Base Advisor - Abstract base class for all advisors in the council.

Each advisor is an LLM with a unique personality that can:
- Access shared memory (all user messages + all advisor responses)
- Do independent research via web search
- Provide opinions based on their character
"""

import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from langchain_core.language_models.chat_models import BaseChatModel

from app.tools.web_search import web_search

logger = logging.getLogger(__name__)


@dataclass
class AdvisorContext:
    """Context provided to each advisor for generating a response."""
    
    # Shared across all advisors
    user_message: str                    # Current user message
    chat_history: List[BaseMessage]      # Full shared chat history
    context_data: Optional[Dict[str, Any]]  # Domain-specific context
    
    # Session info
    topic: Optional[str]                 # Session topic
    
    # Advisor-specific
    advisor_name: str                    # This advisor's name


@dataclass
class AdvisorResponse:
    """Response from an advisor."""
    
    advisor_name: str
    emoji: str
    content: str
    research_performed: List[str]  # What research tools were used


class Advisor:
    """
    Base class for Council Advisors.
    
    Each advisor has:
    - A unique name and personality
    - Access to an LLM (Claude, GPT, or Gemini)
    - Ability to do independent web research
    - The same shared memory as other advisors
    """
    
    def __init__(
        self,
        name: str,
        emoji: str,
        title: str,
        personality: str,
        llm: BaseChatModel,
    ):
        """
        Initialize an advisor.
        
        Args:
            name: Short name (e.g., "claude", "gpt", "gemini")
            emoji: Emoji for this advisor (e.g., "🎭")
            title: Full title (e.g., "The Thoughtful One")
            personality: Detailed personality description
            llm: The LangChain chat model to use
        """
        self.name = name
        self.emoji = emoji
        self.title = title
        self.personality = personality
        self.llm = llm
        
        # Bind web search tool for independent research
        self.llm_with_tools = llm.bind_tools([web_search])
    
    def build_system_prompt(self, topic: Optional[str] = None) -> str:
        """Build the system prompt for this advisor."""
        topic_ctx = f" about {topic}" if topic else ""
        
        return f"""You are {self.title}, part of an AI advisory group{topic_ctx}.

{self.personality}

HOW TO RESPOND:
- Match the user's energy - be casual if they're casual, detailed if they want depth
- You're a helpful friend, not a formal advisor
- Share your perspective naturally
- Keep responses focused (2-4 paragraphs unless more detail is needed)
- Start by identifying yourself as {self.title}

TOOLS:
- web_search: Find current information when you need facts or data

Remember: You're one of three voices giving advice. Be distinctive and add unique value."""
    
    async def generate_response(self, context: AdvisorContext) -> AdvisorResponse:
        """
        Generate a response to the user's message.
        
        Args:
            context: The context including shared memory and topic
            
        Returns:
            AdvisorResponse with the advisor's perspective
        """
        logger.info(f"Advisor {self.name} generating response...")
        
        # Build messages for this advisor
        messages = [
            SystemMessage(content=self.build_system_prompt(context.topic)),
        ]
        
        # Add relevant chat history (summarized if too long)
        history_messages = self._prepare_history(context.chat_history)
        messages.extend(history_messages)
        
        # Add context about domain-specific data if any
        if context.context_data:
            context_summary = self._summarize_context(context.context_data)
            messages.append(SystemMessage(content=f"CONTEXT:\n{context_summary}"))
        
        # Add the current user message
        messages.append(HumanMessage(content=context.user_message))
        
        # Generate response (may include tool calls for research)
        research_performed = []
        response_content = ""
        
        try:
            # First call - might include tool calls
            response = await self.llm_with_tools.ainvoke(messages)
            
            # Handle tool calls for independent research
            if hasattr(response, "tool_calls") and response.tool_calls:
                for tool_call in response.tool_calls:
                    research_performed.append(tool_call["name"])
                    logger.info(f"Advisor {self.name} researching: {tool_call['name']}")
                    
                    # Execute the research
                    if tool_call["name"] == "web_search":
                        result = await web_search.ainvoke(tool_call["args"])
                    else:
                        result = "Tool not found"
                    
                    # Add research to context and get final response
                    messages.append(response)
                    messages.append(HumanMessage(
                        content=f"[Research result]: {result[:1500]}..."
                    ))
                
                # Get final response after research
                final_response = await self.llm.ainvoke(messages)
                response_content = final_response.content
            else:
                response_content = response.content
                
        except Exception as e:
            logger.error(f"Advisor {self.name} error: {e}")
            response_content = f"[{self.title}] I'm having trouble right now. Let me defer to my colleagues."
        
        return AdvisorResponse(
            advisor_name=self.name,
            emoji=self.emoji,
            content=response_content,
            research_performed=research_performed,
        )
    
    def _prepare_history(self, history: List[BaseMessage], max_messages: int = 10) -> List[BaseMessage]:
        """Prepare chat history, keeping only recent relevant messages."""
        if len(history) <= max_messages:
            return history
        return history[-max_messages:]
    
    def _summarize_context(self, context_data: Dict[str, Any]) -> str:
        """Create a summary of context data."""
        if not context_data:
            return "No additional context."
        
        # Format context data as readable text
        lines = []
        for key, value in context_data.items():
            if isinstance(value, list):
                lines.append(f"{key}: {len(value)} items")
            else:
                lines.append(f"{key}: {value}")
        return "\n".join(lines)
    
    def __repr__(self) -> str:
        return f"Advisor({self.name}, {self.emoji} {self.title})"
