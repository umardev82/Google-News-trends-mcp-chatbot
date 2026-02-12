"""
=============================================================================
Chat Router — Streaming chat endpoint with ReAct agent (STREAM-01..03)
=============================================================================

Provides the main chat endpoint that:
    1. Accepts a user message
    2. Loads/creates conversation in Supabase
    3. Runs the LangChain ReAct agent with tools (Tavily, Google Trends MCP)
    4. Streams tokens and tool events back to the frontend via SSE
    5. Saves the complete messages to Supabase

SSE Event Types (STREAM-02):
    - event: "token"      → data: {"content": "..."}
    - event: "tool_start" → data: {"tool": "tavily_search", "message": "Searching web…"}
    - event: "tool_end"   → data: {"tool": "tavily_search", "message": "Search complete"}
    - event: "error"      → data: {"message": "..."}
    - event: "done"       → data: {"conversation_id": "...", "message_id": "..."}

Endpoints:
    POST /chat/stream             — Stream a chat response (SSE)
    GET  /chat/conversations      — List user's conversations
    GET  /chat/conversations/{id} — Get conversation history
    DELETE /chat/conversations/{id} — Delete a conversation

All endpoints require authentication (enforced by AuthMiddleware).
=============================================================================
"""

import json
import asyncio
from fastapi import APIRouter, Request, HTTPException
from sse_starlette.sse import EventSourceResponse
from app.schemas.chat import (
    ChatRequest,
    ConversationListResponse,
    ConversationHistoryResponse,
    ConversationSchema,
    MessageSchema,
)
from app.services.agent.react_agent import run_agent_stream
from app.services.db.chat_memory import ChatMemoryService
from app.utils.logger import logger

# -- Create router with /chat prefix --
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/stream")
async def stream_chat(request: Request, chat_request: ChatRequest):
    """
    Stream a chat response using Server-Sent Events (SSE) — (STREAM-01).
    
    This is the main chat endpoint. It:
    1. Creates or loads a conversation from Supabase
    2. Retrieves chat history for agent memory (DB-04)
    3. Saves the user message
    4. Runs the ReAct agent and streams tokens + tool events
    5. Saves the assistant response
    
    Why SSE over WebSocket:
        - Simpler protocol (built on HTTP)
        - Automatic reconnection (STREAM-03)
        - Works through HTTP proxies and load balancers
        - Sufficient for unidirectional server→client streaming
        - No need for bidirectional communication
    
    Args:
        request: FastAPI request (contains user_id from auth middleware)
        chat_request: ChatRequest with message and optional conversation_id
        
    Returns:
        EventSourceResponse: SSE stream of tokens and tool events
    """
    # -- Extract authenticated user ID (set by AuthMiddleware) --
    user_id = request.state.user_id
    memory_service = ChatMemoryService()

    try:
        # -- Step 1: Create or load conversation --
        conversation_id = chat_request.conversation_id
        if not conversation_id:
            # Create a new conversation with the first message as title
            title = chat_request.message[:50] + ("..." if len(chat_request.message) > 50 else "")
            conversation_id = await memory_service.create_conversation(
                user_id=user_id,
                title=title
            )
            logger.info(f"Created new conversation: {conversation_id}")
        else:
            # Verify the conversation belongs to this user (defense in depth)
            conversation = await memory_service.get_conversation(conversation_id, user_id)
            if not conversation:
                raise HTTPException(status_code=404, detail="Conversation not found")

        # -- Step 2: Load chat history for agent memory (DB-02, DB-04) --
        history = await memory_service.get_messages(conversation_id, user_id)
        logger.info(f"Loaded {len(history)} messages for conversation {conversation_id}")

        # -- Step 3: Save the user message to Supabase (DB-01) --
        await memory_service.save_message(
            conversation_id=conversation_id,
            user_id=user_id,
            role="user",
            content=chat_request.message
        )

        # -- Step 4: Stream the agent response via SSE --
        async def event_generator():
            """
            Async generator that yields SSE events from the ReAct agent.
            
            Each event is a dict with:
                - event: Event type (token, tool_start, tool_end, error, done)
                - data: JSON string with event-specific payload
            """
            full_response = ""
            try:
                # Run the agent and stream events
                async for event in run_agent_stream(
                    message=chat_request.message,
                    history=history,
                    user_id=user_id,
                    conversation_id=conversation_id
                ):
                    event_type = event.get("type", "token")
                    
                    if event_type == "token":
                        # -- STREAM-01: Text token from the LLM --
                        content = event.get("content", "")
                        full_response += content
                        yield {
                            "event": "token",
                            "data": json.dumps({"content": content})
                        }
                    
                    elif event_type == "tool_start":
                        # -- STREAM-02: Tool invocation started --
                        tool_name = event.get("tool", "unknown")
                        message = event.get("message", f"Using {tool_name}...")
                        yield {
                            "event": "tool_start",
                            "data": json.dumps({
                                "tool": tool_name,
                                "message": message
                            })
                        }
                    
                    elif event_type == "tool_end":
                        # -- STREAM-02: Tool invocation completed --
                        tool_name = event.get("tool", "unknown")
                        yield {
                            "event": "tool_end",
                            "data": json.dumps({
                                "tool": tool_name,
                                "message": f"{tool_name} complete"
                            })
                        }
                    
                    elif event_type == "error":
                        # -- Error during agent execution --
                        yield {
                            "event": "error",
                            "data": json.dumps({
                                "message": event.get("message", "An error occurred")
                            })
                        }

                # -- Step 5: Save the complete assistant response (DB-01) --
                if full_response:
                    await memory_service.save_message(
                        conversation_id=conversation_id,
                        user_id=user_id,
                        role="assistant",
                        content=full_response
                    )

                # -- Signal stream completion --
                yield {
                    "event": "done",
                    "data": json.dumps({
                        "conversation_id": conversation_id,
                    })
                }

            except Exception as e:
                # Log error but send a friendly message to the client (API-02)
                logger.error(f"Stream error: {type(e).__name__}: {str(e)}")
                yield {
                    "event": "error",
                    "data": json.dumps({
                        "message": "An error occurred while generating the response. Please try again."
                    })
                }
                # Still signal completion so the frontend can clean up
                yield {
                    "event": "done",
                    "data": json.dumps({
                        "conversation_id": conversation_id,
                    })
                }

        # -- Return SSE response stream --
        return EventSourceResponse(
            event_generator(),
            media_type="text/event-stream"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat error: {type(e).__name__}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to process chat message"
        )


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(request: Request):
    """
    List all conversations for the authenticated user.
    
    Used by the sidebar to display the user's chat history.
    Returns conversations sorted by updated_at (most recent first).
    
    Args:
        request: FastAPI request (contains user_id from auth middleware)
        
    Returns:
        ConversationListResponse: List of conversations with metadata
    """
    user_id = request.state.user_id
    memory_service = ChatMemoryService()
    
    try:
        conversations = await memory_service.list_conversations(user_id)
        return ConversationListResponse(conversations=conversations)
    except Exception as e:
        logger.error(f"List conversations error: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Failed to load conversations")


