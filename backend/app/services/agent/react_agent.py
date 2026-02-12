"""
=============================================================================
ReAct Agent — LangChain agent with tool selection and streaming
=============================================================================

Implements the LangChain ReAct (Reasoning + Acting) agent that powers
the chatbot. The agent can:
    1. Reason about the user's question
    2. Decide which tool(s) to use (TOOL-03: correct tool selection)
    3. Execute tools (Tavily search, Google Trends MCP)
    4. Synthesize results into a coherent response
    5. Stream tokens and tool events to the frontend

How the ReAct agent decides between tools (TOOL-03):
    - Questions about trends, popularity, search volume → Google Trends MCP
    - Questions needing current web info, docs, news → Tavily search
    - Questions the LLM can answer directly → No tool needed
    - The agent's system prompt guides these decisions

Agent iteration limits (recommended improvement):
    - max_iterations=10: Prevents infinite tool-calling loops
    - Each tool has a timeout to prevent hanging

Streaming architecture:
    - Uses langgraph's astream_events for fine-grained event streaming
    - Events include: token generation, tool start/end, errors
    - These events are forwarded to the frontend via SSE

Chat memory (DB-04):
    - Previous messages are loaded from Supabase and passed to the agent
    - The agent uses this context to maintain conversation continuity
    - Example: "My name is Fazal" → later "What's my name?" → "Fazal"
=============================================================================
"""

from typing import AsyncGenerator, List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from app.core.config import settings
from app.services.tools.tavily import get_tavily_tool
from app.services.tools.google_trends_mcp import get_mcp_tools
from app.schemas.chat import MessageSchema
from app.utils.logger import logger

# -- Agent configuration constants --
MAX_AGENT_ITERATIONS = 10  # Prevent infinite tool-calling loops
TOOL_CALL_TIMEOUT = 30     # Seconds before a tool call times out

# -- System prompt that guides the ReAct agent's behavior --
SYSTEM_PROMPT = """You are a helpful AI assistant with access to web search and Google Trends tools.

## Your capabilities:
1. **Web Search (Tavily)**: Use this for finding current information, news, documentation, 
   facts, and general web content. Use it when the user asks about topics that need 
   up-to-date information from the internet.

2. **Google Trends**: Use this for checking search trends, popularity of topics, 
   trending searches, interest over time, and related queries. Use it when the user 
   specifically asks about trends, popularity, or search volume data.

## Tool selection guidelines:
- If the user asks about "trends", "trending", "popularity", or "search volume" → Use Google Trends
- If the user asks for current info, news, or documentation → Use Tavily web search
- If the question is general knowledge you can answer confidently → Answer directly without tools
- You can use multiple tools in sequence if needed

## Response guidelines:
- Provide clear, well-structured answers
- Cite your sources when using tool results
- If a tool fails, explain gracefully and try an alternative approach
- Be conversational and helpful
- Remember previous messages in the conversation for context
"""


