/**
 * =============================================================================
 * ChatInput Component — Message input area with send button
 * =============================================================================
 *
 * Provides the chat input at the bottom of the chat page:
 *   - Textarea that grows with content (auto-resize)
 *   - Send button (disabled while streaming)
 *   - Enter to send, Shift+Enter for new line
 *   - Stop button to cancel streaming response
 *
 * Props:
 *   onSend — Callback when the user sends a message
 *   isStreaming — Whether a response is currently being streamed
 *   onCancel — Callback to cancel the current stream
 *
 * Usage:
 *   <ChatInput
 *     onSend={(msg) => sendMessage(msg)}
 *     isStreaming={isStreaming}
 *     onCancel={cancelStream}
 *   />
 * =============================================================================
 */

import { useState, useRef, useEffect } from "react";
import { Send, Square } from "lucide-react";

interface ChatInputProps {
  /** Called when the user sends a message */
  onSend: (message: string) => void;
  /** Whether a response is currently being streamed */
  isStreaming: boolean;
  /** Called to cancel the current streaming response */
  onCancel: () => void;
}

/**
 * Chat input component with auto-resizing textarea and send/stop buttons.
 */
export function ChatInput({ onSend, isStreaming, onCancel }: ChatInputProps) {
  const [message, setMessage] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  /**
   * Auto-resize the textarea based on content.
   * Grows up to 200px, then scrolls.
   */
  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${Math.min(textarea.scrollHeight, 200)}px`;
    }
  }, [message]);

  /**
   * Handle form submission.
   * Trims the message and calls onSend if not empty.
   */
  const handleSubmit = () => {
    const trimmed = message.trim();
    if (trimmed && !isStreaming) {
      onSend(trimmed);
      setMessage("");
      // Reset textarea height after sending
      if (textareaRef.current) {
        textareaRef.current.style.height = "auto";
      }
    }
  };

  /**
   * Handle keyboard shortcuts.
   * Enter → Send message
   * Shift+Enter → New line
   */
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="border-t border-dark-800 bg-dark-900 px-4 py-3">
      <div className="max-w-3xl mx-auto flex items-end gap-3">
        {/* Auto-resizing textarea */}
        <textarea
          ref={textareaRef}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Type a message… (Enter to send, Shift+Enter for new line)"
          disabled={isStreaming}
          rows={1}
          className={`
            flex-1 resize-none rounded-xl px-4 py-3 text-sm
            bg-dark-800 text-dark-100 placeholder-dark-500
            border border-dark-700 focus:border-primary-500 focus:outline-none
            transition-colors disabled:opacity-50
          `}
        />

        {/* Send / Stop button */}
        {isStreaming ? (
          // Stop button (cancels the current stream)
          <button
            onClick={onCancel}
            className="
              flex-shrink-0 p-3 rounded-xl
              bg-red-600 hover:bg-red-500
              text-white transition-colors
            "
            title="Stop generating"
          >
            <Square className="w-4 h-4" />
          </button>
        ) : (
          // Send button
          <button
            onClick={handleSubmit}
            disabled={!message.trim()}
            className="
              flex-shrink-0 p-3 rounded-xl
              bg-primary-600 hover:bg-primary-500 disabled:bg-dark-700
              text-white disabled:text-dark-500
              transition-colors disabled:cursor-not-allowed
            "
            title="Send message"
          >
            <Send className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  );
}
