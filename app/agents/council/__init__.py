"""
Council package - Multi-advisor council for group discussions.
"""

from app.agents.council.coordinator import CouncilCoordinator, get_coordinator
from app.agents.council.minister import Advisor, AdvisorContext, AdvisorResponse

__all__ = [
    "CouncilCoordinator",
    "get_coordinator",
    "Advisor",
    "AdvisorContext",
    "AdvisorResponse",
]
