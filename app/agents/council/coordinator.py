"""
Council Coordinator - Manages the group chat of advisors.

The coordinator:
1. Maintains shared memory (user messages + all advisor responses)
2. Dispatches messages to all advisors in parallel
3. Collects and formats responses
"""

import asyncio
import logging
import uuid
import json
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from pathlib import Path

import aiosqlite
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

from app.config import get_settings
from app.agents.council.minister import Advisor, AdvisorContext, AdvisorResponse
from app.agents.council.ministers import (
    create_claude_advisor,
    create_gpt_advisor,
    create_gemini_advisor,
)

logger = logging.getLogger(__name__)


# Database path for council sessions
DB_PATH = Path(__file__).parent.parent.parent.parent / "data" / "council_sessions.db"


@dataclass
class CouncilSession:
    """A council session with shared memory."""
    session_id: str
    topic: Optional[str] = None
    messages: List[Dict[str, Any]] = field(default_factory=list)
    context_data: Optional[Dict[str, Any]] = None
    
    def add_user_message(self, content: str):
        """Add a user message to the session."""
        self.messages.append({
            "role": "user",
            "content": content,
        })
    
    def add_advisor_response(self, response: AdvisorResponse):
        """Add an advisor's response to the session."""
        self.messages.append({
            "role": "advisor",
            "advisor": response.advisor_name,
            "emoji": response.emoji,
            "content": response.content,
        })
    
    def get_chat_history(self) -> List[BaseMessage]:
        """Convert session messages to LangChain messages."""
        lc_messages = []
        for msg in self.messages:
            if msg["role"] == "user":
                lc_messages.append(HumanMessage(content=msg["content"]))
            else:
                lc_messages.append(AIMessage(
                    content=f"{msg.get('emoji', '')} [{msg.get('advisor', 'unknown')}]: {msg['content']}"
                ))
        return lc_messages


class CouncilCoordinator:
    """
    Coordinates the Council of Advisors group chat.
    
    Manages shared memory, dispatches to advisors, and collects responses.
    """
    
    def __init__(self):
        """Initialize the coordinator."""
        self.advisors: Dict[str, Advisor] = {}
        self._sessions: Dict[str, CouncilSession] = {}
        self._db_connection = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize advisors and database connection."""
        if self._initialized:
            return
        
        logger.info("Initializing Council of Advisors...")
        
        # Create advisors
        try:
            settings = get_settings()
            
            if settings.anthropic_api_key:
                self.advisors["claude"] = create_claude_advisor()
                logger.info("✓ Claude advisor ready")
            
            if settings.openai_api_key:
                self.advisors["gpt"] = create_gpt_advisor()
                logger.info("✓ GPT advisor ready")
            
            if settings.google_api_key:
                self.advisors["gemini"] = create_gemini_advisor()
                logger.info("✓ Gemini advisor ready")
            
            if not self.advisors:
                logger.warning("No advisors available - check API keys")
            
        except Exception as e:
            logger.error(f"Error creating advisors: {e}")
        
        # Initialize database
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self._db_connection = await aiosqlite.connect(str(DB_PATH))
        
        await self._db_connection.execute("""
            CREATE TABLE IF NOT EXISTS council_sessions (
                session_id TEXT PRIMARY KEY,
                topic TEXT,
                messages TEXT,
                context_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await self._db_connection.commit()
        
        self._initialized = True
        logger.info(f"Council initialized with {len(self.advisors)} advisors")
    
    def get_available_advisors(self) -> List[str]:
        """Get list of available advisor names."""
        return list(self.advisors.keys())
    
    async def get_or_create_session(
        self, 
        session_id: Optional[str] = None,
        topic: Optional[str] = None,
    ) -> CouncilSession:
        """Get an existing session or create a new one."""
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        if session_id in self._sessions:
            session = self._sessions[session_id]
            if topic and not session.topic:
                session.topic = topic
            return session
        
        # Try to load from database
        async with self._db_connection.execute(
            "SELECT topic, messages, context_data FROM council_sessions WHERE session_id = ?",
            (session_id,)
        ) as cursor:
            row = await cursor.fetchone()
            
        if row:
            session = CouncilSession(
                session_id=session_id,
                topic=row[0] or topic,
                messages=json.loads(row[1]) if row[1] else [],
                context_data=json.loads(row[2]) if row[2] else None,
            )
        else:
            session = CouncilSession(session_id=session_id, topic=topic)
        
        self._sessions[session_id] = session
        return session
    
    async def save_session(self, session: CouncilSession):
        """Save session to database."""
        await self._db_connection.execute("""
            INSERT INTO council_sessions (session_id, topic, messages, context_data, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(session_id) DO UPDATE SET
                topic = excluded.topic,
                messages = excluded.messages,
                context_data = excluded.context_data,
                updated_at = CURRENT_TIMESTAMP
        """, (
            session.session_id,
            session.topic,
            json.dumps(session.messages),
            json.dumps(session.context_data) if session.context_data else None,
        ))
        await self._db_connection.commit()
    
    async def ask_advisors(
        self,
        message: str,
        session: CouncilSession,
        advisors_to_ask: Optional[List[str]] = None,
    ) -> Dict[str, AdvisorResponse]:
        """
        Ask advisors for their perspectives in parallel.
        """
        await self.initialize()
        
        session.add_user_message(message)
        
        if advisors_to_ask:
            active_advisors = {
                name: advisor 
                for name, advisor in self.advisors.items() 
                if name in advisors_to_ask
            }
        else:
            active_advisors = self.advisors
        
        if not active_advisors:
            logger.warning("No advisors available to respond")
            return {}
        
        logger.info(f"Asking advisors: {list(active_advisors.keys())}")
        
        chat_history = session.get_chat_history()
        
        async def get_advisor_response(name: str, advisor: Advisor) -> tuple:
            context = AdvisorContext(
                user_message=message,
                chat_history=chat_history,
                context_data=session.context_data,
                topic=session.topic,
                advisor_name=name,
            )
            response = await advisor.generate_response(context)
            return name, response
        
        tasks = [
            get_advisor_response(name, advisor)
            for name, advisor in active_advisors.items()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        responses = {}
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Advisor error: {result}")
                continue
            name, response = result
            responses[name] = response
            session.add_advisor_response(response)
        
        await self.save_session(session)
        
        return responses
    
    async def chat(
        self,
        message: str,
        session_id: Optional[str] = None,
        topic: Optional[str] = None,
        advisors_to_ask: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Main entry point for council chat.
        """
        await self.initialize()
        
        session = await self.get_or_create_session(session_id, topic)
        
        responses = await self.ask_advisors(
            message=message,
            session=session,
            advisors_to_ask=advisors_to_ask,
        )
        
        formatted_responses = {}
        for name, response in responses.items():
            formatted_responses[name] = {
                "emoji": response.emoji,
                "content": response.content,
                "research": response.research_performed,
            }
        
        return {
            "session_id": session.session_id,
            "topic": session.topic,
            "responses": formatted_responses,
            "advisors_asked": list(responses.keys()),
            "context_data": session.context_data,
        }


# Global coordinator instance
_coordinator: Optional[CouncilCoordinator] = None


async def get_coordinator() -> CouncilCoordinator:
    """Get or create the council coordinator."""
    global _coordinator
    if _coordinator is None:
        _coordinator = CouncilCoordinator()
        await _coordinator.initialize()
    return _coordinator
