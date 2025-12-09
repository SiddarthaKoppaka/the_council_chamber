"""
The Council Chamber - Main FastAPI Application

A FastAPI + LangGraph application for AI-powered conversations
through two modes: single AI assistant and multi-advisor council.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes import chat_router, arena_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting The Council Chamber...")
    settings = get_settings()
    logger.info(f"Default Model: {settings.default_model}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down The Council Chamber...")


# Create FastAPI app
app = FastAPI(
    title="The Council Chamber",
    description="""
**The Council Chamber**

A general-purpose AI assistant with single chatbot and multi-advisor council modes.

## Routes

### `/chat` - Single Agent Chatbot
Chat with a Claude-powered AI assistant that can:
- Discuss any topic you choose
- Research current information using web search
- Adapt to your conversation style

### `/arena` - Council of Advisors
Get independent perspectives from multiple AI models:
- **Claude** - The Thoughtful One
- **GPT** - The Analytical One
- **Gemini** - The Practical One

Each advisor analyzes independently, giving you diverse perspectives.
    """,
    version="0.2.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router)
app.include_router(arena_router)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "The Council Chamber",
        "version": "0.2.0",
        "description": "AI-powered conversations with single chatbot and multi-advisor council modes",
        "routes": {
            "/chat": "Single agent chatbot",
            "/arena": "Council of Advisors (Claude, GPT, Gemini)",
        },
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "the-council-chamber",
    }


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
