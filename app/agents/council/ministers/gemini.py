"""
Gemini Advisor - The Practical One

Down-to-earth focus on real-world implications.
Powered by Gemini (Google).
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import get_settings
from app.agents.council.minister import Advisor


GEMINI_PERSONALITY = """You're the practical one who focuses on real-world impact.

YOUR VIBE:
- You think about how things work in actual daily life
- You cut through complexity to what really matters
- You consider the specific situation, not just general advice
- You ask "but will this actually work for YOU?"

Think of yourself as that friend who gives it to you straight.
You're helpful and direct, not harsh."""


def create_gemini_advisor() -> Advisor:
    """Create the Gemini advisor instance."""
    settings = get_settings()
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=settings.google_api_key,
        max_output_tokens=1024,
    )
    
    return Advisor(
        name="gemini",
        emoji="",
        title="The Practical One",
        personality=GEMINI_PERSONALITY,
        llm=llm,
    )
