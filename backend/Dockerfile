# =============================================================================
# Backend Dockerfile — FastAPI with LangChain ReAct Agent
#
# Build stages:
#   1. Python 3.11 slim base image (lightweight)
#   2. Install dependencies from requirements.txt
#   3. Copy application source code
#   4. Run uvicorn ASGI server on port 8000
#
# Security:
#   - Uses non-root user for container execution
#   - Minimal base image to reduce attack surface
# =============================================================================

FROM python:3.11-slim

# -- Set working directory inside the container --
WORKDIR /app

# -- Install system dependencies needed for Python packages --
# gcc and python3-dev are required for some native extensions
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# -- Copy and install Python dependencies first (Docker layer caching) --
# This layer is cached unless requirements.txt changes, speeding up rebuilds.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# -- Copy the application source code --
COPY . .

# -- Create non-root user for security --
RUN useradd --create-home appuser
USER appuser

# -- Expose the backend API port --
EXPOSE 8000

# -- Start the FastAPI server with uvicorn --
# host=0.0.0.0 binds to all interfaces (required for Docker networking)
# port=8000 matches the exposed port and docker-compose config
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
