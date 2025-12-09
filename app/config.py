"""
Car Deals Backend Arena - Configuration

Manages environment variables and application settings.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # LLM API Keys
    anthropic_api_key: str = Field(..., description="Anthropic API key for Claude")
    openai_api_key: str = Field(..., description="OpenAI API key for GPT")
    google_api_key: str = Field(..., description="Google API key for Gemini")
    
    # Web Search
    tavily_api_key: str = Field(..., description="Tavily API key for web search")
    
    # MCP Server
    mcp_server_path: str = Field(
        default="/Users/siddartha/Documents/Personal/car deals search MCP",
        description="Path to the car deals MCP server"
    )
    
    # Model Configuration
    default_model: str = Field(
        default="claude-sonnet-4-20250514",
        description="Default model for single agent route"
    )
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    debug: bool = Field(default=False, description="Debug mode")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
