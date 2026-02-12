/**
 * =============================================================================
 * Chat Store — Zustand state management for chat functionality
 * =============================================================================
 *
 * Manages the entire chat state including:
 *   - Conversation list (sidebar)
 *   - Active conversation and its messages
 *   - Streaming state (current response, tool activities)
 *   - Message sending with SSE streaming
 *
 * Streaming flow:
 *   1. User types a message and presses send
 *   2. sendMessage() is called → optimistic UI update (shows user message)
 *   3. SSE stream starts → tokens arrive incrementally (STREAM-01)
 *   4. Tool events arrive → UI shows activity indicators (STREAM-02)
 *   5. "done" event → finalize message, refresh conversations
 *
 * Memory restoration (DB-02):
 *   - loadConversationHistory() fetches messages from Supabase
 *   - Called when user selects a conversation or refreshes the page
 *
 * Reconnect safety (STREAM-03):
 *   - On refresh, conversation is loaded from Supabase (not from stream)
 *   - No duplicate messages because stream state is ephemeral
 *
 * Usage:
 *   const { messages, sendMessage, isStreaming, toolActivities } = useChatStore();
 * =============================================================================
 */

import { create } from "zustand";
import {
  fetchConversations,
  fetchConversationHistory,
  deleteConversation as apiDeleteConversation,
} from "../api/chat";
import { streamChat } from "../utils/sse";
import { AUTH_TOKEN_KEY } from "../utils/constants";
import type { Message, Conversation, ToolActivity } from "../types";

/**
 * Chat store state and actions interface.
 */
interface ChatState {
  /** List of all conversations for the sidebar */
  conversations: Conversation[];
  /** Currently active conversation ID */
  activeConversationId: string | null;
  /** Messages in the active conversation */
  messages: Message[];
  /** Whether a response is currently being streamed */
  isStreaming: boolean;
  /** Content being accumulated during streaming */
  streamingContent: string;
  /** Active tool indicators (shown during streaming) */
  toolActivities: ToolActivity[];
  /** Whether conversations are being loaded */
  isLoadingConversations: boolean;
  /** Whether messages are being loaded */
  isLoadingMessages: boolean;
  /** Error message */
  error: string | null;
  /** AbortController for cancelling the current stream */
  _abortController: AbortController | null;

  // -- Actions --

  /** Load all conversations for the sidebar */
  loadConversations: () => Promise<void>;

  /** Load message history for a conversation (DB-02) */
  loadConversationHistory: (conversationId: string) => Promise<void>;

  /** Send a message and stream the response */
  sendMessage: (message: string) => Promise<void>;

  /** Create a new conversation (clears current chat) */
  newConversation: () => void;

  /** Delete a conversation */
  deleteConversation: (conversationId: string) => Promise<void>;

  /** Cancel the current streaming response */
  cancelStream: () => void;

  /** Clear error */
  clearError: () => void;
}

/**
 * Zustand store for chat state and operations.
 */
