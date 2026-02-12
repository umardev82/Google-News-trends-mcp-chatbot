/**
 * =============================================================================
 * Sidebar Component — Conversation list and navigation
 * =============================================================================
 *
 * Displays the conversation sidebar with:
 *   - "New Chat" button to start a fresh conversation
 *   - List of existing conversations (loaded from Supabase)
 *   - Active conversation highlighting
 *   - Delete conversation button
 *   - User info and logout button at the bottom
 *
 * The sidebar loads conversations on mount and refreshes after each message.
 *
 * Props:
 *   conversations — List of conversations to display
 *   activeId — Currently selected conversation ID
 *   onSelect — Called when a conversation is clicked
 *   onNew — Called when "New Chat" is clicked
 *   onDelete — Called when delete is clicked for a conversation
 *   userEmail — Current user's email (shown at bottom)
 *   onLogout — Called when logout is clicked
 *
 * Usage:
 *   <Sidebar
 *     conversations={conversations}
 *     activeId={activeConversationId}
 *     onSelect={(id) => loadConversation(id)}
 *     onNew={() => newConversation()}
 *     onDelete={(id) => deleteConversation(id)}
 *     userEmail="user@example.com"
 *     onLogout={() => logout()}
 *   />
 * =============================================================================
 */

import { MessageSquarePlus, Trash2, LogOut, MessageSquare } from "lucide-react";
import type { Conversation } from "../types";

interface SidebarProps {
  /** List of conversations to display */
  conversations: Conversation[];
  /** Currently active conversation ID (for highlighting) */
  activeId: string | null;
  /** Called when a conversation is selected */
  onSelect: (id: string) => void;
  /** Called when "New Chat" is clicked */
  onNew: () => void;
  /** Called when a conversation's delete button is clicked */
  onDelete: (id: string) => void;
  /** Current user's email (displayed at bottom) */
  userEmail: string;
  /** Called when logout is clicked */
  onLogout: () => void;
  /** Whether conversations are loading */
  isLoading: boolean;
}

/**
 * Sidebar component showing conversation list with management controls.
 */
export function Sidebar({
  conversations,
  activeId,
  onSelect,
  onNew,
  onDelete,
  userEmail,
  onLogout,
  isLoading,
}: SidebarProps) {
  return (
    <div className="w-64 bg-dark-900 border-r border-dark-800 flex flex-col h-full">
      {/* -- Header with New Chat button -- */}
      <div className="p-3 border-b border-dark-800">
        <button
          onClick={onNew}
          className="
            w-full flex items-center gap-2 px-3 py-2.5 rounded-lg
            bg-primary-600 hover:bg-primary-500
            text-white text-sm font-medium
            transition-colors
          "
        >
          <MessageSquarePlus className="w-4 h-4" />
          New Chat
        </button>
      </div>

      {/* -- Conversation list (scrollable) -- */}
      <div className="flex-1 overflow-y-auto py-2">
        {isLoading ? (
          // Loading skeleton
          <div className="px-3 space-y-2">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-10 bg-dark-800 rounded-lg animate-pulse"
              />
            ))}
          </div>
        ) : conversations.length === 0 ? (
          // Empty state
          <div className="px-3 py-8 text-center text-dark-500 text-sm">
            <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p>No conversations yet</p>
            <p className="text-xs mt-1">Start a new chat to begin</p>
          </div>
        ) : (
          // Conversation items
          <div className="px-2 space-y-0.5">
            {conversations.map((conv) => (
              <div
                key={conv.id}
                className={`
                  group flex items-center gap-2 px-3 py-2.5 rounded-lg cursor-pointer
                  ${
                    activeId === conv.id
                      ? "bg-dark-700 text-white"
                      : "text-dark-300 hover:bg-dark-800 hover:text-dark-100"
                  }
                  transition-colors
                `}
                onClick={() => onSelect(conv.id)}
              >
                {/* Conversation icon */}
                <MessageSquare className="w-4 h-4 flex-shrink-0 opacity-60" />

                {/* Conversation title (truncated) */}
                <span className="flex-1 truncate text-sm">
                  {conv.title}
                </span>

                {/* Delete button (shown on hover) */}
                <button
                  onClick={(e) => {
                    e.stopPropagation(); // Prevent selecting the conversation
                    onDelete(conv.id);
                  }}
                  className="
                    opacity-0 group-hover:opacity-100
                    p-1 rounded hover:bg-dark-600
                    text-dark-400 hover:text-red-400
                    transition-all
                  "
                  title="Delete conversation"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* -- User info and logout at bottom -- */}
      <div className="p-3 border-t border-dark-800">
        <div className="flex items-center gap-2">
          {/* User avatar */}
          <div className="w-8 h-8 rounded-full bg-primary-700 flex items-center justify-center flex-shrink-0">
            <span className="text-xs font-medium text-white">
              {userEmail.charAt(0).toUpperCase()}
            </span>
          </div>

          {/* Email (truncated) */}
          <span className="flex-1 text-sm text-dark-300 truncate">
            {userEmail}
          </span>

          {/* Logout button */}
          <button
            onClick={onLogout}
            className="
              p-1.5 rounded hover:bg-dark-800
              text-dark-400 hover:text-red-400
              transition-colors
            "
            title="Log out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
