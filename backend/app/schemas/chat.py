"""
=============================================================================
Chat Schemas — Request/Response models for chat endpoints
=============================================================================

Defines data contracts for the /chat endpoints including:
    - Chat message submission (ChatRequest)
    - Streaming SSE event types (StreamEvent)
    - Conversation and message models (for Supabase persistence)

SSE Event Types (sent during streaming):
    - "token"      — A text chunk from the LLM response
    - "tool_start" — A tool invocation has begun (shows activity indicator)
    - "tool_end"   — A tool invocation has completed (with results)
    - "error"      — An error occurred during processing
    - "done"       — Stream is complete; final message available
=============================================================================
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ChatRequest(BaseModel):
    """
    Request body for POST /chat/stream.
    
    The frontend sends this when the user submits a message.
    conversation_id is optional — if omitted, a new conversation is created.
    """
    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="The user's chat message"
    )
    conversation_id: Optional[str] = Field(
        default=None,
        description="Existing conversation UUID (omit to create a new conversation)"
    )


class MessageSchema(BaseModel):
    """
    Schema for a single chat message (matches Supabase messages table).
    
    Used for:
    - Returning conversation history
    - Saving messages to Supabase
    """
    id: Optional[str] = None
    conversation_id: str
    user_id: str
    role: str = Field(
        ...,
        description="Message role: 'user', 'assistant', 'system', or 'tool'"
    )
    content: str
    tool_name: Optional[str] = None
    tool_metadata: Optional[dict] = None
    created_at: Optional[datetime] = None


class ConversationSchema(BaseModel):
    """
    Schema for a conversation (matches Supabase conversations table).
    
    Used for:
    - Listing conversations in the sidebar
    - Creating new conversations
    """
    id: Optional[str] = None
    user_id: str
    title: str = "New Chat"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ConversationListResponse(BaseModel):
    """Response containing a list of conversations for the sidebar."""
    conversations: List[ConversationSchema]


class ConversationHistoryResponse(BaseModel):
    """Response containing the full message history for a conversation."""
    conversation_id: str
    messages: List[MessageSchema]
