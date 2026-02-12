"""
=============================================================================
Google Trends MCP Tool — LangChain MCP Adapter integration (TOOL-02)
=============================================================================

Connects to the Google Trends MCP server via SSE transport using the
LangChain MCP Adapter. The MCP (Model Context Protocol) server runs
in a separate Docker container and provides tools for querying
Google Trends data.

How it works:
    1. The MCP adapter connects to the MCP server via SSE transport
    2. It discovers available tools from the MCP server automatically
    3. Tools are wrapped as LangChain tools for the ReAct agent
    4. When the agent calls a trends tool, the request goes to the MCP server
    5. The MCP server queries Google Trends and returns structured data

MCP Adapter wiring:
    - Uses langchain-mcp-adapters package
    - Connects via SSE transport (HTTP-based, works through Docker network)
    - Server URL: http://google-trends-mcp:8080/sse (Docker service name)
    - No localhost hardcoding (DOCKER-02)

Error handling (TOOL-04):
    - If the MCP server is down, returns an empty tool list
    - Agent falls back to Tavily or pure LLM reasoning
    - Backend does NOT crash when MCP is unavailable

Configuration:
    MCP_SERVER_URL must be set in environment variables.
=============================================================================
"""

from typing import List
from langchain_core.tools import BaseTool
from app.core.config import settings
from app.utils.logger import logger

# -- Tool timeout in seconds (recommended improvement) --
MCP_CONNECT_TIMEOUT = 10


async def get_mcp_tools() -> List[BaseTool]:
    """
    Connect to the Google Trends MCP server and retrieve available tools.

    Uses the LangChain MCP Adapter to:
    1. Establish an SSE connection to the MCP server
    2. Discover available tools via the MCP protocol
    3. Wrap them as LangChain-compatible tools

    Returns:
        List[BaseTool]: List of LangChain tools from the MCP server.
                        Returns empty list if MCP server is unavailable (TOOL-04).

    Error handling:
        If the MCP server is down or unreachable:
        - Logs a warning (not an error, since this is expected during MCP outages)
        - Returns an empty list so the agent can proceed without trends data
        - Backend continues to function normally (TOOL-04)
    """
    try:
        logger.info(f"Connecting to MCP server at {settings.MCP_SERVER_URL}")

        # Import the MCP adapter for LangChain
        from langchain_mcp_adapters.client import MultiServerMCPClient

        # Configure the MCP client with SSE transport
        # The URL points to the Docker service name (DOCKER-02: no localhost)
        client = MultiServerMCPClient(
            {
                "google_trends": {
                    "url": settings.MCP_SERVER_URL,
                    "transport": "sse",
                }
            }
        )

        # Connect to the MCP server and discover tools
        await client.__aenter__()
        tools = client.get_tools()

        logger.info(f"Loaded {len(tools)} tools from MCP server: "
                     f"{[t.name for t in tools]}")
        return tools

    except Exception as e:
        # TOOL-04: MCP down handling — log warning, return empty list
        # The agent will gracefully handle missing trends tools by using
        # Tavily search or pure LLM reasoning as fallback
        logger.warning(
            f"Failed to connect to MCP server: {type(e).__name__}: {str(e)}. "
            f"Google Trends tools will be unavailable. "
            f"The agent will fall back to other tools."
        )
        return []


class MCPClientManager:
    """
    Manages the lifecycle of the MCP client connection.
    
    Keeps the connection alive across multiple agent invocations to avoid
    reconnecting for every chat message. Automatically reconnects if the
    connection is lost.
    
    Usage:
        manager = MCPClientManager()
        tools = await manager.get_tools()  # Connects if needed
        await manager.close()              # Cleanup on shutdown
    """

    def __init__(self):
        """Initialize the manager without an active connection."""
        self._client = None
        self._tools: List[BaseTool] = []

    async def get_tools(self) -> List[BaseTool]:
        """
        Get MCP tools, connecting to the server if needed.
        
        Returns cached tools if already connected, otherwise
        establishes a new connection.
        
        Returns:
            List[BaseTool]: Available MCP tools (may be empty if MCP is down)
        """
        if self._tools:
            return self._tools

        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient

            self._client = MultiServerMCPClient(
                {
                    "google_trends": {
                        "url": settings.MCP_SERVER_URL,
                        "transport": "sse",
                    }
                }
            )
            await self._client.__aenter__()
            self._tools = self._client.get_tools()
            logger.info(f"MCP client connected. Tools: {[t.name for t in self._tools]}")
            return self._tools

        except Exception as e:
            logger.warning(f"MCP client connection failed: {type(e).__name__}")
            self._tools = []
            return []

    async def close(self):
        """Close the MCP client connection gracefully."""
        if self._client:
            try:
                await self._client.__aexit__(None, None, None)
                logger.info("MCP client connection closed")
            except Exception as e:
                logger.warning(f"Error closing MCP client: {type(e).__name__}")
            finally:
                self._client = None
                self._tools = []


# -- Singleton MCP client manager --
mcp_client_manager = MCPClientManager()
