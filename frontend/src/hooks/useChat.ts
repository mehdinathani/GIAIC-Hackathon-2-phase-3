"use client";

import { useState, useEffect, useCallback } from "react";
import {
  sendChatMessage,
  getChatHistory,
  ChatMessage,
  ToolCallResult,
} from "@/lib/api";

interface UseChatReturn {
  messages: ChatMessage[];
  loading: boolean;
  error: string | null;
  sendMessage: (text: string) => Promise<void>;
}

export function useChat(): UseChatReturn {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load history on mount
  useEffect(() => {
    async function loadHistory() {
      try {
        const data = await getChatHistory(50);
        setMessages(data.messages);
      } catch {
        // Silently fail on history load — user can still chat
      }
    }
    loadHistory();
  }, []);

  const sendMessage = useCallback(async (text: string) => {
    setError(null);
    setLoading(true);

    // Optimistically add user message
    const userMsg: ChatMessage = {
      id: Date.now(),
      role: "user",
      content: text,
      tool_calls_made: null,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);

    try {
      const response = await sendChatMessage(text);
      // Add assistant message
      const assistantMsg: ChatMessage = {
        id: Date.now() + 1,
        role: "assistant",
        content: response.reply,
        tool_calls_made: response.tool_calls_made.length > 0
          ? response.tool_calls_made
          : null,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setLoading(false);
    }
  }, []);

  return { messages, loading, error, sendMessage };
}
