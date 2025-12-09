# The Council Chamber

A FastAPI + LangGraph application for AI-powered conversations with two modes: a **single AI assistant** and a **multi-advisor council** where Claude, GPT, and Gemini provide independent perspectives.

---

## Overview

- **Chat with an AI assistant** on any topic you choose
- **Get multiple perspectives** from three different AI models in parallel
- **Research topics** using integrated web search
- **Maintain conversation history** across sessions
- **Optional domain modules** (e.g., car search) that load only when needed

---

## Architecture

```mermaid
graph TB
    subgraph "The Council Chamber"
        API[FastAPI App]
        R1["/chat"]
        R2["/arena"]
    end
    
    subgraph "Single Assistant"
        SA[LangGraph Agent]
        T1[Web Search]
        T2[Domain Tools]
    end
    
    subgraph "Council of Advisors"
        COORD[Coordinator]
        CLAUDE["Claude<br/>The Thoughtful One"]
        GPT["GPT<br/>The Analytical One"]
        GEMINI["Gemini<br/>The Practical One"]
    end
    
    subgraph "External"
        WEB[Tavily Web Search]
        DB[(SQLite)]
    end
    
    API --> R1 --> SA
    API --> R2 --> COORD
    SA --> T1 & T2
    T1 --> WEB
    COORD --> CLAUDE & GPT & GEMINI
    CLAUDE & GPT & GEMINI --> WEB
    SA --> DB
    COORD --> DB
```

---

## Routes

### Route 1: Single Assistant (`/chat`)

A conversational AI assistant powered by Claude that adapts to any topic.

```mermaid
sequenceDiagram
    participant User
    participant Chat as /chat
    participant Agent as LangGraph Agent
    participant Tools as Web Search
    
    User->>Chat: {"message": "...", "topic": "programming"}
    Chat->>Agent: Process with topic context
    Agent->>Tools: Research if needed
    Tools-->>Agent: Results
    Agent-->>Chat: Response
    Chat-->>User: {"response": "...", "session_id": "..."}
```

**Features:**
- Set a `topic` for focused discussions
- Session persistence for conversation continuity
- Web search for current information
- Lazy-loads domain tools (car search, etc.) based on topic

---

### Route 2: Council of Advisors (`/arena`)

Three AI models analyze your question independently and in parallel.

```mermaid
sequenceDiagram
    participant User
    participant Arena as /arena
    participant Coord as Coordinator
    participant C as Claude
    participant G as GPT
    participant Ge as Gemini
    
    User->>Arena: {"message": "Should I learn Rust or Go?"}
    Arena->>Coord: Dispatch to advisors
    
    par Parallel Analysis
        Coord->>C: Analyze
        Coord->>G: Analyze
        Coord->>Ge: Analyze
    end
    
    C-->>Coord: Thoughtful perspective
    G-->>Coord: Data-driven analysis
    Ge-->>Coord: Practical advice
    
    Coord-->>Arena: Combine responses
    Arena-->>User: All three perspectives
```

### The Advisors

| Advisor | Personality |
|---------|-------------|
| **Claude** | The Thoughtful One — notices risks, considers long-term implications |
| **GPT** | The Analytical One — data-driven, backs things up with facts |
| **Gemini** | The Practical One — real-world focus, pragmatic advice |

Each advisor:
- Has a unique personality and perspective
- Can do independent web research
- Does not see other advisors' responses when forming their opinion

---

## Project Structure

```
the-council-chamber/
├── app/
│   ├── main.py                 # FastAPI entry point
│   ├── config.py               # Environment settings
│   │
│   ├── routes/
│   │   ├── chat.py             # /chat endpoint
│   │   └── arena.py            # /arena endpoint
│   │
│   ├── agents/
│   │   ├── single_agent.py     # LangGraph single agent
│   │   └── council/
│   │       ├── coordinator.py  # Orchestrates advisors
│   │       ├── minister.py     # Base Advisor class
│   │       └── ministers/      # Individual advisors
│   │           ├── claude.py
│   │           ├── gpt.py
│   │           └── gemini.py
│   │
│   ├── tools/
│   │   ├── web_search.py       # Tavily integration
│   │   ├── car_search.py       # Optional: MCP car search
│   │   └── car_evaluator.py    # Optional: Car analysis
│   │
│   ├── db/
│   │   └── database.py         # SQLAlchemy models
│   │
│   └── models/
│       ├── schemas.py          # Pydantic models
│       └── state.py            # LangGraph state
│
├── data/                       # SQLite databases
├── .env                        # Environment variables
└── requirements.txt
```

---

## API Endpoints

### `POST /chat`

Chat with the single AI assistant.

**Request:**
```json
{
    "message": "What are the best practices for learning Python?",
    "session_id": "optional-uuid",
    "topic": "programming"
}
```

**Response:**
```json
{
    "response": "Here are the best practices...",
    "session_id": "abc-123",
    "topic": "programming",
    "tool_calls": ["web_search"],
    "context_data": null
}
```

---

### `POST /arena`

Get perspectives from all advisors.

**Request:**
```json
{
    "message": "Should I learn React or Vue in 2024?",
    "topic": "web development",
    "ask_advisors": ["claude", "gpt", "gemini"]
}
```

**Response:**
```json
{
    "session_id": "xyz-789",
    "topic": "web development",
    "responses": {
        "claude": {
            "advisor": "claude",
            "content": "Looking at this thoughtfully...",
            "research_performed": []
        },
        "gpt": {
            "advisor": "gpt",
            "content": "Let me share some data...",
            "research_performed": ["web_search"]
        },
        "gemini": {
            "advisor": "gemini",
            "content": "Practically speaking...",
            "research_performed": []
        }
    }
}
```

---

### `GET /arena/advisors`

List available advisors.

```json
{
    "advisors": [
        {"name": "claude", "title": "The Thoughtful One"},
        {"name": "gpt", "title": "The Analytical One"},
        {"name": "gemini", "title": "The Practical One"}
    ]
}
```

---

## Configuration

Create a `.env` file:

```env
# Required API Keys
ANTHROPIC_API_KEY=your-anthropic-key
OPENAI_API_KEY=your-openai-key
GOOGLE_API_KEY=your-google-key
TAVILY_API_KEY=your-tavily-key

# Optional: Car Search MCP Server
MCP_SERVER_PATH=/path/to/car-deals-mcp

# Server Config
HOST=0.0.0.0
PORT=8000
DEBUG=false
```

---

## Running

```bash
# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn app.main:app --reload --port 8086

# View API docs
open http://localhost:8086/docs
```

---

## Topic-Aware Features

Set a `topic` to focus the conversation:

```bash
# Programming topic
curl -X POST http://localhost:8086/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What should I learn first?", "topic": "machine learning"}'

# Car topic (lazy-loads car search tools)
curl -X POST http://localhost:8086/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Find me a good SUV under $30k", "topic": "car buying"}'
```

---

## Dependencies

- **FastAPI** — Modern async web framework
- **LangGraph** — Stateful agent orchestration
- **LangChain** — LLM integration (Anthropic, OpenAI, Google)
- **Tavily** — AI-optimized web search
- **SQLAlchemy** — Database ORM with async SQLite

---

## License

MIT
