"use client";

import { useEffect, useRef, useState } from "react";

import { ChatComposer } from "./chat-composer";
import type { ChatMessageRecord, DataSource } from "../lib/api";

type ChatThreadProps = {
  agentId: string;
  agentName: string;
  initialMessages: ChatMessageRecord[];
  initialSessionId?: string;
  source: DataSource;
};

type TranscriptMessage = ChatMessageRecord & {
  pending?: boolean;
};

const timeFormatter = new Intl.DateTimeFormat("zh-CN", {
  month: "numeric",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

function formatChatTime(value: string): string {
  return timeFormatter.format(new Date(value));
}

function buildLocalMessage(
  id: string,
  role: "user" | "assistant",
  content: string,
  timestamp: string,
): TranscriptMessage {
  return {
    id,
    session_id: "pending",
    role,
    content,
    created_at: timestamp,
    pending: true,
  };
}

export function ChatThread({
  agentId,
  agentName,
  initialMessages,
  initialSessionId,
  source,
}: ChatThreadProps) {
  const [messages, setMessages] = useState<TranscriptMessage[]>(initialMessages);
  const [activeSessionId, setActiveSessionId] = useState(initialSessionId);
  const pendingIdsRef = useRef<{ userId: string; assistantId: string } | null>(null);

  useEffect(() => {
    setMessages(initialMessages);
    setActiveSessionId(initialSessionId);
    pendingIdsRef.current = null;
  }, [initialMessages, initialSessionId]);

  function handleStreamStart(userMessage: string) {
    const timestamp = new Date().toISOString();
    const seed = `${Date.now()}`;
    const pendingIds = {
      userId: `pending-user-${seed}`,
      assistantId: `pending-assistant-${seed}`,
    };
    pendingIdsRef.current = pendingIds;

    setMessages((current) => [
      ...current,
      buildLocalMessage(pendingIds.userId, "user", userMessage, timestamp),
      buildLocalMessage(pendingIds.assistantId, "assistant", "", timestamp),
    ]);
  }

  function handleStreamDelta(delta: string) {
    if (!delta || !pendingIdsRef.current) {
      return;
    }

    setMessages((current) =>
      current.map((message) =>
        message.id === pendingIdsRef.current?.assistantId
          ? {
              ...message,
              content: `${message.content}${delta}`,
            }
          : message,
      ),
    );
  }

  function handleStreamComplete(payload: { session_id: string; assistant_message: string }) {
    setActiveSessionId(payload.session_id);

    if (!pendingIdsRef.current) {
      return;
    }

    const pendingUserId = pendingIdsRef.current.userId;
    const pendingAssistantId = pendingIdsRef.current.assistantId;
    setMessages((current) =>
      current.map((message) =>
        message.id === pendingAssistantId
          ? {
              ...message,
              session_id: payload.session_id,
              content: payload.assistant_message,
              pending: false,
            }
          : message.id === pendingUserId
            ? {
                ...message,
                session_id: payload.session_id,
                pending: false,
              }
            : message,
      ),
    );
    pendingIdsRef.current = null;
  }

  function handleStreamError() {
    if (!pendingIdsRef.current) {
      return;
    }

    const pendingIds = pendingIdsRef.current;
    setMessages((current) =>
      current.filter((message) => message.id !== pendingIds.userId && message.id !== pendingIds.assistantId),
    );
    pendingIdsRef.current = null;
  }

  if (messages.length === 0) {
    return (
      <>
        <div className="empty-state">
          <h4>还没有对谈记录</h4>
          <p>先写下第一句，系统会从这里开始创建一个新的会话档案。</p>
        </div>
        <ChatComposer
          agentId={agentId}
          sessionId={activeSessionId}
          source={source}
          onStreamStart={handleStreamStart}
          onStreamDelta={handleStreamDelta}
          onStreamComplete={handleStreamComplete}
          onStreamError={handleStreamError}
        />
      </>
    );
  }

  return (
    <>
      <div className="transcript-list">
        {messages.map((message) => {
          const isAssistant = message.role === "assistant";
          return (
            <article
              key={message.id}
              className={`transcript-entry${isAssistant ? " transcript-entry-assistant" : " transcript-entry-user"}${message.pending ? " transcript-entry-pending" : ""}`}
            >
              <div className="transcript-meta">
                <strong className="transcript-label">{isAssistant ? agentName : "你"}</strong>
                <span className="transcript-time">
                  {formatChatTime(message.created_at)}
                  {message.pending ? " · 正在写入" : ""}
                </span>
              </div>
              <p className="transcript-content">
                {message.content || (message.pending && isAssistant ? "正在整理她的回应..." : "")}
              </p>
            </article>
          );
        })}
      </div>

      <ChatComposer
        agentId={agentId}
        sessionId={activeSessionId}
        source={source}
        onStreamStart={handleStreamStart}
        onStreamDelta={handleStreamDelta}
        onStreamComplete={handleStreamComplete}
        onStreamError={handleStreamError}
      />
    </>
  );
}
