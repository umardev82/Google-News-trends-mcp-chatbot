/**
 * =============================================================================
 * ChatPage — Main chat interface (STREAM-01, STREAM-02, STREAM-03)
 * =============================================================================
 *
 * The primary page of the application. Provides:
 *   - Sidebar with conversation list
 *   - Chat message display area (scrollable)
 *   - Streaming response with incremental token display (STREAM-01)
 *   - Tool activity indicators (STREAM-02)
 *   - Message input with send/stop buttons
 *   - Auto-scroll to newest messages
 *
 * Layout: [Sidebar | Chat Area]
 *   - Sidebar: 256px fixed width, conversation list
 *   - Chat Area: Flexible, messages + input
 *
 * Reconnect safety (STREAM-03):
 *   - On page refresh, conversations are loaded from Supabase
 *   - Active conversation messages are restored from database
 *   - No duplicate messages (stream state is ephemeral)
 *
 * Memory (DB-04):
 *   - Messages are saved to Supabase after each exchange
 *   - History is loaded into the agent for context continuity
 *   - User can ask "What's my name?" and the agent remembers
 * =============================================================================
 */

import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthStore } from "../state/authStore";
import { useChatStore } from "../state/chatStore";
import { Sidebar } from "../components/Sidebar";
import { ChatMessage } from "../components/ChatMessage";
import { ChatInput } from "../components/ChatInput";
import { ToolIndicator } from "../components/ToolIndicator";
import { Bot } from "lucide-react";
import type { Message } from "../types";

/**
 * Main chat page component.
 *
 * Manages the full chat experience: sidebar, messages, streaming, tools.
 */
export function ChatPage() {
  const navigate = useNavigate();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // -- Auth state --
  const { user, logout } = useAuthStore();

  // -- Chat state --
  const {
    conversations,
    activeConversationId,
    messages,
    isStreaming,
    streamingContent,
    toolActivities,
    isLoadingConversations,
    isLoadingMessages,
    error,
    loadConversations,
    loadConversationHistory,
    sendMessage,
    newConversation,
    deleteConversation,
    cancelStream,
    clearError,
  } = useChatStore();

  /**
   * Load conversations on mount (DB-02: restore on page reload).
   */
  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  /**
   * Auto-scroll to the bottom when new messages arrive or during streaming.
   * Uses smooth scrolling for a polished UX.
   */
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  /**
   * Handle logout: clear state and redirect to login.
   */
  const handleLogout = () => {
    cancelStream();
    logout();
    navigate("/login");
  };

  /**
   * Handle conversation selection from the sidebar.
   * Loads the conversation's message history from Supabase.
   */
  const handleSelectConversation = (id: string) => {
    if (id !== activeConversationId) {
      cancelStream();
      loadConversationHistory(id);
    }
  };

  /**
   * Build the streaming message object for display.
   * Shows the accumulated content as it arrives, with a blinking cursor.
   */
  const streamingMessage: Message | null =
    isStreaming && streamingContent
      ? {
          conversation_id: activeConversationId || "streaming",
          user_id: "assistant",
          role: "assistant",
          content: streamingContent,
        }
      : null;

  return (
    <div className="h-screen flex bg-dark-950">
      {/* -- Sidebar: conversation list -- */}
      <Sidebar
        conversations={conversations}
        activeId={activeConversationId}
        onSelect={handleSelectConversation}
        onNew={newConversation}
        onDelete={deleteConversation}
        userEmail={user?.email || ""}
        onLogout={handleLogout}
        isLoading={isLoadingConversations}
      />

      {/* -- Main chat area -- */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* -- Error banner -- */}
        {error && (
          <div className="bg-red-500/10 border-b border-red-500/20 px-4 py-2 flex items-center justify-between">
            <span className="text-red-400 text-sm">{error}</span>
            <button
              onClick={clearError}
              className="text-red-400 hover:text-red-300 text-sm underline"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* -- Messages area (scrollable) -- */}
        <div className="flex-1 overflow-y-auto">
          {isLoadingMessages ? (
            // Loading state
            <div className="flex items-center justify-center h-full">
              <div className="text-dark-400 text-sm">Loading messages…</div>
            </div>
          ) : messages.length === 0 && !streamingMessage ? (
            // Empty state (new conversation)
            <div className="flex items-center justify-center h-full">
              <div className="text-center max-w-md px-4">
                <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-dark-800 mb-4">
                  <Bot className="w-8 h-8 text-primary-400" />
                </div>
                <h2 className="text-xl font-semibold text-white mb-2">
                  How can I help you?
                </h2>
                <p className="text-dark-400 text-sm leading-relaxed">
                  I can search the web, check Google Trends, and answer your
                  questions. Try asking me about trending topics or searching
                  for information.
                </p>
                {/* Suggestion chips */}
                <div className="flex flex-wrap justify-center gap-2 mt-4">
                  {[
                    "What's trending on Google?",
                    "Search for LangChain agents",
                    "Check trends for AI",
                  ].map((suggestion) => (
                    <button
                      key={suggestion}
                      onClick={() => sendMessage(suggestion)}
                      className="
                        px-3 py-1.5 rounded-full text-xs
                        bg-dark-800 text-dark-300 hover:text-white
                        border border-dark-700 hover:border-dark-600
                        transition-colors
                      "
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            // Message list
            <div className="max-w-3xl mx-auto py-4">
              {/* Rendered messages from history */}
              {messages.map((msg, index) => (
                <ChatMessage key={msg.id || `msg-${index}`} message={msg} />
              ))}

              {/* Tool activity indicators (STREAM-02) */}
              <ToolIndicator activities={toolActivities} />

              {/* Streaming message (in-progress response) */}
              {streamingMessage && (
                <ChatMessage
                  message={streamingMessage}
                  isStreaming={true}
                />
              )}

              {/* Invisible element for auto-scroll target */}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* -- Chat input area -- */}
        <ChatInput
          onSend={sendMessage}
          isStreaming={isStreaming}
          onCancel={cancelStream}
        />
      </div>
    </div>
  );
}
