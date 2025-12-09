"""
Database models for session and message persistence.

Uses SQLAlchemy with async SQLite for storing chat history.
"""

from datetime import datetime
from typing import Optional, List
import json

from sqlalchemy import Column, String, Text, DateTime, Integer, ForeignKey, create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from pathlib import Path

Base = declarative_base()

# Database path
DB_PATH = Path(__file__).parent.parent.parent / "data" / "council.db"


class Session(Base):
    """A chat or arena session."""
    __tablename__ = "sessions"
    
    id = Column(String, primary_key=True)
    topic = Column(String, nullable=True)
    mode = Column(String, default="chat")  # "chat" or "arena"
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to messages
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Session {self.id} mode={self.mode} topic={self.topic}>"


class Message(Base):
    """A message in a session."""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.id"), nullable=False)
    role = Column(String, nullable=False)  # "user", "assistant", "claude", "gpt", "gemini"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    metadata_json = Column(Text, nullable=True)  # JSON for tool calls, etc.
    
    # Relationship to session
    session = relationship("Session", back_populates="messages")
    
    @property
    def metadata(self) -> Optional[dict]:
        if self.metadata_json:
            return json.loads(self.metadata_json)
        return None
    
    @metadata.setter
    def metadata(self, value: dict):
        self.metadata_json = json.dumps(value) if value else None
    
    def __repr__(self):
        return f"<Message {self.id} role={self.role}>"


# Async engine and session factory
_engine = None
_async_session_factory = None


async def init_db():
    """Initialize the database, creating tables if needed."""
    global _engine, _async_session_factory
    
    # Ensure data directory exists
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    # Create async engine
    _engine = create_async_engine(
        f"sqlite+aiosqlite:///{DB_PATH}",
        echo=False,
    )
    
    # Create tables
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session factory
    _async_session_factory = sessionmaker(
        _engine, class_=AsyncSession, expire_on_commit=False
    )
    
    return _engine


async def get_db_session() -> AsyncSession:
    """Get an async database session."""
    global _async_session_factory
    
    if _async_session_factory is None:
        await init_db()
    
    return _async_session_factory()


async def close_db():
    """Close the database connection."""
    global _engine
    if _engine:
        await _engine.dispose()