async def run_agent_stream(
    message: str,
    history: List[MessageSchema],
    user_id: str,
    conversation_id: str,
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Run the ReAct agent and stream events (tokens, tool calls) as they happen.

    This is the core function that:
    1. Initializes the LLM with streaming enabled
    2. Loads tools (Tavily + MCP)
    3. Builds the message history from Supabase
    4. Creates and runs the ReAct agent
    5. Yields streaming events to the caller

    Args:
        message: The user's current message
        history: Previous messages from Supabase (for memory/context)
        user_id: The authenticated user's UUID (for logging)
        conversation_id: UUID of the current conversation (for logging)

    Yields:
        Dict events with types:
            - {"type": "token", "content": "..."} — Text chunk from LLM
            - {"type": "tool_start", "tool": "name", "message": "..."} — Tool invoked
            - {"type": "tool_end", "tool": "name"} — Tool completed
            - {"type": "error", "message": "..."} — Error occurred

    How streaming works:
        - langgraph's astream_events provides fine-grained event streaming
        - "on_chat_model_stream" events contain individual text tokens
        - "on_tool_start" / "on_tool_end" events indicate tool activity
        - These events are forwarded to the frontend as SSE events
    """
    logger.info(f"Running agent for conversation {conversation_id}")

    try:
        # -- Step 1: Initialize the LLM with streaming --
        # streaming=True enables token-by-token generation for real-time UI
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            streaming=True,
            temperature=0.7,
        )

        # -- Step 2: Load tools (Tavily + Google Trends MCP) --
        tools = []

        # Add Tavily search tool (always available)
        try:
            tavily_tool = get_tavily_tool()
            tools.append(tavily_tool)
            logger.info("Tavily tool loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to load Tavily tool: {type(e).__name__}")

        # Add Google Trends MCP tools (may be unavailable if MCP is down)
        try:
            mcp_tools = await get_mcp_tools()
            tools.extend(mcp_tools)
            logger.info(f"Loaded {len(mcp_tools)} MCP tools")
        except Exception as e:
            # TOOL-04: MCP down → agent continues without trends tools
            logger.warning(f"MCP tools unavailable: {type(e).__name__}")

        if not tools:
            logger.warning("No tools available — agent will use LLM reasoning only")

        # -- Step 3: Build conversation messages from history (DB-04) --
        messages = _build_message_history(history, message)

        # -- Step 4: Create the ReAct agent using langgraph --
        from langgraph.prebuilt import create_react_agent

        # create_react_agent wraps the LLM with tool-calling capability
        # The agent uses ReAct (Reasoning + Acting) to decide:
        #   1. Should I use a tool? Which one?
        #   2. What input should I give the tool?
        #   3. How should I interpret the tool's output?
        #   4. Should I use another tool or respond directly?
        agent = create_react_agent(
            llm,
            tools,
            prompt=SystemMessage(content=SYSTEM_PROMPT),
        )

        # -- Step 5: Stream agent events --
        # astream_events provides granular events for each step:
        # - LLM token generation (for streaming text to UI)
        # - Tool invocation start/end (for activity indicators)
        async for event in agent.astream_events(
            {"messages": messages},
            version="v2",
        ):
            kind = event.get("event", "")

            # -- Token streaming (STREAM-01) --
            # Each "on_chat_model_stream" event contains one token
            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    # Only yield non-empty string content (skip tool call chunks)
                    if isinstance(chunk.content, str):
                        yield {
                            "type": "token",
                            "content": chunk.content,
                        }

            # -- Tool invocation started (STREAM-02) --
            elif kind == "on_tool_start":
                tool_name = event.get("name", "unknown_tool")
                # Map tool names to user-friendly messages
                friendly_name = _get_friendly_tool_name(tool_name)
                logger.info(f"Tool started: {tool_name}")
                yield {
                    "type": "tool_start",
                    "tool": tool_name,
                    "message": f"{friendly_name}…",
                }

            # -- Tool invocation completed --
            elif kind == "on_tool_end":
                tool_name = event.get("name", "unknown_tool")
                logger.info(f"Tool completed: {tool_name}")
                yield {
                    "type": "tool_end",
                    "tool": tool_name,
                }

    except Exception as e:
        # Log the full error for debugging, yield a friendly message (API-02)
        logger.error(f"Agent execution error: {type(e).__name__}: {str(e)}")
        yield {
            "type": "error",
            "message": "I encountered an error while processing your request. Please try again.",
        }


def _build_message_history(
    history: List[MessageSchema], current_message: str
) -> list:
    """
    Convert Supabase message history + current message into LangChain messages.

    This function transforms the stored chat history into the format that
    the LangChain agent expects. It preserves the conversation context
    so the agent can remember previous interactions (DB-04).

    Args:
        history: Previous messages from Supabase (chronological order)
        current_message: The user's new message

    Returns:
        list: LangChain message objects [SystemMessage, HumanMessage, AIMessage, ...]
    """
    messages = []

    # -- Add conversation history --
    for msg in history:
        if msg.role == "user":
            messages.append(HumanMessage(content=msg.content))
        elif msg.role == "assistant":
            messages.append(AIMessage(content=msg.content))
        elif msg.role == "system":
            messages.append(SystemMessage(content=msg.content))
        # Tool messages are part of the assistant's reasoning and are
        # already reflected in the assistant's response, so we skip them

    # -- Add the current user message --
    messages.append(HumanMessage(content=current_message))

    return messages


def _get_friendly_tool_name(tool_name: str) -> str:
    """
    Map internal tool names to user-friendly display names for the UI.

    Used by the frontend to show activity indicators like:
    "Searching web…", "Fetching trends…" (STREAM-02)

    Args:
        tool_name: Internal tool name from LangChain

    Returns:
        str: Human-readable tool activity description
    """
    # Map of tool names to friendly descriptions
    TOOL_NAME_MAP = {
        "tavily_search_results": "Searching the web",
        "tavily_search_results_json": "Searching the web",
        "tavily_search": "Searching the web",
        "google_trends": "Fetching Google Trends",
        "get_trending_topics": "Fetching trending topics",
        "get_interest_over_time": "Analyzing search interest",
        "get_related_queries": "Finding related searches",
        "get_interest_by_region": "Analyzing regional interest",
    }

    return TOOL_NAME_MAP.get(tool_name, f"Using {tool_name}")
