"use client";

import { useRef, useEffect } from "react";
import { ChatMessage as ChatMessageType } from "@/lib/api";
import { ChatMessage } from "./ChatMessage";
import { Loader2 } from "lucide-react";

interface ChatWindowProps {
  messages: ChatMessageType[];
  loading?: boolean;
}

export function ChatWindow({ messages, loading }: ChatWindowProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  return (
    <div className="flex-1 overflow-y-auto p-4">
      {messages.length === 0 && !loading && (
        <div className="flex h-full items-center justify-center text-gray-400">
          <div className="text-center">
            <p className="text-lg font-medium">AI Task Assistant</p>
            <p className="mt-1 text-sm">
              Ask me to create, find, update, or complete your tasks.
            </p>
          </div>
        </div>
      )}

      {messages.map((msg) => (
        <ChatMessage key={msg.id} message={msg} />
      ))}

      {loading && (
        <div className="flex justify-start mb-4">
          <div className="rounded-lg bg-gray-100 px-4 py-3">
            <Loader2 className="h-5 w-5 animate-spin text-gray-400" />
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
