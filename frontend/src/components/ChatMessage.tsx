/**
 * =============================================================================
 * ChatMessage Component — Renders a single chat message bubble
 * =============================================================================
 *
 * Displays chat messages with different styles based on the sender role:
 *   - User messages: Right-aligned, blue background
 *   - Assistant messages: Left-aligned, dark background, with markdown support
 *   - System/tool messages: Centered, muted style
 *
 * Features:
 *   - Markdown rendering for assistant responses (code blocks, lists, etc.)
 *   - Streaming indicator (blinking cursor) for in-progress responses
 *   - Responsive layout that works on mobile and desktop
 *
 * Props:
 *   message — The message object to render
 *   isStreaming — Whether this message is currently being streamed
 *
 * Usage:
 *   <ChatMessage message={msg} />
 *   <ChatMessage message={streamingMsg} isStreaming={true} />
 * =============================================================================
 */

import ReactMarkdown from "react-markdown";
import { Bot, User } from "lucide-react";
import type { Message } from "../types";

interface ChatMessageProps {
  /** The message to render */
  message: Message;
  /** Whether this message is still being streamed (shows cursor) */
  isStreaming?: boolean;
}

/**
 * Renders a single chat message with role-appropriate styling.
 *
 * User messages appear on the right with a blue theme.
 * Assistant messages appear on the left with markdown rendering.
 * A blinking cursor is shown for messages being streamed.
 */
export function ChatMessage({ message, isStreaming = false }: ChatMessageProps) {
  const isUser = message.role === "user";
  const isAssistant = message.role === "assistant";

  return (
    <div
      className={`flex gap-3 px-4 py-3 ${
        isUser ? "flex-row-reverse" : "flex-row"
      }`}
    >
      {/* Avatar icon */}
      <div
        className={`
          flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center
          ${isUser ? "bg-primary-600" : "bg-dark-700"}
        `}
      >
        {isUser ? (
          <User className="w-4 h-4 text-white" />
        ) : (
          <Bot className="w-4 h-4 text-primary-400" />
        )}
      </div>

      {/* Message content bubble */}
      <div
        className={`
          max-w-[75%] rounded-2xl px-4 py-2.5
          ${
            isUser
              ? "bg-primary-600 text-white rounded-tr-sm"
              : "bg-dark-800 text-dark-100 rounded-tl-sm"
          }
        `}
      >
        {/* Render assistant messages with Markdown support */}
        {isAssistant ? (
          <div className="prose prose-invert prose-sm max-w-none">
            <ReactMarkdown
              components={{
                // Custom styling for code blocks
                code({ className, children, ...props }) {
                  const isInline = !className;
                  if (isInline) {
                    return (
                      <code
                        className="bg-dark-900 px-1.5 py-0.5 rounded text-primary-300 text-xs"
                        {...props}
                      >
                        {children}
                      </code>
                    );
                  }
                  return (
                    <code
                      className={`block bg-dark-900 p-3 rounded-lg overflow-x-auto text-xs ${className}`}
                      {...props}
                    >
                      {children}
                    </code>
                  );
                },
                // Links open in new tab
                a({ children, ...props }) {
                  return (
                    <a
                      {...props}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-primary-400 hover:text-primary-300 underline"
                    >
                      {children}
                    </a>
                  );
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
            {/* Blinking cursor for streaming messages */}
            {isStreaming && (
              <span className="inline-block w-2 h-4 bg-primary-400 animate-blink ml-0.5" />
            )}
          </div>
        ) : (
          // Render user messages as plain text
          <p className="text-sm whitespace-pre-wrap">{message.content}</p>
        )}
      </div>
    </div>
  );
}