@router.get("/conversations/{conversation_id}", response_model=ConversationHistoryResponse)
async def get_conversation_history(conversation_id: str, request: Request):
    """
    Get the full message history for a specific conversation (DB-02).
    
    Used when the user opens an existing conversation or refreshes the page.
    Only returns messages from conversations owned by the authenticated user
    (user isolation enforced at both application and database levels — DB-03).
    
    Args:
        conversation_id: UUID of the conversation
        request: FastAPI request (contains user_id from auth middleware)
        
    Returns:
        ConversationHistoryResponse: All messages in chronological order
    """
    user_id = request.state.user_id
    memory_service = ChatMemoryService()
    
    try:
        # Verify conversation belongs to user (application-level check)
        conversation = await memory_service.get_conversation(conversation_id, user_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        messages = await memory_service.get_messages(conversation_id, user_id)
        return ConversationHistoryResponse(
            conversation_id=conversation_id,
            messages=messages
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get history error: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Failed to load conversation history")


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, request: Request):
    """
    Delete a conversation and all its messages.
    
    Only the owner can delete their conversations (enforced by both
    application logic and Supabase RLS policies).
    
    Args:
        conversation_id: UUID of the conversation to delete
        request: FastAPI request (contains user_id from auth middleware)
        
    Returns:
        dict: {"status": "deleted"}
    """
    user_id = request.state.user_id
    memory_service = ChatMemoryService()
    
    try:
        # Verify ownership before deletion
        conversation = await memory_service.get_conversation(conversation_id, user_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        await memory_service.delete_conversation(conversation_id, user_id)
        logger.info(f"Deleted conversation: {conversation_id}")
        return {"status": "deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete conversation error: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Failed to delete conversation")
