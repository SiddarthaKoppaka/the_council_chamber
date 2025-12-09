"""
Car Evaluator Tool - AI-powered car listing analysis.

This tool provides structured analysis of car listings to help users
make informed decisions.
"""

import logging
from typing import Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class CarEvaluationInput(BaseModel):
    """Input for car evaluation."""
    listing_info: str = Field(
        ...,
        description="The car listing details to evaluate (title, price, mileage, CarFax info, etc.)"
    )
    user_priorities: Optional[str] = Field(
        None,
        description="What the user cares about most (e.g., 'reliability', 'value', 'low mileage')"
    )


@tool(args_schema=CarEvaluationInput)
async def evaluate_car_listing(
    listing_info: str,
    user_priorities: Optional[str] = None
) -> str:
    """
    Evaluate a specific car listing and provide analysis.
    
    Use this tool after showing listings to the user, when they want a deeper
    analysis of a specific car. This tool helps structure your thinking about:
    
    - Value assessment (is the price fair?)
    - Mileage analysis (high/low for the year?)
    - CarFax interpretation (what do the flags mean?)
    - Potential concerns and red flags
    - Questions to ask the dealer
    
    Provide the listing details and optionally the user's priorities for
    a tailored evaluation.
    """
    # This tool is mainly a prompt helper - the LLM will do the actual analysis
    # We structure it to guide the agent's thinking
    
    evaluation_framework = f"""
EVALUATE THIS LISTING:
{listing_info}

USER PRIORITIES: {user_priorities or 'Not specified'}

ANALYSIS FRAMEWORK:
1. **Price Analysis**
   - Compare to market value
   - Factor in mileage, condition, CarFax history
   - Identify if this is a good deal, fair deal, or overpriced

2. **Mileage Assessment**
   - Calculate miles per year (assume current year is 2024)
   - Compare to average (12,000-15,000 miles/year)
   - Consider highway vs. city implications

3. **CarFax Interpretation**
   - One-owner: Generally positive, but verify transfer history
   - No accidents: Excellent, but ask about minor incidents
   - Personal use: Better than rental/fleet typically

4. **Red Flags to Check**
   - Price significantly below market
   - High mileage for the year
   - Missing CarFax information
   - Dealer vs. private seller implications

5. **Questions for the Dealer**
   - Service history records
   - Reason for trade-in
   - Warranty remaining or available
   - Pre-purchase inspection allowed?

6. **Recommendation**
   - Overall rating (1-10)
   - Buy/Consider/Pass recommendation
   - Key factors in decision

Provide a helpful, conversational analysis using this framework.
"""
    
    return evaluation_framework


def get_evaluation_tools():
    """Get car evaluation tools for use in agents."""
    return [evaluate_car_listing]
