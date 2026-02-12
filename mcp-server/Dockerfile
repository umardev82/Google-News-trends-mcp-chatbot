# =============================================================================
# Google Trends MCP Server Dockerfile
#
# Builds a standalone MCP server that provides Google Trends data
# via the Model Context Protocol (MCP) over SSE transport.
#
# The backend connects to this server at http://google-trends-mcp:8080/sse
# using the LangChain MCP Adapter.
# =============================================================================

FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy server code
COPY . .

# Create non-root user for security
RUN useradd --create-home appuser
USER appuser

# Expose the MCP server port
EXPOSE 8080

# Start the MCP server
CMD ["python", "server.py"]
