/**
 * =============================================================================
 * TypeScript Type Definitions — Shared types for the frontend application
 * =============================================================================
 *
 * Defines all data structures used across the frontend:
 *   - Auth types (login/signup requests and responses)
 *   - Chat types (messages, conversations, streaming events)
 *   - API types (request/response contracts matching the backend schemas)
 *
 * These types mirror the backend Pydantic schemas to ensure type safety
 * across the API boundary.
 * =============================================================================
 */

// =============================================================================
// Authentication Types
// =============================================================================

/** Request body for POST /auth/signup */
export interface SignupRequest {
  email: string;
  password: string;
}

/** Request body for POST /auth/login */
export interface LoginRequest {
  email: string;
  password: string;
}

/** Response from successful authentication (signup or login) */
export interface AuthResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string;
}

/** Authenticated user information stored in client state */
export interface User {
  id: string;
  email: string;
  access_token: string;
}

// =============================================================================
// Chat & Conversation Types
// =============================================================================

/** A single chat message (matches backend MessageSchema) */
export interface Message {
  id?: string;
  conversation_id: string;
  user_id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  tool_name?: string;
  tool_metadata?: Record<string, unknown>;
  created_at?: string;
}

/** A conversation (matches backend ConversationSchema) */
export interface Conversation {
  id: string;
  user_id: string;
  title: string;
  created_at?: string;
  updated_at?: string;
}

/** Request body for POST /chat/stream */
export interface ChatRequest {
  message: string;
  conversation_id?: string;
}

/** Response from GET /chat/conversations */
export interface ConversationListResponse {
  conversations: Conversation[];
}

/** Response from GET /chat/conversations/:id */
export interface ConversationHistoryResponse {
  conversation_id: string;
  messages: Message[];
}

// =============================================================================
// SSE Streaming Event Types
// =============================================================================

/**
 * SSE events sent by the backend during chat streaming.
 *
 * Event types (STREAM-02):
 *   - "token"      — A text chunk from the LLM
 *   - "tool_start" — A tool invocation started (show activity indicator)
 *   - "tool_end"   — A tool invocation completed
 *   - "error"      — An error occurred
 *   - "done"       — Stream complete
 */
export type SSEEventType = "token" | "tool_start" | "tool_end" | "error" | "done";

/** Token event: contains a text chunk from the LLM */
export interface TokenEvent {
  content: string;
}

/** Tool start event: a tool invocation has begun */
export interface ToolStartEvent {
  tool: string;
  message: string;
}

/** Tool end event: a tool invocation has completed */
export interface ToolEndEvent {
  tool: string;
  message: string;
}

/** Error event: something went wrong during processing */
export interface ErrorEvent {
  message: string;
}

/** Done event: stream is complete */
export interface DoneEvent {
  conversation_id: string;
}

// =============================================================================
// UI State Types
// =============================================================================

/** Active tool indicator state (shown during streaming) */
export interface ToolActivity {
  tool: string;
  message: string;
  isActive: boolean;
}

/** Error state for displaying to the user */
export interface AppError {
  message: string;
  code?: number;
}
