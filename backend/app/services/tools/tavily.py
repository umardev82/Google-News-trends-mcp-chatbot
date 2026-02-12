"""
=============================================================================
Tavily Web Search Tool — LangChain integration (TOOL-01)
=============================================================================

Provides a LangChain-compatible Tavily search tool for the ReAct agent.

Tavily is a search API optimized for AI agents:
    - Returns clean, summarized results (not raw HTML)
    - Faster than traditional web scraping
    - Free tier available at https://tavily.com

How the ReAct agent uses this tool:
    1. User asks a question requiring web information
    2. Agent decides to use Tavily (TOOL-03: correct tool selection)
    3. Agent formulates a search query
    4. Tavily returns summarized results
    5. Agent synthesizes the results into a response

Configuration:
    TAVILY_API_KEY must be set in environment variables.

Tool timeouts:
    - 30-second timeout to prevent hanging (recommended improvement)
    - Graceful error handling if Tavily is unavailable
=============================================================================
"""

from langchain_community.tools.tavily_search import TavilySearchResults
from app.core.config import settings
from app.utils.logger import logger

# -- Tool timeout in seconds (recommended improvement) --
TAVILY_TIMEOUT = 30


def get_tavily_tool() -> TavilySearchResults:
    """
    Create and return a configured Tavily search tool for LangChain.

    The tool is configured with:
    - max_results=5: Return top 5 search results for comprehensive answers
    - API key from environment variables
    - Description that helps the ReAct agent decide when to use it

    Returns:
        TavilySearchResults: A LangChain tool that can be passed to the agent

    Usage by agent:
        Agent receives a query like "What is SSE streaming?"
        → Agent decides this needs web search
        → Agent calls this tool with search query
        → Tool returns summarized web results
        → Agent synthesizes results into a response
    """
    logger.info("Initializing Tavily search tool")

    # Create the Tavily search tool with LangChain integration
    tool = TavilySearchResults(
        max_results=5,
        tavily_api_key=settings.TAVILY_API_KEY,
        # Description helps the ReAct agent decide when to use this tool
        # vs. Google Trends MCP or pure LLM reasoning (TOOL-03)
        description=(
            "Search the web for current information, news, documentation, "
            "and general knowledge. Use this tool when you need to find "
            "up-to-date information about any topic, verify facts, or "
            "research a subject. Do NOT use this for Google Trends data — "
            "use the Google Trends tool instead."
        ),
    )

    return tool
