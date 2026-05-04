"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { streamChatMessage, type ChatStreamResult, type DataSource } from "../lib/api";

type ChatComposerProps = {
  agentId: string;
  sessionId?: string;
  source: DataSource;
  onStreamStart?: (message: string) => void;
  onStreamDelta?: (delta: string) => void;
  onStreamComplete?: (payload: ChatStreamResult) => void;
  onStreamError?: () => void;
};

export function ChatComposer({
  agentId,
  sessionId,
  source,
  onStreamStart,
  onStreamDelta,
  onStreamComplete,
  onStreamError,
}: ChatComposerProps) {
  const router = useRouter();
  const draftStorageKey = `about-her:chat-draft:${agentId}:${sessionId ?? "new"}`;
  const [message, setMessage] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [draftReady, setDraftReady] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);

  useEffect(() => {
    const storedDraft = window.localStorage.getItem(draftStorageKey);
    if (storedDraft) {
      setMessage(storedDraft);
    }
    setDraftReady(true);
  }, [draftStorageKey]);

  useEffect(() => {
    if (!draftReady) {
      return;
    }

    if (message.trim()) {
      window.localStorage.setItem(draftStorageKey, message);
      return;
    }

    window.localStorage.removeItem(draftStorageKey);
  }, [draftReady, draftStorageKey, message]);

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = message.trim();
    if (!trimmed) {
      return;
    }

    if (source !== "live") {
      setFeedback("当前是演示数据模式。等后端服务连上后，这里会把对话真正写入会话记录。");
      return;
    }

    setFeedback(null);
    setIsStreaming(true);
    onStreamStart?.(trimmed);
    window.localStorage.removeItem(draftStorageKey);
    setMessage("");

    void (async () => {
      try {
        const response = await streamChatMessage(
          {
            agentId,
            message: trimmed,
            sessionId,
          },
          {
            onDelta: (delta) => {
              onStreamDelta?.(delta);
            },
          },
        );
        onStreamComplete?.(response);
        router.replace(`/chat/${agentId}?session=${response.session_id}`);
        router.refresh();
      } catch (error) {
        onStreamError?.();
        setFeedback(error instanceof Error ? error.message : "发送失败，请稍后再试。");
      } finally {
        setIsStreaming(false);
      }
    })();
  }

  function handleComposerKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      const submitButton = event.currentTarget.form?.querySelector<HTMLButtonElement>('button[type="submit"]');
      submitButton?.click();
    }
  }

  return (
    <form className="composer-form" onSubmit={handleSubmit}>
      <label className="composer-label" htmlFor="message">
        继续这段对谈
      </label>
      <textarea
        id="message"
        className="composer-textarea"
        name="message"
        rows={4}
        placeholder="例如：今天我又想到她在海边会突然安静下来的样子。"
        value={message}
        onChange={(event) => setMessage(event.target.value)}
        onKeyDown={handleComposerKeyDown}
      />

      {feedback ? (
        <div className="feedback-banner feedback-banner-strong" role="status">
          {feedback}
        </div>
      ) : null}

      <div className="composer-actions">
        <div className="composer-meta">
          <p className="composer-hint">
            这里更像写下一段继续发生的对谈，而不是向机器人下指令。
          </p>
          <div className="composer-status-row">
            <span className="draft-pill">{message.trim() ? "草稿已暂存在本地" : "输入时会自动保留草稿"}</span>
            <span className="composer-shortcut">Ctrl / Cmd + Enter 发送</span>
          </div>
        </div>
        <button className="primary-button" type="submit" disabled={isStreaming || !message.trim()}>
          {isStreaming ? "正在生成..." : "写入这段对话"}
        </button>
      </div>
    </form>
  );
}
