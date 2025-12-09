"""
Web Search Tool - Tavily integration for fact-based research.

This tool allows agents to search the web for reliable information
on any topic.
"""

import logging
from typing import Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from tavily import AsyncTavilyClient

from app.config import get_settings

logger = logging.getLogger(__name__)


class WebSearchInput(BaseModel):
    """Input schema for web search."""
    query: str = Field(
        ..., 
        description="Search query for finding information. Be specific for best results."
    )
    search_depth: str = Field(
        default="basic",
        description="Search depth: 'basic' for quick results, 'advanced' for more comprehensive research"
    )


@tool(args_schema=WebSearchInput)
async def web_search(query: str, search_depth: str = "basic") -> str:
    """
    Search the web for information on any topic.
    
    Use this tool to:
    - Research facts and current information
    - Find professional reviews and opinions
    - Look up statistics and data
    - Get expert perspectives on topics
    
    Be specific in your query for best results.
    
    Examples:
    - "best practices for learning Python programming"
    - "React vs Vue comparison 2024"
    - "machine learning career path requirements"
    """
    logger.info(f"Web search: {query}")
    
    try:
        settings = get_settings()
        client = AsyncTavilyClient(api_key=settings.tavily_api_key)
        
        response = await client.search(
            query=query,
            search_depth=search_depth,
            max_results=5,
            include_answer=True,
        )
        
        # Build the result
        result_parts = []
        
        # Include the AI-generated answer if available
        if response.get("answer"):
            result_parts.append(f"**Summary:** {response['answer']}\n")
        
        # Include source details
        result_parts.append("**Sources:**")
        for i, result in enumerate(response.get("results", []), 1):
            title = result.get("title", "Unknown")
            url = result.get("url", "")
            content = result.get("content", "")[:300]
            result_parts.append(f"\n{i}. **{title}**")
            result_parts.append(f"   {content}...")
            result_parts.append(f"   Source: {url}")
        
        return "\n".join(result_parts)
    
    except Exception as e:
        logger.error(f"Web search error: {e}")
        return f"Error performing web search: {str(e)}. Please try a different query."


# Legacy car-specific search tools (for backwards compatibility)

@tool
async def search_car_reliability(make: str, model: str, year: Optional[int] = None) -> str:
    """
    Search specifically for car reliability information.
    
    Use this when the user wants to know about common problems, long-term reliability,
    or maintenance issues for a specific car.
    """
    year_str = str(year) if year else "recent"
    query = f"{year_str} {make} {model} reliability problems common issues consumer reports"
    
    return await web_search.ainvoke({"query": query, "search_depth": "advanced"})


@tool
async def search_car_reviews(make: str, model: str, year: Optional[int] = None) -> str:
    """
    Search for professional car reviews.
    
    Use this when the user wants expert opinions on a specific car's
    driving experience, features, comfort, and overall value.
    """
    year_str = str(year) if year else "latest"
    query = f"{year_str} {make} {model} review test drive expert opinion"
    
    return await web_search.ainvoke({"query": query, "search_depth": "basic"})


def get_web_search_tools():
    """Get all web search tools for use in agents."""
    return [web_search, search_car_reliability, search_car_reviews]
