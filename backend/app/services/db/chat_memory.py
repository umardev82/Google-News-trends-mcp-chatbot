"""
=============================================================================
Chat Memory Service — Supabase persistence for conversations and messages
=============================================================================

Handles all database operations for chat memory:
    - Creating/listing/deleting conversations
    - Saving/retrieving messages
    - User isolation enforcement (DB-03)

This service uses the Supabase service client (bypasses RLS) but ALWAYS
filters by user_id in every query for defense in depth. RLS policies
in Supabase provide a second layer of protection at the database level.

Database tables (see supabase/schema.sql):
    - conversations: id, user_id, title, created_at, updated_at
    - messages: id, conversation_id, user_id, role, content, tool_name,
                tool_metadata, created_at

Test coverage:
    - DB-01: Messages saved with all required fields
    - DB-02: Chat history restored on page reload
    - DB-03: User isolation — users cannot see other users' data
    - DB-04: Agent remembers previous context within a conversation
=============================================================================
"""

from typing import List, Optional
from app.services.db.supabase_client import get_service_client
from app.schemas.chat import MessageSchema, ConversationSchema
from app.utils.logger import logger


class ChatMemoryService:
    """
    Service for managing chat conversations and messages in Supabase.
    
    All methods accept user_id and filter queries by it, ensuring
    user isolation even though the service client bypasses RLS.
    """

    def __init__(self):
        """Initialize with the Supabase service client."""
        self.client = get_service_client()

    # =========================================================================
    # Conversation Management
    # =========================================================================

    async def create_conversation(self, user_id: str, title: str = "New Chat") -> str:
        """
        Create a new conversation for the given user.

        Args:
            user_id: The authenticated user's UUID
            title: Display title for the conversation

        Returns:
            str: The UUID of the newly created conversation
        """
        response = self.client.table("conversations").insert({
            "user_id": user_id,
            "title": title
        }).execute()

        conversation_id = response.data[0]["id"]
        logger.info(f"Created conversation {conversation_id} for user {user_id}")
        return conversation_id

    async def get_conversation(
        self, conversation_id: str, user_id: str
    ) -> Optional[ConversationSchema]:
        """
        Get a specific conversation, ensuring it belongs to the user (DB-03).

        Args:
            conversation_id: UUID of the conversation
            user_id: The authenticated user's UUID (for ownership check)

        Returns:
            ConversationSchema if found and owned by user, None otherwise
        """
        response = (
            self.client.table("conversations")
            .select("*")
            .eq("id", conversation_id)
            .eq("user_id", user_id)  # DB-03: User isolation filter
            .execute()
        )

        if not response.data:
            return None

        row = response.data[0]
        return ConversationSchema(
            id=row["id"],
            user_id=row["user_id"],
            title=row["title"],
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )

    async def list_conversations(self, user_id: str) -> List[ConversationSchema]:
        """
        List all conversations for the given user, sorted by most recent.

        Args:
            user_id: The authenticated user's UUID

        Returns:
            List[ConversationSchema]: Conversations sorted by updated_at DESC
        """
        response = (
            self.client.table("conversations")
            .select("*")
            .eq("user_id", user_id)  # DB-03: Only this user's conversations
            .order("updated_at", desc=True)
            .execute()
        )

        return [
            ConversationSchema(
                id=row["id"],
                user_id=row["user_id"],
                title=row["title"],
                created_at=row.get("created_at"),
                updated_at=row.get("updated_at"),
            )
            for row in response.data
        ]

    async def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        """
        Delete a conversation and all its messages (cascade).

        Args:
            conversation_id: UUID of the conversation to delete
            user_id: The authenticated user's UUID (for ownership check)

        Returns:
            bool: True if deleted, False if not found
        """
        # Delete with user_id filter for safety (DB-03)
        response = (
            self.client.table("conversations")
            .delete()
            .eq("id", conversation_id)
            .eq("user_id", user_id)
            .execute()
        )

        deleted = len(response.data) > 0
        if deleted:
            logger.info(f"Deleted conversation {conversation_id}")
        return deleted

    # =========================================================================
    # Message Management
    # =========================================================================

    async def save_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str,
        tool_name: Optional[str] = None,
        tool_metadata: Optional[dict] = None,
    ) -> str:
        """
        Save a message to Supabase (DB-01).

        Stores the message with all required fields:
        user_id, conversation_id, role, content, timestamp.

        Args:
            conversation_id: UUID of the conversation
            user_id: The authenticated user's UUID
            role: Message role ('user', 'assistant', 'system', 'tool')
            content: The message text content
            tool_name: Optional tool name (for tool messages)
            tool_metadata: Optional tool execution metadata (JSON)

        Returns:
            str: The UUID of the saved message
        """
        message_data = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "role": role,
            "content": content,
        }

        # Add optional tool metadata if present
        if tool_name:
            message_data["tool_name"] = tool_name
        if tool_metadata:
            message_data["tool_metadata"] = tool_metadata

        response = self.client.table("messages").insert(message_data).execute()

        message_id = response.data[0]["id"]
        logger.info(
            f"Saved {role} message {message_id} in conversation {conversation_id}"
        )
        return message_id

    async def get_messages(
        self, conversation_id: str, user_id: str
    ) -> List[MessageSchema]:
        """
        Get all messages for a conversation in chronological order (DB-02).

        Used to:
        1. Restore chat history when the page is reloaded
        2. Load context into the agent for memory (DB-04)

        Args:
            conversation_id: UUID of the conversation
            user_id: The authenticated user's UUID (for ownership verification)

        Returns:
            List[MessageSchema]: Messages sorted by created_at ASC
        """
        # First verify the conversation belongs to the user (DB-03)
        conversation = await self.get_conversation(conversation_id, user_id)
        if not conversation:
            logger.warning(
                f"User {user_id} attempted to access conversation {conversation_id}"
            )
            return []

        response = (
            self.client.table("messages")
            .select("*")
            .eq("conversation_id", conversation_id)
            .order("created_at", desc=False)  # Chronological order
            .execute()
        )

        return [
            MessageSchema(
                id=row["id"],
                conversation_id=row["conversation_id"],
                user_id=row["user_id"],
                role=row["role"],
                content=row["content"],
                tool_name=row.get("tool_name"),
                tool_metadata=row.get("tool_metadata"),
                created_at=row.get("created_at"),
            )
            for row in response.data
        ]
