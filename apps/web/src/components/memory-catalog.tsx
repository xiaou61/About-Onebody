import {
  getMemoryStatusLabel,
  getMemoryTypeLabel,
  type AgentRecord,
  type MemoryRecord,
} from "../lib/api";

type MemoryCatalogProps = {
  items: MemoryRecord[];
  agents: AgentRecord[];
  emptyTitle?: string;
  emptyCopy?: string;
  returnHref?: string;
};

type CatalogEntry = {
  key: string;
  leadItem: MemoryRecord;
  kind: "shared" | "agent";
  scopeLabel: string;
  note: string;
  repeatCount: number;
  importance: number;
  confidence: number;
};

export type MemoryCatalogSection = {
  key: string;
  kind: "shared" | "agent";
  title: string;
  description: string;
  badge: string;
  entries: CatalogEntry[];
};

export type MemoryCatalogOverview = {
  sections: MemoryCatalogSection[];
  uniqueEntries: number;
  sharedUniqueCount: number;
  privateUniqueCount: number;
};

function toPercent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

function buildAgentMap(agents: AgentRecord[]): Map<string, AgentRecord> {
  return new Map(agents.map((agent) => [agent.id, agent]));
}

function getAgentLabel(agentId: string | null | undefined, agentMap: Map<string, AgentRecord>): string {
  if (!agentId) {
    return "基座共享";
  }

  return agentMap.get(agentId)?.name ?? "分身记忆";
}

function toSignature(item: MemoryRecord): string {
  const scopeKey = item.agent_id ? `agent:${item.agent_id}` : `shared:${item.persona_core_id ?? "global"}`;
  return [scopeKey, item.memory_type, item.summary.trim().toLowerCase()].join("::");
}

function compareEntries(left: CatalogEntry, right: CatalogEntry): number {
  if (right.importance !== left.importance) {
    return right.importance - left.importance;
  }

  return right.confidence - left.confidence;
}

export function buildMemoryCatalogOverview(
  items: MemoryRecord[],
  agents: AgentRecord[],
): MemoryCatalogOverview {
  const agentMap = buildAgentMap(agents);
  const groupedEntries = new Map<string, CatalogEntry>();

  for (const item of items) {
    const signature = toSignature(item);
    const existingEntry = groupedEntries.get(signature);

    if (!existingEntry) {
      groupedEntries.set(signature, {
        key: signature,
        leadItem: item,
        kind: item.agent_id ? "agent" : "shared",
        scopeLabel: getAgentLabel(item.agent_id, agentMap),
        note: item.agent_id
          ? "只属于这个分身的阶段性沉淀，会随着继续对话继续改写。"
          : "作为共享基座被长期保留，会参与多个版本的上下文组装。",
        repeatCount: 1,
        importance: item.importance,
        confidence: item.confidence,
      });
      continue;
    }

    const nextRepeatCount = existingEntry.repeatCount + 1;
    existingEntry.repeatCount = nextRepeatCount;
    existingEntry.importance =
      (existingEntry.importance * (nextRepeatCount - 1) + item.importance) / nextRepeatCount;
    existingEntry.confidence =
      (existingEntry.confidence * (nextRepeatCount - 1) + item.confidence) / nextRepeatCount;
  }

  const sharedEntries: CatalogEntry[] = [];
  const privateSections = new Map<string, CatalogEntry[]>();

  for (const entry of groupedEntries.values()) {
    if (entry.kind === "shared") {
      sharedEntries.push(entry);
      continue;
    }

    const sectionEntries = privateSections.get(entry.scopeLabel) ?? [];
    sectionEntries.push(entry);
    privateSections.set(entry.scopeLabel, sectionEntries);
  }

  sharedEntries.sort(compareEntries);
  for (const sectionEntries of privateSections.values()) {
    sectionEntries.sort(compareEntries);
  }

  const sections: MemoryCatalogSection[] = [];

  if (sharedEntries.length > 0) {
    sections.push({
      key: "shared-foundation",
      kind: "shared",
      title: "共享基座",
      description: "这些摘录更像人物档案里不会轻易移动的底稿，会被多个版本共同继承与引用。",
      badge:
        sharedEntries.length === items.length
          ? "当前结果全部属于共享记忆"
          : `${sharedEntries.length} 组共用底稿`,
      entries: sharedEntries,
    });
  }

  for (const [scopeLabel, entries] of privateSections.entries()) {
    sections.push({
      key: `agent-${scopeLabel}`,
      kind: "agent",
      title: scopeLabel,
      description: "这里只放这个分身在持续对话里长出来的阶段性沉淀，用来保留它自己的关系状态与说话方式。",
      badge: `${entries.length} 条私有记忆`,
      entries,
    });
  }

  return {
    sections,
    uniqueEntries: sharedEntries.length + Array.from(privateSections.values()).reduce((sum, value) => sum + value.length, 0),
    sharedUniqueCount: sharedEntries.length,
    privateUniqueCount: Array.from(privateSections.values()).reduce((sum, value) => sum + value.length, 0),
  };
}

export function MemoryCatalog({
  items,
  agents,
  emptyTitle = "还没有可见记忆",
  emptyCopy = "继续聊天或导入资料后，这里会开始出现可检索、可浏览的长期记忆摘录。",
  returnHref = "/memories",
}: MemoryCatalogProps) {
  if (items.length === 0) {
    return (
      <div className="empty-state">
        <h4>{emptyTitle}</h4>
        <p>{emptyCopy}</p>
      </div>
    );
  }

  const overview = buildMemoryCatalogOverview(items, agents);

  return (
    <div className="memory-atlas">
      {overview.sections.map((section) => (
        <section
          key={section.key}
          className={`memory-section memory-section-${section.kind}`}
          aria-label={section.title}
        >
          <header className="memory-section-header">
            <div>
              <p className="eyebrow">{section.kind === "shared" ? "Shared Foundation" : "Agent Margin"}</p>
              <h4 className="memory-section-title">{section.title}</h4>
              <p className="memory-section-copy">{section.description}</p>
            </div>
            <span className="note-badge">{section.badge}</span>
          </header>

          <div className="memory-grid">
            {section.entries.map((entry) => (
              <article
                key={entry.key}
                className={`memory-card memory-card-${entry.kind}`}
              >
                <div className="memory-card-top">
                  <span className="mode-pill">{getMemoryTypeLabel(entry.leadItem.memory_type)}</span>
                  <span className="status-pill">{entry.scopeLabel}</span>
                </div>

                <p className="memory-card-copy">{entry.leadItem.summary}</p>

                <div className="memory-card-note-row">
                  <span>{entry.note}</span>
                  {entry.repeatCount > 1 ? (
                    <span className="memory-card-repeat">已合并 {entry.repeatCount} 份同源摘录</span>
                  ) : null}
                </div>

                <div className="memory-card-meta">
                  <div>
                    <span>重要度</span>
                    <strong>{toPercent(entry.importance)}</strong>
                  </div>
                  <div>
                    <span>置信度</span>
                    <strong>{toPercent(entry.confidence)}</strong>
                  </div>
                </div>

                <div className="memory-card-footer">
                  <span className="memory-card-status">{getMemoryStatusLabel(entry.leadItem.status)}</span>
                  <a
                    className="text-link"
                    href={`/memories/${entry.leadItem.id}/edit?from=${encodeURIComponent(returnHref)}`}
                  >
                    去纠偏
                  </a>
                </div>
              </article>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
