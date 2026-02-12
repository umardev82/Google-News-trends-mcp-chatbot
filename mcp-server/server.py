"""
=============================================================================
Google Trends MCP Server — Model Context Protocol server for Google Trends
=============================================================================

This server exposes Google Trends data via the MCP protocol over SSE transport.
The backend's LangChain MCP Adapter connects to this server to access
Google Trends tools.

Available tools:
    1. get_trending_topics   — Get current trending searches for a region
    2. get_interest_over_time — Get search interest over time for keywords
    3. get_related_queries    — Get related queries for a keyword

MCP Protocol:
    - Transport: SSE (Server-Sent Events) over HTTP
    - Endpoint: http://0.0.0.0:8080/sse
    - The LangChain MCP Adapter discovers tools automatically via MCP

Error handling:
    - Google Trends API can be rate-limited; errors are caught and returned
      as friendly messages rather than crashing the server
    - All tools return JSON-serializable results

Port: 8080 (configured in docker-compose.yml)
=============================================================================
"""

import json
import logging
from datetime import datetime
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route, Mount
import uvicorn

# -- Configure logging --
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)
logger = logging.getLogger("mcp-google-trends")

# -- Create the MCP server instance --
mcp_server = Server("google-trends-mcp")


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """
    Register available tools with the MCP protocol.
    
    These tools are discovered by the LangChain MCP Adapter when it
    connects to this server. The adapter wraps them as LangChain tools
    for the ReAct agent.
    
    Returns:
        list[Tool]: Available Google Trends tools with schemas
    """
    return [
        Tool(
            name="get_trending_topics",
            description=(
                "Get current trending search topics from Google Trends. "
                "Returns a list of currently trending searches for a specific "
                "country/region. Use this to find out what people are searching "
                "for right now."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "region": {
                        "type": "string",
                        "description": "Country code (e.g., 'US', 'GB', 'IN'). Defaults to 'US'.",
                        "default": "US"
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="get_interest_over_time",
            description=(
                "Get Google Trends interest over time for one or more keywords. "
                "Shows how search interest has changed over a time period. "
                "Returns relative search interest values (0-100) over time."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of keywords to check (max 5)",
                    },
                    "timeframe": {
                        "type": "string",
                        "description": "Time range: 'today 1-m', 'today 3-m', 'today 12-m', 'today 5-y'. Defaults to 'today 12-m'.",
                        "default": "today 12-m"
                    }
                },
                "required": ["keywords"]
            }
        ),
        Tool(
            name="get_related_queries",
            description=(
                "Get related search queries for a keyword from Google Trends. "
                "Returns both 'top' related queries and 'rising' queries "
                "(queries with the biggest increase in search frequency)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "The keyword to find related queries for"
                    }
                },
                "required": ["keyword"]
            }
        ),
    ]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """
    Execute a Google Trends tool and return results.
    
    Called by the MCP protocol when the LangChain agent invokes a tool.
    Uses the pytrends library to query Google Trends data.
    
    Args:
        name: Tool name (from list_tools)
        arguments: Tool input parameters
        
    Returns:
        list[TextContent]: Tool results as MCP text content
    """
    logger.info(f"Tool called: {name} with args: {json.dumps(arguments)}")

    try:
        if name == "get_trending_topics":
            result = await _get_trending_topics(arguments)
        elif name == "get_interest_over_time":
            result = await _get_interest_over_time(arguments)
        elif name == "get_related_queries":
            result = await _get_related_queries(arguments)
        else:
            result = {"error": f"Unknown tool: {name}"}

        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    except Exception as e:
        # Return error as text content rather than crashing
        logger.error(f"Tool error ({name}): {type(e).__name__}: {str(e)}")
        error_msg = {
            "error": f"Failed to fetch Google Trends data: {str(e)}",
            "tool": name,
            "suggestion": "Google Trends may be rate-limiting requests. Try again in a moment."
        }
        return [TextContent(type="text", text=json.dumps(error_msg, indent=2))]


