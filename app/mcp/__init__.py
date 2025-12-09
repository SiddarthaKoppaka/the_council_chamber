"""
MCP package - Client for connecting to the Car Deals MCP Server.
"""

from app.mcp.client import CarDealsMCPClient, get_mcp_client

__all__ = ["CarDealsMCPClient", "get_mcp_client"]
