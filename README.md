# LangChain ReAct Chatbot — Full-Stack Application

A production-ready chatbot powered by a **LangChain ReAct agent** with **Google Trends MCP** and **Tavily Web Search** tools. Features **streaming responses (SSE)**, **Supabase authentication**, and **chat memory persistence**, orchestrated with **Docker Compose**.

---

## Table of Contents

1. [System Architecture](#system-architecture)
2. [Technology Stack](#technology-stack)
3. [Folder Structure](#folder-structure)
4. [Setup Instructions](#setup-instructions)
5. [Environment Variables](#environment-variables)
6. [Supabase Setup](#supabase-setup)
7. [Running the Application](#running-the-application)
8. [API Documentation](#api-documentation)
9. [Architecture Decisions](#architecture-decisions)
10. [Test Requirements Coverage](#test-requirements-coverage)
11. [Troubleshooting](#troubleshooting)

---

## System Architecture

```
┌─────────────┐     HTTP/SSE      ┌──────────────┐     MCP/SSE      ┌───────────────────┐
│   Frontend   │ ◄──────────────► │   Backend    │ ◄──────────────► │ Google Trends MCP │
│  React + TS  │                  │   FastAPI    │                  │     Server        │
│  Port: 3000  │                  │  Port: 8000  │                  │   Port: 8080      │
└─────────────┘                   └──────┬───────┘                  └───────────────────┘
                                         │
                                         │ Supabase SDK
                                         ▼
                                  ┌──────────────┐
                                  │   Supabase   │
                                  │  Auth + DB   │
                                  └──────────────┘
```

### Data Flow

1. **User sends message** → Frontend POSTs to `/chat/stream`
2. **Backend authenticates** → JWT validated by auth middleware
3. **Chat history loaded** → Messages fetched from Supabase for agent memory
4. **ReAct agent runs** → Agent decides which tool to use (or none)
5. **Tools execute** → Tavily searches web, MCP fetches Google Trends
6. **Response streams** → Tokens + tool events sent via SSE to frontend
7. **Messages saved** → User message + assistant response stored in Supabase

---

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | React 18 + TypeScript | User interface |
| Frontend | Zustand | State management |
| Frontend | Tailwind CSS | Styling |
| Frontend | React Router v6 | Client-side routing |
| Frontend | Vite | Build tool |
| Backend | FastAPI | API framework |
| Backend | LangChain + LangGraph | Agent orchestration |
| Backend | LangChain MCP Adapters | MCP protocol integration |
| Backend | Tavily Python | Web search tool |
| Backend | SSE-Starlette | Server-Sent Events streaming |
| Auth | Supabase Auth | Email/password authentication |
| Database | Supabase (PostgreSQL) | Chat memory persistence |
| MCP | Python MCP SDK + pytrends | Google Trends data |
| Infra | Docker Compose | Service orchestration |
| Infra | Nginx | Frontend static serving |

---

## Folder Structure

```
google-news-trends-mcp/
├── frontend/                          # React + TypeScript frontend
│   ├── src/
│   │   ├── api/                       # API client functions
│   │   │   ├── auth.ts               # Auth API (signup, login)
│   │   │   ├── chat.ts               # Chat API (conversations, history)
│   │   │   └── client.ts             # Centralized HTTP client
│   │   ├── components/                # Reusable UI components
│   │   │   ├── ChatInput.tsx          # Message input with send/stop
│   │   │   ├── ChatMessage.tsx        # Message bubble with markdown
│   │   │   ├── ProtectedRoute.tsx     # Auth guard for routes
│   │   │   ├── Sidebar.tsx            # Conversation list sidebar
│   │   │   └── ToolIndicator.tsx      # Tool activity indicators
│   │   ├── pages/                     # Page-level components
│   │   │   ├── ChatPage.tsx           # Main chat interface
│   │   │   ├── LoginPage.tsx          # Login form
│   │   │   └── SignupPage.tsx         # Signup form
│   │   ├── state/                     # Zustand state stores
│   │   │   ├── authStore.ts           # Authentication state
│   │   │   └── chatStore.ts           # Chat and streaming state
│   │   ├── types/                     # TypeScript type definitions
│   │   │   └── index.ts              # Shared types (auth, chat, SSE)
│   │   ├── utils/                     # Utility functions
│   │   │   ├── constants.ts           # API URLs, localStorage keys
│   │   │   └── sse.ts                # SSE streaming client
│   │   ├── App.tsx                    # Root component with routing
│   │   ├── App.css                    # App-specific styles
│   │   ├── index.css                  # Global styles (Tailwind)
│   │   ├── main.tsx                   # React entry point
│   │   └── vite-env.d.ts             # Vite type declarations
│   ├── Dockerfile                     # Multi-stage build (Node → Nginx)
│   ├── nginx.conf                     # Nginx config for SPA serving
│   ├── package.json                   # Dependencies and scripts
│   ├── tsconfig.json                  # TypeScript configuration
│   ├── vite.config.ts                 # Vite build configuration
│   ├── tailwind.config.js             # Tailwind CSS configuration
│   ├── postcss.config.js              # PostCSS configuration
│   └── .env.example                   # Environment variables template
│
├── backend/                           # FastAPI backend
│   ├── app/
│   │   ├── main.py                    # FastAPI app entry point
│   │   ├── core/                      # Core configuration
│   │   │   ├── config.py              # Pydantic settings management
│   │   │   └── security.py            # JWT token validation
│   │   ├── middleware/                 # Request middleware
│   │   │   └── auth.py                # Auth middleware (JWT validation)
│   │   ├── routers/                   # API route handlers
│   │   │   ├── auth.py                # /auth/signup, /auth/login
│   │   │   ├── chat.py                # /chat/stream (SSE), conversations
│   │   │   └── health.py              # /health endpoint
│   │   ├── schemas/                   # Pydantic request/response models
│   │   │   ├── auth.py                # Auth schemas
│   │   │   └── chat.py                # Chat/message schemas
│   │   ├── services/                  # Business logic layer
│   │   │   ├── agent/                 # LangChain ReAct agent
│   │   │   │   └── react_agent.py     # Agent setup, streaming, tools
│   │   │   ├── tools/                 # Tool integrations
│   │   │   │   ├── tavily.py          # Tavily web search tool
│   │   │   │   └── google_trends_mcp.py # MCP adapter for Google Trends
│   │   │   └── db/                    # Database services
│   │   │       ├── supabase_client.py # Supabase client initialization
│   │   │       └── chat_memory.py     # Chat persistence service
│   │   └── utils/                     # Utility modules
│   │       └── logger.py              # Request-scoped structured logging
│   ├── Dockerfile                     # Python 3.11 slim image
│   ├── requirements.txt               # Python dependencies
│   └── .env.example                   # Environment variables template
│
├── mcp-server/                        # Google Trends MCP server
│   ├── server.py                      # MCP server with Google Trends tools
│   ├── Dockerfile                     # Python 3.11 slim image
│   └── requirements.txt               # Dependencies (mcp, pytrends)
│
├── supabase/                          # Database schema
│   └── schema.sql                     # Tables, indexes, RLS policies
│
├── docker-compose.yml                 # Service orchestration
├── .env.example                       # Root environment variables
└── README.md                          # This file
```

---

## Setup Instructions

### Prerequisites

- **Docker** and **Docker Compose** installed
- **Supabase** project (free tier at [supabase.com](https://supabase.com))
- **OpenAI** API key ([platform.openai.com](https://platform.openai.com))
- **Tavily** API key (free at [tavily.com](https://tavily.com))

### Step 1: Clone and Configure

```bash
# Clone the repository
cd google-news-trends-mcp

# Copy the root .env.example to .env
cp .env.example .env

# Edit .env with your actual values
# (See Environment Variables section below)
```

### Step 2: Set Up Supabase

1. Create a new project at [supabase.com](https://supabase.com)
2. Go to **SQL Editor** → **New Query**
3. Paste and run the contents of `supabase/schema.sql`
4. Go to **Settings** → **API** to get your keys:
   - `SUPABASE_URL`: Project URL
   - `SUPABASE_ANON_KEY`: `anon` / `public` key
   - `SUPABASE_SERVICE_ROLE_KEY`: `service_role` key
   - `SUPABASE_JWT_SECRET`: JWT Secret (under Settings → API → JWT Settings)
5. **(Optional)** Disable email confirmation for development:
   - Go to **Authentication** → **Settings** → **Email Auth**
   - Uncheck "Enable email confirmations"

### Step 3: Start the Application

```bash
# Build and start all services (DOCKER-01)
docker compose up --build
```

This starts:
- **Frontend** at `http://localhost:3000`
- **Backend** at `http://localhost:8000` (API docs at `/docs`)
- **Google Trends MCP** at `http://localhost:8080`

### Step 4: Use the Application

1. Open `http://localhost:3000`
2. Create an account (Sign Up)
3. Start chatting!

---

## Environment Variables

### Root `.env`

| Variable | Description | Example |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key for the LLM | `sk-...` |
| `TAVILY_API_KEY` | Tavily web search API key | `tvly-...` |
| `SUPABASE_URL` | Supabase project URL | `https://xxx.supabase.co` |
| `SUPABASE_ANON_KEY` | Supabase anonymous key | `eyJ...` |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key | `eyJ...` |
| `SUPABASE_JWT_SECRET` | Supabase JWT secret | `your-jwt-secret` |
| `MCP_SERVER_URL` | Google Trends MCP endpoint | `http://google-trends-mcp:8080/sse` |
| `CORS_ORIGINS` | Allowed frontend origins | `http://localhost:3000` |
| `VITE_API_URL` | Backend URL for frontend | `http://localhost:8000` |

---

## Supabase Setup

### Tables

The `supabase/schema.sql` file creates:

1. **`conversations`** — Chat sessions per user
   - `id`, `user_id`, `title`, `created_at`, `updated_at`

2. **`messages`** — Individual messages within conversations
   - `id`, `conversation_id`, `user_id`, `role`, `content`, `tool_name`, `tool_metadata`, `created_at`

### Row Level Security (RLS)

RLS is enabled on both tables with policies that ensure:
- Users can **only** see/modify their own conversations
- Users can **only** see/modify messages in their own conversations
- Enforced at the database level (defense in depth)

### Auto-Update Trigger

A trigger automatically updates `conversations.updated_at` when new messages are inserted, keeping the sidebar sorted by recent activity.

---

## Running the Application

### Docker Compose (Recommended)

```bash
# Start all services
docker compose up --build

# Start in detached mode
docker compose up --build -d

# View logs
docker compose logs -f backend
docker compose logs -f google-trends-mcp

# Stop all services
docker compose down
```

### Development Mode (without Docker)

**Backend:**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env  # Fill in values
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env  # Fill in values
npm run dev
```

**MCP Server:**
```bash
cd mcp-server
pip install -r requirements.txt
python server.py
```

---

## API Documentation

### Authentication Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/auth/signup` | No | Create new account |
| POST | `/auth/login` | No | Authenticate user |

### Chat Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/chat/stream` | Yes | Stream chat response (SSE) |
| GET | `/chat/conversations` | Yes | List user's conversations |
| GET | `/chat/conversations/{id}` | Yes | Get conversation history |
| DELETE | `/chat/conversations/{id}` | Yes | Delete a conversation |

### Health Endpoint

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/health` | No | Service health check |

### SSE Event Types

| Event | Data | Description |
|-------|------|-------------|
| `token` | `{"content": "..."}` | Text token from LLM |
| `tool_start` | `{"tool": "...", "message": "..."}` | Tool execution started |
| `tool_end` | `{"tool": "...", "message": "..."}` | Tool execution completed |
| `error` | `{"message": "..."}` | Error occurred |
| `done` | `{"conversation_id": "..."}` | Stream complete |

Interactive API docs available at `http://localhost:8000/docs` (Swagger UI).

---

## Architecture Decisions

### 1. Why SSE over WebSocket?

- **Simpler protocol**: Built on HTTP, no upgrade handshake needed
- **Auto-reconnection**: Browser EventSource reconnects automatically
- **Proxy-friendly**: Works through HTTP proxies, load balancers, and CDNs
- **Sufficient for our use case**: We only need server→client streaming
- **Easier debugging**: Standard HTTP requests visible in browser DevTools

### 2. How the ReAct Agent Decides Between Tools

The agent uses a **system prompt** that guides tool selection:
- Questions about **trends, popularity, search volume** → Google Trends MCP
- Questions needing **current web info, docs, news** → Tavily search
- Questions the **LLM can answer directly** → No tool needed

The ReAct (Reasoning + Acting) pattern means the agent:
1. **Thinks** about what tool to use (reasoning step)
2. **Acts** by calling the chosen tool (action step)
3. **Observes** the result and decides next steps
4. Repeats until it can provide a final answer

### 3. How MCP Adapter Is Wired

The `langchain-mcp-adapters` package connects to the MCP server:
1. Backend creates a `MultiServerMCPClient` with the MCP server URL
2. Client connects via **SSE transport** (HTTP-based)
3. MCP protocol discovers available tools on the server
4. Tools are wrapped as **LangChain tools** for the agent
5. When the agent calls a tool, the request goes to the MCP container

### 4. How Supabase RLS Prevents Data Leaks

**Database-level security** (not just application code):
- RLS policies on `conversations` and `messages` tables
- `auth.uid()` function extracts user ID from the JWT in each query
- Users can ONLY select/insert/update/delete their own data
- Even if application code has a bug, the database blocks cross-user access

### 5. How Chat Memory Is Loaded Into the Agent

1. When a user sends a message, the backend loads all previous messages from Supabase
2. Messages are converted to LangChain message format (`HumanMessage`, `AIMessage`)
3. These are passed to the agent as the conversation history
4. The agent uses this context to maintain coherent conversation
5. Example: "My name is Fazal" → later "What's my name?" → "Fazal"

### 6. How Middleware Blocks Unknown Access

The `AuthMiddleware` intercepts **every request**:
1. Public paths (`/auth/*`, `/health`, `/docs`) → pass through
2. Protected paths (`/chat/*`) → require valid JWT
3. Missing `Authorization` header → 401 Unauthorized
4. Invalid token format → 401 Unauthorized
5. Expired/invalid JWT → 401 Unauthorized
6. Valid JWT → extract `user_id`, set `request.state.user_id`, continue

### 7. Docker Networking Decisions

- All services on a shared **bridge network** (`app-network`)
- Services reference each other by **service name** (e.g., `google-trends-mcp`)
- **No localhost hardcoding** — only Docker service names
- Frontend is built statically and served by Nginx
- Backend health check gates frontend startup (`depends_on` + `condition`)

### 8. Failure Handling Strategy

- **MCP server down**: Agent logs warning, uses Tavily or LLM reasoning as fallback
- **Tavily unavailable**: Agent uses LLM reasoning only
- **Supabase error**: Returns 500 with generic message (no stack traces)
- **Invalid input**: FastAPI/Pydantic returns 422 with validation details
- **Stream error**: Sends SSE error event + done event so frontend can recover
- **Agent iteration limit**: Max 10 iterations to prevent infinite loops
- **Tool timeout**: Configurable per-tool timeout (default 30s)

---

## Test Requirements Coverage

| ID | Requirement | Implementation |
|----|-------------|----------------|
| **AUTH-01** | Signup creates account, redirect to chat | `backend/app/routers/auth.py`, `frontend/src/pages/SignupPage.tsx` |
| **AUTH-02** | Login with valid/invalid credentials | `backend/app/routers/auth.py`, `frontend/src/pages/LoginPage.tsx` |
| **AUTH-03** | Chat API without token → 401 | `backend/app/middleware/auth.py` |
| **AUTH-04** | Random/invalid tokens rejected | `backend/app/middleware/auth.py`, `backend/app/core/security.py` |
| **STREAM-01** | Token streaming | `backend/app/routers/chat.py`, `frontend/src/utils/sse.ts` |
| **STREAM-02** | Tool activity events | `backend/app/services/agent/react_agent.py`, `frontend/src/components/ToolIndicator.tsx` |
| **STREAM-03** | Reconnect safety | `backend/app/services/db/chat_memory.py`, Supabase persistence |
| **TOOL-01** | Tavily search | `backend/app/services/tools/tavily.py` |
| **TOOL-02** | Google Trends MCP | `backend/app/services/tools/google_trends_mcp.py`, `mcp-server/server.py` |
| **TOOL-03** | Correct tool selection | `backend/app/services/agent/react_agent.py` (system prompt) |
| **TOOL-04** | MCP down handling | `backend/app/services/tools/google_trends_mcp.py` (try/except) |
| **DB-01** | Save messages with fields | `backend/app/services/db/chat_memory.py` |
| **DB-02** | Restore history on reload | `frontend/src/state/chatStore.ts`, `backend/app/routers/chat.py` |
| **DB-03** | User isolation | `supabase/schema.sql` (RLS), `backend/app/services/db/chat_memory.py` |
| **DB-04** | Memory usage (name recall) | `backend/app/services/agent/react_agent.py` (history loading) |
| **API-01** | Request validation → 422 | Pydantic schemas in `backend/app/schemas/` |
| **API-02** | No secrets in logs/responses | `backend/app/utils/logger.py`, error handling throughout |
| **API-03** | CORS enforcement | `backend/app/main.py` (CORSMiddleware) |
| **DOCKER-01** | One-command startup | `docker-compose.yml` |
| **DOCKER-02** | MCP via Docker network | Service name `google-trends-mcp`, no localhost |
| **DOCKER-03** | Health checks | `backend/app/routers/health.py`, docker-compose healthcheck |

---

## Recommended Improvements (Implemented)

- ✅ **Conversation/message table separation** — Separate `conversations` and `messages` tables
- ✅ **Tool call metadata storage** — `tool_name` and `tool_metadata` fields in messages
- ✅ **Request-scoped logging** — `user_id` + `request_id` in every log line
- ✅ **Agent iteration limits** — Max 10 iterations configured
- ✅ **Tool timeouts** — Configurable timeout constants
- ✅ **Graceful fallback responses** — MCP down → Tavily fallback → LLM only
- ✅ **Minimal exposed ports** — Only 3000, 8000, 8080 exposed
- ✅ **`.env.example` for all services** — Root, backend, and frontend

---

## Troubleshooting

### Backend won't start
- Check that all environment variables are set in `.env`
- Verify Supabase URL and keys are correct
- Check Docker logs: `docker compose logs backend`

### MCP server unreachable
- Verify the MCP container is running: `docker compose ps`
- Check MCP logs: `docker compose logs google-trends-mcp`
- The backend gracefully handles MCP outages (TOOL-04)

### Frontend shows blank page
- Verify `VITE_API_URL` is set correctly
- Check browser console for errors
- Ensure the backend is healthy: `curl http://localhost:8000/health`

### CORS errors
- Verify `CORS_ORIGINS` includes your frontend URL
- Check that the origin matches exactly (including port)

### Auth errors (401)
- Verify `SUPABASE_JWT_SECRET` matches your Supabase project
- Check if the token has expired (re-login)
- Ensure email confirmation is disabled in Supabase for development
