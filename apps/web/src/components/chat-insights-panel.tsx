import {
  getMemoryTypeLabel,
  type AgentContextRecord,
  type PersonaCoreOption,
} from "../lib/api";

type ChatInsightsPanelProps = {
  context: AgentContextRecord;
  personaCore?: PersonaCoreOption;
};

function clampPercent(value: number): number {
  return Math.max(0, Math.min(100, Math.round(value * 100)));
}

export function ChatInsightsPanel({ context, personaCore }: ChatInsightsPanelProps) {
  const trustPercent = clampPercent(context.relationship_state.trust);
  const intimacyPercent = clampPercent(context.relationship_state.intimacy);

  return (
    <aside className="panel insights-panel">
      <div className="panel-header-row">
        <div>
          <p className="eyebrow">Context Shelf</p>
          <h3 className="panel-title">关系与记忆</h3>
        </div>
        <span className="note-badge">{context.recent_turn_count} 条近况</span>
      </div>

      <section className="insight-card context-receipt-card">
        <p className="eyebrow">Session Receipt</p>
        <div className="memory-chip-row">
          <span className="filter-chip filter-chip-static">近况 · {context.recent_turn_count} 条</span>
          <span className="filter-chip filter-chip-static">长期记忆 · {context.profile_snapshot.memory_count} 条</span>
          <span className="filter-chip filter-chip-static">基座 · {personaCore?.name ?? "待补全"}</span>
        </div>
        <p className="insight-summary">
          这张侧栏更像页边批注：它只保留当前这段对谈真正会用到的关系状态、画像摘要和长期记忆摘录。
        </p>
      </section>

      <section className="insight-card">
        <p className="eyebrow">Relationship</p>
        <div className="meter-stack">
          <div className="meter-row">
            <div className="meter-copy">
              <strong>信任</strong>
              <span>{trustPercent}%</span>
            </div>
            <div className="meter-track">
              <span className="meter-fill" style={{ width: `${trustPercent}%` }} />
            </div>
          </div>

          <div className="meter-row">
            <div className="meter-copy">
              <strong>亲近</strong>
              <span>{intimacyPercent}%</span>
            </div>
            <div className="meter-track">
              <span className="meter-fill meter-fill-soft" style={{ width: `${intimacyPercent}%` }} />
            </div>
          </div>
        </div>
      </section>

      <section className="insight-card">
        <p className="eyebrow">Profile Snapshot</p>
        <p className="insight-summary">{context.profile_snapshot.summary}</p>
        <div className="insight-meta-row">
          <span>可见长期记忆</span>
          <strong>{context.profile_snapshot.memory_count} 条</strong>
        </div>
      </section>

      <section className="insight-card">
        <p className="eyebrow">Persona Margin</p>
        <p className="insight-summary">
          {personaCore?.summary ?? "当前这版分身会基于已有基座、最近关系状态和沉淀记忆重新组织表达。"}
        </p>
      </section>

      <section className="insight-card">
        <div className="panel-header-row">
          <div>
            <p className="eyebrow">Memory Ledger</p>
            <h4 className="insight-title">可见记忆摘录</h4>
          </div>
          <a className="text-link" href={`/memories?agent=${context.agent_id}`}>
            打开记忆页
          </a>
        </div>

        {context.memory_items.length === 0 ? (
          <div className="empty-state compact-empty">
            <h4>还没有沉淀出来的记忆</h4>
            <p>继续聊天或导入资料后，这里会开始出现能被长期检索的摘要条目。</p>
          </div>
        ) : (
          <div className="memory-ledger">
            {context.memory_items.map((item) => (
              <article key={item.id} className="memory-entry">
                <div className="memory-entry-top">
                  <span className="mode-pill">{getMemoryTypeLabel(item.memory_type)}</span>
                  <small>重要度 {Math.round(item.importance * 100)}%</small>
                </div>
                <p>{item.summary}</p>
              </article>
            ))}
          </div>
        )}
      </section>
    </aside>
  );
}
