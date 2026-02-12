/**
 * =============================================================================
 * SSE (Server-Sent Events) Client — Handles streaming chat responses
 * =============================================================================
 *
 * Provides a lightweight SSE client for consuming the backend's streaming
 * chat endpoint. Uses the native EventSource-like approach with fetch()
 * for better control over headers (EventSource doesn't support custom headers).
 *
 * Why custom SSE instead of EventSource:
 *   - EventSource doesn't support POST requests (we need to send message body)
 *   - EventSource doesn't support custom headers (we need Authorization)
 *   - Custom implementation gives us more control over error handling
 *
 * SSE Protocol:
 *   - Server sends events as: "event: <type>\ndata: <json>\n\n"
 *   - Client parses each event and calls the appropriate callback
 *   - Connection automatically closed on "done" event
 *
 * Reconnect safety (STREAM-03):
 *   - Each stream has a unique conversation_id
 *   - If the user refreshes, the conversation is loaded from Supabase
 *   - No duplicate messages because the stream is one-directional
 * =============================================================================
 */

import { API_BASE_URL, API_ENDPOINTS } from "./constants";
import type {
  ChatRequest,
  TokenEvent,
  ToolStartEvent,
  ToolEndEvent,
  ErrorEvent,
  DoneEvent,
} from "../types";

/**
 * Callbacks for handling SSE events during chat streaming.
 * Each callback is optional — only provide the ones you need.
 */
export interface SSECallbacks {
  /** Called for each text token from the LLM (STREAM-01) */
  onToken?: (data: TokenEvent) => void;
  /** Called when a tool starts executing (STREAM-02) */
  onToolStart?: (data: ToolStartEvent) => void;
  /** Called when a tool finishes executing */
  onToolEnd?: (data: ToolEndEvent) => void;
  /** Called when an error occurs during streaming */
  onError?: (data: ErrorEvent) => void;
  /** Called when the stream is complete */
  onDone?: (data: DoneEvent) => void;
}

/**
 * Send a chat message and consume the SSE stream from the backend.
 *
 * This function:
 * 1. Sends a POST request to /chat/stream with the message
 * 2. Reads the SSE response stream line by line
 * 3. Parses each SSE event and calls the appropriate callback
 * 4. Returns when the "done" event is received or the stream ends
 *
 * @param request - Chat message and optional conversation_id
 * @param token - JWT access token for authentication
 * @param callbacks - Event handler callbacks
 * @returns AbortController that can be used to cancel the stream
 *
 * @example
 * ```ts
 * const controller = streamChat(
 *   { message: "Hello!", conversation_id: "abc-123" },
 *   "jwt-token",
 *   {
 *     onToken: (data) => appendText(data.content),
 *     onToolStart: (data) => showIndicator(data.message),
 *     onDone: (data) => finishStream(data.conversation_id),
 *   }
 * );
 *
 * // To cancel the stream:
 * controller.abort();
 * ```
 */
export function streamChat(
  request: ChatRequest,
  token: string,
  callbacks: SSECallbacks
): AbortController {
  // AbortController allows the caller to cancel the stream (e.g., on unmount)
  const controller = new AbortController();

  // Start the async streaming process
  _consumeStream(request, token, callbacks, controller.signal).catch(
    (error) => {
      // Only report errors that aren't caused by intentional abort
      if (error.name !== "AbortError") {
        callbacks.onError?.({
          message: "Connection lost. Please try again.",
        });
      }
    }
  );

  return controller;
}

/**
 * Internal function that performs the actual fetch and stream consumption.
 *
 * Parses the SSE text protocol:
 *   event: token\n
 *   data: {"content": "Hello"}\n
 *   \n
 *
 * @param request - Chat request payload
 * @param token - JWT access token
 * @param callbacks - Event handlers
 * @param signal - AbortSignal for cancellation
 */
async function _consumeStream(
  request: ChatRequest,
  token: string,
  callbacks: SSECallbacks,
  signal: AbortSignal
): Promise<void> {
  // -- Send POST request to the streaming endpoint --
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.CHAT_STREAM}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(request),
    signal,
  });

  // -- Check for HTTP errors --
  if (!response.ok) {
    const errorText = await response.text();
    let errorMessage = "Failed to send message";
    try {
      const errorJson = JSON.parse(errorText);
      errorMessage = errorJson.detail || errorMessage;
    } catch {
      // Use default message if parsing fails
    }
    callbacks.onError?.({ message: errorMessage });
    return;
  }

  // -- Read the SSE stream --
  const reader = response.body?.getReader();
  if (!reader) {
    callbacks.onError?.({ message: "No response body" });
    return;
  }

  const decoder = new TextDecoder();
  let buffer = "";
  let currentEvent = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      // Append new data to the buffer
      buffer += decoder.decode(value, { stream: true });

      // Process complete lines from the buffer
      const lines = buffer.split("\n");
      // Keep the last incomplete line in the buffer
      buffer = lines.pop() || "";

      for (const line of lines) {
        const trimmed = line.trim();

        if (trimmed === "") {
          // Empty line = end of an SSE event block
          // Reset for the next event
          currentEvent = "";
          continue;
        }

        if (trimmed.startsWith("event:")) {
          // Parse the event type
          currentEvent = trimmed.slice(6).trim();
        } else if (trimmed.startsWith("data:")) {
          // Parse the event data
          const dataStr = trimmed.slice(5).trim();
          try {
            const data = JSON.parse(dataStr);
            _dispatchEvent(currentEvent, data, callbacks);
          } catch {
            // Skip malformed JSON data
          }
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

/**
 * Dispatch a parsed SSE event to the appropriate callback.
 *
 * @param eventType - The SSE event type (token, tool_start, etc.)
 * @param data - The parsed JSON data for the event
 * @param callbacks - Event handler callbacks
 */
function _dispatchEvent(
  eventType: string,
  data: unknown,
  callbacks: SSECallbacks
): void {
  switch (eventType) {
    case "token":
      callbacks.onToken?.(data as TokenEvent);
      break;
    case "tool_start":
      callbacks.onToolStart?.(data as ToolStartEvent);
      break;
    case "tool_end":
      callbacks.onToolEnd?.(data as ToolEndEvent);
      break;
    case "error":
      callbacks.onError?.(data as ErrorEvent);
      break;
    case "done":
      callbacks.onDone?.(data as DoneEvent);
      break;
    default:
      // Unknown event type — ignore gracefully
      break;
  }
}