async def _get_trending_topics(arguments: dict) -> dict:
    """
    Fetch currently trending topics from Google Trends.
    
    Uses pytrends' trending_searches() to get real-time trending topics.
    
    Args:
        arguments: {"region": "US"} (optional)
        
    Returns:
        dict: {"trending_topics": [...], "region": "US", "timestamp": "..."}
    """
    from pytrends.request import TrendReq

    region = arguments.get("region", "US")
    pytrends = TrendReq(hl="en-US", tz=360)

    # Get trending searches for the specified region
    trending_df = pytrends.trending_searches(pn=region.lower())
    topics = trending_df[0].tolist()[:20]  # Top 20 trending topics

    return {
        "trending_topics": topics,
        "region": region,
        "count": len(topics),
        "timestamp": datetime.now().isoformat()
    }


async def _get_interest_over_time(arguments: dict) -> dict:
    """
    Fetch search interest over time for keywords.
    
    Uses pytrends' interest_over_time() to get historical search data.
    Returns relative interest values (0-100) with dates.
    
    Args:
        arguments: {"keywords": ["AI agents", "ChatGPT"], "timeframe": "today 12-m"}
        
    Returns:
        dict: {"keywords": [...], "data": [{"date": "...", "keyword": value, ...}], ...}
    """
    from pytrends.request import TrendReq

    keywords = arguments.get("keywords", [])[:5]  # Max 5 keywords
    timeframe = arguments.get("timeframe", "today 12-m")

    pytrends = TrendReq(hl="en-US", tz=360)
    pytrends.build_payload(keywords, cat=0, timeframe=timeframe)

    interest_df = pytrends.interest_over_time()

    if interest_df.empty:
        return {
            "keywords": keywords,
            "data": [],
            "message": "No data found for the specified keywords and timeframe"
        }

    # Convert DataFrame to a list of records
    # Reset index to include the date column
    interest_df = interest_df.reset_index()
    interest_df["date"] = interest_df["date"].dt.strftime("%Y-%m-%d")

    # Remove 'isPartial' column if present
    if "isPartial" in interest_df.columns:
        interest_df = interest_df.drop(columns=["isPartial"])

    data = interest_df.to_dict(orient="records")

    return {
        "keywords": keywords,
        "timeframe": timeframe,
        "data_points": len(data),
        "data": data[:50],  # Limit to 50 data points for readability
        "timestamp": datetime.now().isoformat()
    }


async def _get_related_queries(arguments: dict) -> dict:
    """
    Fetch related queries for a keyword from Google Trends.
    
    Returns both 'top' related queries (most popular) and 'rising'
    queries (fastest growing in search frequency).
    
    Args:
        arguments: {"keyword": "AI agents"}
        
    Returns:
        dict: {"keyword": "...", "top": [...], "rising": [...]}
    """
    from pytrends.request import TrendReq

    keyword = arguments.get("keyword", "")

    pytrends = TrendReq(hl="en-US", tz=360)
    pytrends.build_payload([keyword], cat=0, timeframe="today 12-m")

    related = pytrends.related_queries()

    result = {
        "keyword": keyword,
        "top_queries": [],
        "rising_queries": [],
        "timestamp": datetime.now().isoformat()
    }

    if keyword in related:
        # Top related queries
        top_df = related[keyword].get("top")
        if top_df is not None and not top_df.empty:
            result["top_queries"] = top_df.head(10).to_dict(orient="records")

        # Rising related queries
        rising_df = related[keyword].get("rising")
        if rising_df is not None and not rising_df.empty:
            result["rising_queries"] = rising_df.head(10).to_dict(orient="records")

    return result


# =============================================================================
# SSE Transport Setup — Exposes the MCP server over HTTP/SSE
# =============================================================================

def create_starlette_app() -> Starlette:
    """
    Create a Starlette app that serves the MCP server over SSE transport.
    
    The SSE transport allows the LangChain MCP Adapter to connect via HTTP
    and discover/invoke tools using the MCP protocol.
    
    Endpoint: /sse (the backend connects to http://google-trends-mcp:8080/sse)
    """
    sse_transport = SseServerTransport("/messages/")

    async def handle_sse(request):
        """Handle SSE connection from MCP clients."""
        async with sse_transport.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await mcp_server.run(
                streams[0], streams[1], mcp_server.create_initialization_options()
            )

    # Create Starlette app with SSE routes
    app = Starlette(
        routes=[
            Route("/sse", endpoint=handle_sse),
            Mount("/messages/", app=sse_transport.handle_post_message),
        ]
    )

    return app


# -- Entry point --
if __name__ == "__main__":
    logger.info("Starting Google Trends MCP Server on port 8080...")
    app = create_starlette_app()
    uvicorn.run(app, host="0.0.0.0", port=8080)
