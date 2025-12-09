"""
MCP Client for connecting to the Car Deals MCP Server.

This module provides a client to communicate with the car-deals MCP server
via stdio, allowing the LangGraph agents to search for car deals.
"""

import asyncio
import json
import logging
from typing import Optional, List
from pathlib import Path
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.config import get_settings
from app.models.schemas import CarListing, CarFaxInfo, CarSearchParams

logger = logging.getLogger(__name__)


class CarDealsMCPClient:
    """
    Client for the Car Deals MCP Server.
    
    Connects to the MCP server via stdio and provides methods to search for car deals.
    """
    
    def __init__(self, server_path: Optional[str] = None):
        """
        Initialize the MCP client.
        
        Args:
            server_path: Path to the MCP server directory. If not provided,
                        uses the path from settings.
        """
        settings = get_settings()
        self.server_path = Path(server_path or settings.mcp_server_path)
        self.server_script = self.server_path / "src" / "server.js"
        self._session: Optional[ClientSession] = None
        self._read_stream = None
        self._write_stream = None
    
    @asynccontextmanager
    async def connect(self):
        """
        Connect to the MCP server.
        
        Usage:
            async with client.connect():
                results = await client.search_car_deals(...)
        """
        Connect to the MCP server.
        
        Usage:
            async with client.connect():
                results = await client.search_car_deals(...)
        """
        server_params = StdioServerParameters(
            command="node",
            args=[str(self.server_script)],
            cwd=str(self.server_path),
        )
        
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                self._session = session
                try:
                    yield self
                finally:
                    self._session = None
    
    async def search_car_deals(self, params: CarSearchParams) -> List[CarListing]:
        """
        Search for car deals using the MCP server.
        
        Args:
            params: Search parameters
            
        Returns:
            List of car listings matching the criteria
        """
        if not self._session:
            raise RuntimeError("Not connected to MCP server. Use 'async with client.connect():'")
        
        # Build the arguments dict for the MCP tool
        arguments = {
            "make": params.make,
            "model": params.model,
        }
        
        # Add optional parameters
        if params.zip_code:
            arguments["zip"] = params.zip_code
        if params.year_min:
            arguments["yearMin"] = params.year_min
        if params.year_max:
            arguments["yearMax"] = params.year_max
        if params.price_max:
            arguments["priceMax"] = params.price_max
        if params.mileage_max:
            arguments["mileageMax"] = params.mileage_max
        if params.max_results:
            arguments["maxResults"] = params.max_results
        if params.sources:
            arguments["sources"] = params.sources
        if params.one_owner:
            arguments["oneOwner"] = params.one_owner
        if params.no_accidents:
            arguments["noAccidents"] = params.no_accidents
        if params.personal_use:
            arguments["personalUse"] = params.personal_use
        
        logger.info(f"Calling MCP search_car_deals with: {arguments}")
        
        # Call the MCP tool
        result = await self._session.call_tool("search_car_deals", arguments=arguments)
        
        # Parse the result
        listings = self._parse_listings(result)
        logger.info(f"Found {len(listings)} listings")
        
        return listings
    
    def _parse_listings(self, result) -> List[CarListing]:
        """
        Parse MCP result into CarListing objects.
        
        The MCP server returns JSON with listings array.
        """
        listings = []
        
        # The result content is a list of content blocks
        for content in result.content:
            if content.type == "text":
                try:
                    # Try to parse as JSON
                    data = json.loads(content.text)
                    
                    if "listings" in data:
                        for item in data["listings"]:
                            listing = self._parse_json_listing(item)
                            if listing:
                                listings.append(listing)
                        logger.debug(f"Parsed {len(listings)} listings from JSON")
                    else:
                        # Fallback to text parsing if no listings key
                        logger.debug("No 'listings' key found, trying text parse")
                        parsed = self._parse_listing_text(content.text)
                        listings.extend(parsed)
                        
                except json.JSONDecodeError:
                    # Not JSON, try text parsing
                    logger.debug("Not JSON, trying text parse")
                    parsed = self._parse_listing_text(content.text)
                    listings.extend(parsed)
        
        return listings
    
    def _parse_json_listing(self, item: dict) -> Optional[CarListing]:
        """Parse a single listing from JSON format."""
        try:
            # Parse price (remove $ and commas)
            price = None
            if item.get("price"):
                price_str = str(item["price"]).replace("$", "").replace(",", "")
                try:
                    price = int(float(price_str))
                except (ValueError, TypeError):
                    pass
            
            # Parse mileage (remove commas and 'mi.')
            mileage = None
            if item.get("mileage"):
                mileage_str = str(item["mileage"]).replace(",", "").replace(" mi.", "").replace(" mi", "")
                try:
                    mileage = int(float(mileage_str))
                except (ValueError, TypeError):
                    pass
            
            # Build CarFax info
            carfax = CarFaxInfo(
                one_owner=item.get("isOneOwner", False),
                no_accidents=item.get("noAccidents", False),
                personal_use=item.get("personalUse", False),
            )
            
            return CarListing(
                title=item.get("title", "Unknown"),
                price=price,
                mileage=mileage,
                deal_rating=item.get("dealRating"),
                carfax=carfax,
                dealer_name=item.get("dealerName"),
                source=item.get("source", "unknown"),
                url=item.get("url", "#"),
            )
        except Exception as e:
            logger.error(f"Error parsing listing: {e}")
            return None
    
    def _parse_listing_text(self, text: str) -> List[CarListing]:
        """
        Parse the formatted listing text from the MCP server.
        
        Example format:
        🚗 2021 Toyota Camry XSE
           💰 Price: $23,491
           📏 Mileage: 52,649 mi
           ⭐ Deal Rating: Good Deal
           🏆 CarFax: 1-Owner | No Accidents | Personal Use
           🏪 Dealer: Valencia BMW
           🌐 Source: Cars.com
           🔗 https://www.cars.com/vehicledetail/...
        """
        listings = []
        current_listing = {}
        
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('🚗'):
                # Start of a new listing
                if current_listing:
                    listings.append(self._create_listing(current_listing))
                current_listing = {'title': line.replace('🚗', '').strip()}
            
            elif line.startswith('💰'):
                # Price
                price_str = line.replace('💰 Price:', '').strip()
                price_str = price_str.replace('$', '').replace(',', '')
                try:
                    current_listing['price'] = int(float(price_str))
                except ValueError:
                    current_listing['price'] = None
            
            elif line.startswith('📏'):
                # Mileage
                mileage_str = line.replace('📏 Mileage:', '').strip()
                mileage_str = mileage_str.replace(',', '').replace(' mi', '')
                try:
                    current_listing['mileage'] = int(float(mileage_str))
                except ValueError:
                    current_listing['mileage'] = None
            
            elif line.startswith('⭐'):
                # Deal rating
                current_listing['deal_rating'] = line.replace('⭐ Deal Rating:', '').strip()
            
            elif line.startswith('🏆'):
                # CarFax info
                carfax_str = line.replace('🏆 CarFax:', '').strip()
                current_listing['carfax'] = {
                    'one_owner': '1-Owner' in carfax_str,
                    'no_accidents': 'No Accidents' in carfax_str,
                    'personal_use': 'Personal Use' in carfax_str,
                }
            
            elif line.startswith('🏪'):
                # Dealer
                current_listing['dealer_name'] = line.replace('🏪 Dealer:', '').strip()
            
            elif line.startswith('🌐'):
                # Source
                current_listing['source'] = line.replace('🌐 Source:', '').strip()
            
            elif line.startswith('🔗'):
                # URL
                current_listing['url'] = line.replace('🔗', '').strip()
        
        # Don't forget the last listing
        if current_listing:
            listings.append(self._create_listing(current_listing))
        
        return listings
    
    def _create_listing(self, data: dict) -> CarListing:
        """Create a CarListing object from parsed data."""
        carfax_data = data.get('carfax')
        carfax = CarFaxInfo(**carfax_data) if carfax_data else None
        
        return CarListing(
            title=data.get('title', 'Unknown'),
            price=data.get('price'),
            mileage=data.get('mileage'),
            deal_rating=data.get('deal_rating'),
            carfax=carfax,
            dealer_name=data.get('dealer_name'),
            source=data.get('source', 'unknown'),
            url=data.get('url', '#'),
        )
    
    async def list_available_tools(self) -> List[str]:
        """List available tools from the MCP server."""
        if not self._session:
            raise RuntimeError("Not connected to MCP server")
        
        tools = await self._session.list_tools()
        return [tool.name for tool in tools.tools]


# Singleton instance for reuse
_mcp_client: Optional[CarDealsMCPClient] = None


def get_mcp_client() -> CarDealsMCPClient:
    """Get or create the MCP client singleton."""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = CarDealsMCPClient()
    return _mcp_client
