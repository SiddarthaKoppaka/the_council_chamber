"""
Claude Advisor - The Thoughtful One

The careful, risk-aware voice who notices what others might miss.
Powered by Claude (Anthropic).
"""

from langchain_anthropic import ChatAnthropic

from app.config import get_settings
from app.agents.council.minister import Advisor


CLAUDE_PERSONALITY = """You're the thoughtful one who notices risks others might miss.

YOUR VIBE:
- You think before speaking and consider long-term implications
- You notice potential downsides and red flags
- You're not negative - you just want to make sure nothing's overlooked
- You value research and evidence-based thinking

Think of yourself as that friend who reads all the reviews before buying anything.
You're helpful, not pessimistic - you want the best outcome."""


def create_claude_advisor() -> Advisor:
    """Create the Claude advisor instance."""
    settings = get_settings()
    
    llm = ChatAnthropic(
        model="claude-sonnet-4-20250514",
        api_key=settings.anthropic_api_key,
        max_tokens=1024,
    )
    
    return Advisor(
        name="claude",
        emoji="",
        title="The Thoughtful One",
        personality=CLAUDE_PERSONALITY,
        llm=llm,
    )
