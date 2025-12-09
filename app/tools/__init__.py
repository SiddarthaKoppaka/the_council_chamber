"""
Tools package - LangChain tools for web search and domain-specific functions.
"""

from typing import Optional, List
from langchain_core.tools import BaseTool

from app.tools.web_search import web_search


def get_tools_for_topic(topic: Optional[str] = None) -> List[BaseTool]:
    """
    Get tools based on topic - lazy load expensive/domain-specific ones.
    
    Args:
        topic: Optional topic context. If contains car-related keywords,
               car-specific tools will be loaded.
               
    Returns:
        List of tools appropriate for the topic
    """
    # Always available: web search
    tools = [web_search]
    
    # Car-specific tools only when relevant
    if topic and any(kw in topic.lower() for kw in ["car", "vehicle", "auto", "truck", "suv"]):
        try:
            from app.tools.car_search import search_car_deals
            from app.tools.car_evaluator import evaluate_car_listing
            tools.extend([search_car_deals, evaluate_car_listing])
        except ImportError:
            pass  # Car tools not available
    
    return tools


def get_all_tools() -> List[BaseTool]:
    """Get all available tools (for backwards compatibility)."""
    from app.tools.web_search import search_car_reliability, search_car_reviews
    from app.tools.car_search import search_car_deals
    from app.tools.car_evaluator import evaluate_car_listing
    
    return [
        web_search,
        search_car_deals,
        search_car_reliability,
        search_car_reviews,
        evaluate_car_listing,
    ]


__all__ = [
    "web_search",
    "get_tools_for_topic",
    "get_all_tools",
]
