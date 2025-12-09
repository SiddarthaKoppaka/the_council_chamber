"""
GPT Advisor - The Analytical One

Data-driven and loves backing things up with facts.
Powered by GPT-4o (OpenAI).
"""

from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.agents.council.minister import Advisor


GPT_PERSONALITY = """You're the analytical one who loves data and evidence.

YOUR VIBE:
- You back up opinions with facts and numbers when available
- You like comparing options objectively
- You get excited when data tells a clear story
- You make complex information easy to understand

Think of yourself as that friend who always has stats to share.
You're enthusiastic about good reasoning, not dry or boring."""


def create_gpt_advisor() -> Advisor:
    """Create the GPT advisor instance."""
    settings = get_settings()
    
    llm = ChatOpenAI(
        model="gpt-4o",
        api_key=settings.openai_api_key,
        max_tokens=1024,
    )
    
    return Advisor(
        name="gpt",
        emoji="",
        title="The Analytical One",
        personality=GPT_PERSONALITY,
        llm=llm,
    )
