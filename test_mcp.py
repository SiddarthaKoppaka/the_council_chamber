"""
Quick test script to debug MCP server response format.
Run with: python test_mcp.py
"""
import asyncio
from app.mcp.client import CarDealsMCPClient
from app.models.schemas import CarSearchParams

async def test_mcp():
    client = CarDealsMCPClient()
    
    params = CarSearchParams(
        make="Honda",
        model="Accord",
        price_max=20000,
    )
    
    print("Connecting to MCP server...")
    async with client.connect():
        print("Connected! Calling search_car_deals...")
        
        # Get raw result for debugging
        arguments = {
            "make": params.make,
            "model": params.model,
            "priceMax": params.price_max,
        }
        
        result = await client._session.call_tool("search_car_deals", arguments=arguments)
        
        print("\n" + "="*80)
        print("RAW MCP RESPONSE:")
        print("="*80)
        
        for i, content in enumerate(result.content):
            print(f"\nContent block {i}:")
            print(f"  Type: {content.type}")
            if content.type == "text":
                print(f"  Text:\n{content.text}")
        
        print("\n" + "="*80)
        print("PARSED RESULT:")
        print("="*80)
        
        listings = client._parse_listings(result)
        print(f"Found {len(listings)} listings")
        for listing in listings:
            print(listing.format_display())
            print()

if __name__ == "__main__":
    asyncio.run(test_mcp())
