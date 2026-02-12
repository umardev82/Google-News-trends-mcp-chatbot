/**
 * =============================================================================
 * Chat API — Conversation and message service functions
 * =============================================================================
 *
 * Provides functions for chat operations:
 *   - fetchConversations: List all user conversations (sidebar)
 *   - fetchConversationHistory: Load messages for a conversation (DB-02)
 *   - deleteConversation: Remove a conversation and its messages
 *
 * Note: Chat streaming is handled by the SSE client (sse.ts), not here.
 * This module handles the REST endpoints for conversation management.
 * =============================================================================
 */

import { apiClient } from "./client";
import { API_ENDPOINTS } from "../utils/constants";
import type {
  ConversationListResponse,
  ConversationHistoryResponse,
} from "../types";

/**
 * Fetch all conversations for the authenticated user.
 *
 * Used by the sidebar to display the conversation list.
 * Returns conversations sorted by most recently updated.
 *
 * @returns ConversationListResponse with array of conversations
 * @throws Error if the request fails (auth error, network error)
 */
export async function fetchConversations(): Promise<ConversationListResponse> {
  return apiClient.get<ConversationListResponse>(API_ENDPOINTS.CONVERSATIONS);
}

/**
 * Fetch the full message history for a specific conversation (DB-02).
 *
 * Used when:
 *   - User clicks on a conversation in the sidebar
 *   - Page is reloaded and conversation needs to be restored
 *
 * The backend enforces user isolation (DB-03): only the conversation
 * owner can access its messages.
 *
 * @param conversationId - UUID of the conversation
 * @returns ConversationHistoryResponse with messages in chronological order
 * @throws Error if conversation not found or access denied
 */
export async function fetchConversationHistory(
  conversationId: string
): Promise<ConversationHistoryResponse> {
  return apiClient.get<ConversationHistoryResponse>(
    API_ENDPOINTS.CONVERSATION_HISTORY(conversationId)
  );
}

/**
 * Delete a conversation and all its messages.
 *
 * The backend verifies ownership before deletion.
 * Messages are cascade-deleted by the database.
 *
 * @param conversationId - UUID of the conversation to delete
 * @returns Promise that resolves when deletion is complete
 * @throws Error if conversation not found or access denied
 */
export async function deleteConversation(
  conversationId: string
): Promise<void> {
  await apiClient.delete(
    API_ENDPOINTS.CONVERSATION_HISTORY(conversationId)
  );
}
