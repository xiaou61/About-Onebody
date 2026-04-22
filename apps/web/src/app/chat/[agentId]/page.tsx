import { ChatComposer } from "../../../components/chat-composer";
import { ChatInsightsPanel } from "../../../components/chat-insights-panel";
import { WorkspaceFrame } from "../../../components/workspace-frame";
import {
  getAgentChatWorkspace,
  getModeLabel,
  getStatusLabel,
  type ChatMessageRecord,
} from "../../../lib/api";

type ChatPageProps = {
  params: Promise<{ agentId: string }>;
  searchParams?: Promise<{ session?: string }>;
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

function renderTranscript(messages: ChatMessageRecord[], agentName: string) {
  if (messages.length === 0) {
    return (
      <div className="empty-state">
        <h4>还没有对谈记录</h4>
        <p>先写下第一句，系统会从这里开始创建一个新的会话档案。</p>
      </div>
    );
  }

  return (
    <div className="transcript-list">
      {messages.map((message) => {
        const isAssistant = message.role === "assistant";
        return (
          <article
            key={message.id}
            className={`transcript-entry${isAssistant ? " transcript-entry-assistant" : " transcript-entry-user"}`}
          >
            <div className="transcript-meta">
              <strong className="transcript-label">{isAssistant ? agentName : "你"}</strong>
              <span className="transcript-time">{formatChatTime(message.created_at)}</span>
            </div>
            <p className="transcript-content">{message.content}</p>
          </article>
        );
      })}
    </div>
  );
}

export default async function ChatPage({ params, searchParams }: ChatPageProps) {
  const { agentId } = await params;
  const resolvedSearchParams = searchParams ? await searchParams : undefined;
  const workspace = await getAgentChatWorkspace(agentId, resolvedSearchParams?.session);
  const activeSession =
    workspace.sessions.find((item) => item.id === workspace.activeSessionId) ?? workspace.sessions[0];

  return (
    <WorkspaceFrame
      eyebrow="Conversation Room"
      title={workspace.agent.name}
      description="让对话看起来像一本持续写下去的对谈记录，而不是即时问答机器人。"
      source={workspace.source}
      navItems={[
        { href: "/", label: "返回工作台" },
        { href: "/agents", label: "返回分身列表" },
        { href: "#transcript", label: "当前记录" },
        { href: "#insights", label: "记忆侧栏" },
      ]}
      compactRail
    >
      <header className="panel chat-hero">
        <div className="chat-hero-copy">
          <p className="eyebrow">Conversation</p>
          <h2 className="hero-title">每个分身都应该有自己的对谈手稿，而不是一串难以回看的消息流。</h2>
          <p className="hero-copy">
            当前版本是 <strong>{getModeLabel(workspace.agent.mode)}</strong> 取向，
            状态为 <strong>{getStatusLabel(workspace.agent.status)}</strong>。
            它绑定的人格基座是 {workspace.personaCore?.name ?? "未命名基座"}，
            所以会共享同一份历史来源，但保留独立的会话演化。
          </p>
        </div>

        <div className="chat-hero-note">
          <p className="eyebrow">Persona Note</p>
          <p>{workspace.personaCore?.summary ?? "这个版本会从已有记忆与当下关系状态里重新组织回答。"}
          </p>
        </div>
      </header>

      <section className="summary-strip" aria-label="Conversation summary">
        <article className="summary-tile panel">
          <span className="summary-number">{workspace.sessions.length}</span>
          <span className="summary-label">会话页数</span>
        </article>
        <article className="summary-tile panel">
          <span className="summary-number">{workspace.messages.length}</span>
          <span className="summary-label">当前段落</span>
        </article>
        <article className="summary-tile panel">
          <span className="summary-number">{workspace.context.memory_items.length}</span>
          <span className="summary-label">可见记忆</span>
        </article>
      </section>

      <section className="chat-layout">
        <aside className="panel session-panel">
          <div className="panel-header-row">
            <div>
              <p className="eyebrow">Sessions</p>
              <h3 className="panel-title">会话册</h3>
            </div>
            <a className="text-link" href={`/chat/${workspace.agent.id}`}>
              开新对谈
            </a>
          </div>

          <div className="session-list">
            {workspace.sessions.length === 0 ? (
              <div className="empty-state">
                <h4>还没有历史会话</h4>
                <p>第一段聊天会自动生成一页新的记录。</p>
              </div>
            ) : (
              workspace.sessions.map((session) => (
                <a
                  key={session.id}
                  className={`session-entry${session.id === activeSession?.id ? " session-entry-active" : ""}`}
                  href={`/chat/${workspace.agent.id}?session=${session.id}`}
                >
                  <strong>{session.title}</strong>
                  <span>{session.last_message_preview ?? "还没有内容摘要"}</span>
                  <small>
                    {session.message_count} 条记录
                    {session.last_message_at ? ` · ${formatChatTime(session.last_message_at)}` : ""}
                  </small>
                </a>
              ))
            )}
          </div>
        </aside>

        <section id="transcript" className="panel transcript-panel">
          <div className="panel-header-row">
            <div>
              <p className="eyebrow">Transcript</p>
              <h3 className="panel-title">{activeSession?.title ?? "开始新的对谈"}</h3>
            </div>
            {activeSession?.last_message_at ? (
              <span className="note-badge">最近更新于 {formatChatTime(activeSession.last_message_at)}</span>
            ) : null}
          </div>

          <div className="transcript-receipt">
            <div className="transcript-chip-row">
              <span className="filter-chip filter-chip-static">取向 · {getModeLabel(workspace.agent.mode)}</span>
              <span className="filter-chip filter-chip-static">状态 · {getStatusLabel(workspace.agent.status)}</span>
              <span className="filter-chip filter-chip-static">基座 · {workspace.personaCore?.name ?? "未绑定"}</span>
            </div>
            <p className="transcript-receipt-copy">
              {workspace.context.profile_snapshot.summary}
            </p>
          </div>

          {renderTranscript(workspace.messages, workspace.agent.name)}

          <ChatComposer
            agentId={workspace.agent.id}
            sessionId={activeSession?.id}
            source={workspace.source}
          />
        </section>

        <section id="insights">
          <ChatInsightsPanel context={workspace.context} personaCore={workspace.personaCore} />
        </section>
      </section>
    </WorkspaceFrame>
  );
}