export const useChatStore = create<ChatState>((set, get) => ({
  // -- Initial state --
  conversations: [],
  activeConversationId: null,
  messages: [],
  isStreaming: false,
  streamingContent: "",
  toolActivities: [],
  isLoadingConversations: false,
  isLoadingMessages: false,
  error: null,
  _abortController: null,

  // =========================================================================
  // Load conversations for sidebar
  // =========================================================================
  loadConversations: async () => {
    set({ isLoadingConversations: true });
    try {
      const response = await fetchConversations();
      set({
        conversations: response.conversations,
        isLoadingConversations: false,
      });
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Failed to load conversations";
      set({ error: message, isLoadingConversations: false });
    }
  },

  // =========================================================================
  // Load conversation history (DB-02)
  // =========================================================================
  loadConversationHistory: async (conversationId: string) => {
    set({
      isLoadingMessages: true,
      activeConversationId: conversationId,
      messages: [],
      streamingContent: "",
      toolActivities: [],
    });
    try {
      const response = await fetchConversationHistory(conversationId);
      set({
        messages: response.messages,
        isLoadingMessages: false,
      });
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Failed to load conversation";
      set({ error: message, isLoadingMessages: false });
    }
  },

  // =========================================================================
  // Send message and stream response (STREAM-01, STREAM-02)
  // =========================================================================
  sendMessage: async (message: string) => {
    const token = localStorage.getItem(AUTH_TOKEN_KEY);
    if (!token) {
      set({ error: "Not authenticated" });
      return;
    }

    const { activeConversationId } = get();

    // -- Optimistic UI update: immediately show the user's message --
    const userMessage: Message = {
      conversation_id: activeConversationId || "pending",
      user_id: "self",
      role: "user",
      content: message,
      created_at: new Date().toISOString(),
    };

    set((state) => ({
      messages: [...state.messages, userMessage],
      isStreaming: true,
      streamingContent: "",
      toolActivities: [],
      error: null,
    }));

    // -- Start SSE stream --
    const controller = streamChat(
      {
        message,
        conversation_id: activeConversationId || undefined,
      },
      token,
      {
        // -- Handle text tokens (STREAM-01) --
        // Each token is appended to streamingContent for incremental display
        onToken: (data) => {
          set((state) => ({
            streamingContent: state.streamingContent + data.content,
          }));
        },

        // -- Handle tool activity start (STREAM-02) --
        // Shows indicators like "Searching web…", "Fetching trends…"
        onToolStart: (data) => {
          set((state) => ({
            toolActivities: [
              ...state.toolActivities.filter((t) => t.tool !== data.tool),
              { tool: data.tool, message: data.message, isActive: true },
            ],
          }));
        },

        // -- Handle tool activity end --
        // Marks the tool as no longer active
        onToolEnd: (data) => {
          set((state) => ({
            toolActivities: state.toolActivities.map((t) =>
              t.tool === data.tool ? { ...t, isActive: false } : t
            ),
          }));
        },

        // -- Handle errors --
        onError: (data) => {
          set({
            error: data.message,
            isStreaming: false,
            _abortController: null,
          });
        },

        // -- Handle stream completion --
        // Finalize the assistant message and update conversation state
        onDone: (data) => {
          const { streamingContent } = get();

          // Create the final assistant message from accumulated content
          if (streamingContent) {
            const assistantMessage: Message = {
              conversation_id: data.conversation_id,
              user_id: "assistant",
              role: "assistant",
              content: streamingContent,
              created_at: new Date().toISOString(),
            };

            set((state) => ({
              messages: [...state.messages, assistantMessage],
              activeConversationId: data.conversation_id,
              isStreaming: false,
              streamingContent: "",
              toolActivities: [],
              _abortController: null,
            }));
          } else {
            set({
              activeConversationId: data.conversation_id,
              isStreaming: false,
              streamingContent: "",
              toolActivities: [],
              _abortController: null,
            });
          }

          // Refresh the conversation list (new conversation may have been created)
          get().loadConversations();
        },
      }
    );

    // Store the abort controller for stream cancellation
    set({ _abortController: controller });
  },

  // =========================================================================
  // New conversation
  // =========================================================================
  newConversation: () => {
    // Cancel any active stream
    get().cancelStream();

    set({
      activeConversationId: null,
      messages: [],
      streamingContent: "",
      toolActivities: [],
      error: null,
    });
  },

  // =========================================================================
  // Delete conversation
  // =========================================================================
  deleteConversation: async (conversationId: string) => {
    try {
      await apiDeleteConversation(conversationId);

      // Remove from local state
      set((state) => ({
        conversations: state.conversations.filter(
          (c) => c.id !== conversationId
        ),
        // If the deleted conversation was active, clear the chat
        ...(state.activeConversationId === conversationId
          ? {
              activeConversationId: null,
              messages: [],
              streamingContent: "",
            }
          : {}),
      }));
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Failed to delete conversation";
      set({ error: message });
    }
  },

  // =========================================================================
  // Cancel stream
  // =========================================================================
  cancelStream: () => {
    const { _abortController } = get();
    if (_abortController) {
      _abortController.abort();
      set({
        isStreaming: false,
        _abortController: null,
        toolActivities: [],
      });
    }
  },

  // =========================================================================
  // Clear error
  // =========================================================================
  clearError: () => set({ error: null }),
}));
