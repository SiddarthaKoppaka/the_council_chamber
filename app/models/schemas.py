"""
Pydantic models and schemas for the AI Council.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Dict, Any
from datetime import datetime
from enum import Enum


# ============================================================================
# Chat Models
# ============================================================================

class ChatMessage(BaseModel):
    """A single chat message."""
    role: Literal["user", "assistant", "system"] = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.now)


class ChatRequest(BaseModel):
    """Request for the /chat endpoint."""
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(None, description="Session ID for conversation history")
    topic: Optional[str] = Field(None, description="Topic context for the conversation")


class ChatResponse(BaseModel):
    """Response from the /chat endpoint."""
    response: str = Field(..., description="Assistant response")
    session_id: str = Field(..., description="Session ID for continuing conversation")
    topic: Optional[str] = Field(None, description="Active topic for this session")
    tool_calls: List[str] = Field(default_factory=list, description="Tools that were called")
    context_data: Optional[Dict[str, Any]] = Field(None, description="Domain-specific context data")


# ============================================================================
# Arena Models (Council of Advisors)
# ============================================================================

class AdvisorName(str, Enum):
    """Available advisors in the council."""
    CLAUDE = "claude"
    GPT = "gpt"
    GEMINI = "gemini"


class AdvisorResponse(BaseModel):
    """Response from a single advisor."""
    advisor: AdvisorName = Field(..., description="Which advisor gave this response")
    emoji: str = Field(..., description="Advisor's emoji identifier")
    content: str = Field(..., description="Advisor's response content")
    research_performed: List[str] = Field(default_factory=list, description="Tools used for research")


class ArenaRequest(BaseModel):
    """Request for the /arena endpoint."""
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(None, description="Session ID for conversation history")
    topic: Optional[str] = Field(None, description="Topic context for the conversation")
    ask_advisors: Optional[List[AdvisorName]] = Field(
        default=None,
        description="Specific advisors to ask (default: all)"
    )


class ArenaResponse(BaseModel):
    """Response from the /arena endpoint."""
    session_id: str = Field(..., description="Session ID for continuing conversation")
    topic: Optional[str] = Field(None, description="Active topic for this session")
    responses: Dict[str, AdvisorResponse] = Field(
        default_factory=dict,
        description="Responses from each advisor"
    )
    context_data: Optional[Dict[str, Any]] = Field(None, description="Domain-specific context data")


# ============================================================================
# Session Models
# ============================================================================

class SessionInfo(BaseModel):
    """Information about a session."""
    id: str = Field(..., description="Session ID")
    topic: Optional[str] = Field(None, description="Session topic")
    mode: str = Field(..., description="Session mode: chat or arena")
    created_at: datetime = Field(..., description="When the session was created")
    message_count: int = Field(default=0, description="Number of messages in the session")


class SessionListResponse(BaseModel):
    """Response for listing sessions."""
    sessions: List[SessionInfo] = Field(default_factory=list)


# ============================================================================
# Legacy Car Models (for optional car module)
# ============================================================================

class CarFaxInfo(BaseModel):
    """CarFax-style vehicle history information."""
    one_owner: bool = Field(default=False, description="Single owner history")
    no_accidents: bool = Field(default=False, description="No accidents reported")
    personal_use: bool = Field(default=False, description="Personal use only")


class CarListing(BaseModel):
    """A car listing from the MCP server."""
    title: str = Field(..., description="Listing title (year make model trim)")
    price: Optional[int] = Field(None, description="Listed price in USD")
    mileage: Optional[int] = Field(None, description="Odometer reading in miles")
    deal_rating: Optional[str] = Field(None, description="Deal quality rating")
    carfax: Optional[CarFaxInfo] = Field(None, description="CarFax information")
    dealer_name: Optional[str] = Field(None, description="Dealer or seller name")
    source: str = Field(..., description="Listing source (cars.com, autotrader, kbb)")
    url: str = Field(..., description="Direct link to listing")
    
    def format_display(self) -> str:
        """Format listing for display."""
        lines = [f"🚗 {self.title}"]
        if self.price:
            lines.append(f"   💰 Price: ${self.price:,}")
        if self.mileage:
            lines.append(f"   📏 Mileage: {self.mileage:,} mi")
        if self.deal_rating:
            lines.append(f"   ⭐ Deal Rating: {self.deal_rating}")
        if self.carfax:
            carfax_items = []
            if self.carfax.one_owner:
                carfax_items.append("1-Owner")
            if self.carfax.no_accidents:
                carfax_items.append("No Accidents")
            if self.carfax.personal_use:
                carfax_items.append("Personal Use")
            if carfax_items:
                lines.append(f"   🏆 CarFax: {' | '.join(carfax_items)}")
        if self.dealer_name:
            lines.append(f"   🏪 Dealer: {self.dealer_name}")
        lines.append(f"   🌐 Source: {self.source}")
        lines.append(f"   🔗 {self.url}")
        return "\n".join(lines)


class CarSearchParams(BaseModel):
    """Parameters for searching car deals."""
    make: str = Field(..., description="Car manufacturer (e.g., Toyota)")
    model: str = Field(..., description="Car model (e.g., Camry)")
    zip_code: Optional[str] = Field(default="90210", description="ZIP code for local search")
    year_min: Optional[int] = Field(None, description="Minimum model year")
    year_max: Optional[int] = Field(None, description="Maximum model year")
    price_max: Optional[int] = Field(None, description="Maximum price in USD")
    mileage_max: Optional[int] = Field(None, description="Maximum mileage")
    max_results: Optional[int] = Field(default=10, description="Max results per source")
    sources: Optional[List[str]] = Field(
        default=None, 
        description="Sources to query: cars.com, autotrader, kbb"
    )
    one_owner: bool = Field(default=False, description="CarFax: 1-owner only")
    no_accidents: bool = Field(default=False, description="CarFax: no accidents")
    personal_use: bool = Field(default=False, description="CarFax: personal use only")
