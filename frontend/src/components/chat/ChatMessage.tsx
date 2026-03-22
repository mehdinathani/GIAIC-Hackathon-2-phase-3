"use client";

import { ChatMessage as ChatMessageType } from "@/lib/api";

interface ChatMessageProps {
  message: ChatMessageType;
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"} mb-4`}>
      <div
        className={`max-w-[80%] rounded-lg px-4 py-3 ${
          isUser
            ? "bg-blue-600 text-white"
            : "bg-gray-100 text-gray-900"
        }`}
      >
        <p className="whitespace-pre-wrap text-sm">{message.content}</p>

        {/* Tool call badges */}
        {message.tool_calls_made && message.tool_calls_made.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {message.tool_calls_made.map((tc, i) => (
              <span
                key={i}
                className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${
                  isUser
                    ? "bg-blue-500 text-blue-100"
                    : "bg-gray-200 text-gray-700"
                }`}
              >
                {tc.tool}
              </span>
            ))}
          </div>
        )}

        <p
          className={`mt-1 text-xs ${
            isUser ? "text-blue-200" : "text-gray-400"
          }`}
        >
          {new Date(message.created_at).toLocaleTimeString()}
        </p>
      </div>
    </div>
  );
}
