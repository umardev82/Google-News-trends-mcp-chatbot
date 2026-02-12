-- =============================================================================
-- Supabase Database Schema — Chat Memory Persistence
--
-- This schema creates the tables needed for conversation and message storage.
-- Run this SQL in your Supabase SQL Editor (Dashboard → SQL Editor → New Query).
--
-- Tables:
--   1. conversations — Tracks chat sessions per user
--   2. messages      — Stores individual messages within conversations
--
-- Security:
--   Row Level Security (RLS) is enabled on both tables.
--   Policies ensure users can ONLY access their own data (DB-03 requirement).
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Table: conversations
-- Purpose: Groups messages into named chat sessions per user.
-- Fields:
--   id         — UUID primary key (auto-generated)
--   user_id    — References Supabase auth.users; owner of this conversation
--   title      — Display name for the conversation (auto-generated or user-set)
--   created_at — Timestamp when conversation was created
--   updated_at — Timestamp of last activity in this conversation
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    title TEXT NOT NULL DEFAULT 'New Chat',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Index for fast user-scoped conversation lookups
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);

-- ---------------------------------------------------------------------------
-- Table: messages
-- Purpose: Stores every message in a conversation (user, assistant, tool).
-- Fields:
--   id              — UUID primary key (auto-generated)
--   conversation_id — Foreign key to conversations table
--   user_id         — Owner of the message (for RLS enforcement)
--   role            — Message role: 'user', 'assistant', 'system', or 'tool'
--   content         — The actual message text content
--   tool_name       — Name of the tool invoked (NULL for non-tool messages)
--   tool_metadata   — JSON metadata from tool execution (NULL for non-tool messages)
--   created_at      — Timestamp when the message was created
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system', 'tool')),
    content TEXT NOT NULL,
    tool_name TEXT,
    tool_metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Index for fast message retrieval by conversation
CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id);
-- Index for chronological ordering within a conversation
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(conversation_id, created_at);

-- =============================================================================
-- Row Level Security (RLS) — Prevents cross-user data access (DB-03)
--
-- How it works:
--   auth.uid() returns the user ID from the JWT token in the request.
--   Policies below ensure that:
--     - Users can only SELECT/INSERT/UPDATE/DELETE their own conversations
--     - Users can only access messages belonging to their own conversations
--   This is enforced at the database level, providing defense-in-depth
--   even if application-level checks are bypassed.
-- =============================================================================

-- Enable RLS on conversations table
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;

-- Policy: Users can view only their own conversations
CREATE POLICY "Users can select own conversations"
    ON conversations FOR SELECT
    USING (auth.uid() = user_id);

-- Policy: Users can insert only their own conversations
CREATE POLICY "Users can insert own conversations"
    ON conversations FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- Policy: Users can update only their own conversations
CREATE POLICY "Users can update own conversations"
    ON conversations FOR UPDATE
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Policy: Users can delete only their own conversations
CREATE POLICY "Users can delete own conversations"
    ON conversations FOR DELETE
    USING (auth.uid() = user_id);

-- Enable RLS on messages table
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;

-- Policy: Users can view messages only in their own conversations
-- Uses a subquery to verify conversation ownership
CREATE POLICY "Users can select own messages"
    ON messages FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM conversations
            WHERE conversations.id = messages.conversation_id
            AND conversations.user_id = auth.uid()
        )
    );

-- Policy: Users can insert messages only into their own conversations
CREATE POLICY "Users can insert own messages"
    ON messages FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM conversations
            WHERE conversations.id = messages.conversation_id
            AND conversations.user_id = auth.uid()
        )
    );

-- Policy: Users can delete messages only from their own conversations
CREATE POLICY "Users can delete own messages"
    ON messages FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM conversations
            WHERE conversations.id = messages.conversation_id
            AND conversations.user_id = auth.uid()
        )
    );

-- =============================================================================
-- Auto-update trigger for conversations.updated_at
-- Keeps the updated_at timestamp current when messages are added.
-- =============================================================================
CREATE OR REPLACE FUNCTION update_conversation_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE conversations
    SET updated_at = now()
    WHERE id = NEW.conversation_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_conversation_timestamp
    AFTER INSERT ON messages
    FOR EACH ROW
    EXECUTE FUNCTION update_conversation_timestamp();
