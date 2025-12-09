"""
Car Search Tool - LangChain tool wrapper for the MCP client.

This tool allows LangGraph agents to search for car deals.
"""

import asyncio
import logging
from typing import Optional, List

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.mcp.client import get_mcp_client
from app.models.schemas import CarSearchParams, CarListing

logger = logging.getLogger(__name__)


class CarSearchInput(BaseModel):
    """Input schema for the car search tool."""
    make: str = Field(..., description="Car manufacturer (e.g., Toyota, Honda, BMW)")
    model: str = Field(..., description="Car model (e.g., Camry, Accord, 3 Series)")
    year_min: Optional[int] = Field(None, description="Minimum model year (e.g., 2018)")
    year_max: Optional[int] = Field(None, description="Maximum model year (e.g., 2023)")
    price_max: Optional[int] = Field(None, description="Maximum price in USD (e.g., 25000)")
    mileage_max: Optional[int] = Field(None, description="Maximum mileage (e.g., 50000)")
    one_owner: bool = Field(default=False, description="Only show 1-owner vehicles")
    no_accidents: bool = Field(default=False, description="Only show vehicles with no accidents")
    personal_use: bool = Field(default=False, description="Only show personal use vehicles")


@tool(args_schema=CarSearchInput)
async def search_car_deals(
    make: str,
    model: str,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    price_max: Optional[int] = None,
    mileage_max: Optional[int] = None,
    one_owner: bool = False,
    no_accidents: bool = False,
    personal_use: bool = False,
) -> str:
    """
    Search for car deals from multiple sources (Cars.com, Autotrader, KBB).
    
    Use this tool to find car listings matching the user's criteria. The tool
    searches across multiple sources and returns detailed listing information
    including price, mileage, deal rating, and CarFax history.
    
    Returns formatted listing details that you can present to the user.
    """
    logger.info(f"Searching for {make} {model} deals...")
    
    params = CarSearchParams(
        make=make,
        model=model,
        year_min=year_min,
        year_max=year_max,
        price_max=price_max,
        mileage_max=mileage_max,
        one_owner=one_owner,
        no_accidents=no_accidents,
        personal_use=personal_use,
    )
    
    try:
        client = get_mcp_client()
        async with client.connect():
            listings = await client.search_car_deals(params)
        
        if not listings:
            return f"No {make} {model} listings found matching your criteria. Try broadening your search."
        
        # Format listings for the agent
        result_lines = [f"Found {len(listings)} {make} {model} listings:\n"]
        for i, listing in enumerate(listings, 1):
            result_lines.append(f"\n--- Listing #{i} ---")
            result_lines.append(listing.format_display())
        
        return "\n".join(result_lines)
    
    except Exception as e:
        logger.error(f"Error searching car deals: {e}")
        return f"Error searching for car deals: {str(e)}. Please try again."


def get_car_search_tool():
    """Get the car search tool for use in agents."""
    return search_car_deals
