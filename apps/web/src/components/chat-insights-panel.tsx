import {
  getMemoryTypeLabel,
  type AgentContextRecord,
  type AgentRagPreviewRecord,
  type ChatGraphHistoryCheckpointRecord,
  type ChatGraphHistoryRecord,
  type PersonaCoreOption,
} from "../lib/api";
import { GraphTracePanel } from "./graph-trace-panel";

type ChatInsightsPanelProps = {
  context: AgentContextRecord;
  personaCore?: PersonaCoreOption;
  graphHistory?: ChatGraphHistoryRecord | null;
  ragPreview?: AgentRagPreviewRecord | null;
};

type TraceTone = "neutral" | "active" | "success";

type TraceDetailItem = {
  label: string;
  value: string;
};

type TraceStageCard = {
  key: string;
  label: string;
  value: string;
  note: string;
  tone: TraceTone;
};

type GraphStageMap = Record<string, Record<string, unknown>>;

const STATUS_LABELS: Record<string, string> = {
  runtime_loaded: "已载入运行时",
  memory_retrieved: "已完成记忆检索",
  context_assembled: "已组装上下文",
  response_generated: "已生成回复",
  persisted: "已写入会话",
  completed: "已完成",
  idle: "空闲",
  running: "执行中",
  unavailable: "暂无状态",
};

function clampPercent(value: number): number {
  return Math.max(0, Math.min(100, Math.round(value * 100)));
}

function formatTimestamp(value?: string | null): string {
  if (!value) {
    return "暂无时间";
  }

  return new Intl.DateTimeFormat("zh-CN", {
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  }).format(new Date(value));
}

function getCheckpointStatus(checkpoint: ChatGraphHistoryCheckpointRecord): string {
  if (typeof checkpoint.status === "string" && checkpoint.status.trim()) {
    return checkpoint.status;
  }

  const graphMeta = checkpoint.values.graph_meta;
  if (graphMeta && typeof graphMeta === "object" && "status" in graphMeta) {
    const value = graphMeta.status;
    if (typeof value === "string" && value.trim()) {
      return value;
    }
  }

  return checkpoint.next_nodes.length > 0 ? "running" : "idle";
}

function formatStatusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status.replaceAll("_", " ");
}

function getGraphMeta(checkpoint: ChatGraphHistoryCheckpointRecord): Record<string, unknown> {
  const graphMeta = checkpoint.values.graph_meta;
  return graphMeta && typeof graphMeta === "object" ? (graphMeta as Record<string, unknown>) : {};
}

function readStringValue(source: Record<string, unknown>, key: string): string | null {
  const value = source[key];
  return typeof value === "string" && value.trim() ? value : null;
}

function readBooleanValue(source: Record<string, unknown>, key: string): boolean | null {
  const value = source[key];
  return typeof value === "boolean" ? value : null;
}

function readNumberValue(source: Record<string, unknown>, key: string): number | null {
  const value = source[key];
  return typeof value === "number" ? value : null;
}

function readArrayCount(value: unknown): number | null {
  return Array.isArray(value) ? value.length : null;
}

function getGraphStages(checkpoint: ChatGraphHistoryCheckpointRecord): GraphStageMap {
  if (checkpoint.trace && Object.keys(checkpoint.trace.stages).length > 0) {
    return checkpoint.trace.stages;
  }

  const graphMeta = getGraphMeta(checkpoint);
  const stages = graphMeta.stages;
  if (!stages || typeof stages !== "object") {
    return {};
  }

  return Object.fromEntries(
    Object.entries(stages).filter(([, value]) => value && typeof value === "object"),
  ) as GraphStageMap;
}

function formatDuration(value: number | null): string | null {
  if (value === null) {
    return null;
  }

  if (value < 1) {
    return "<1 ms";
  }

  return `${value} ms`;
}

function hasReachedStatus(status: string, checkpoints: ChatGraphHistoryCheckpointRecord[], candidates: string[]): boolean {
  if (candidates.includes(status)) {
    return true;
  }

  return checkpoints.some((checkpoint) => candidates.includes(getCheckpointStatus(checkpoint)));
}

function getTraceTone(hasSignal: boolean, isLatestStage: boolean): TraceTone {
  if (hasSignal) {
    return "success";
  }

  if (isLatestStage) {
    return "active";
  }

  return "neutral";
}

function buildCurrentTraceHighlights(checkpoint: ChatGraphHistoryCheckpointRecord): TraceDetailItem[] {
  const graphMeta = getGraphMeta(checkpoint);
  const trace = checkpoint.trace;
  const highlights: TraceDetailItem[] = [];

  const memoryCount = readArrayCount(checkpoint.values.relevant_memories);
  if (memoryCount !== null) {
    highlights.push({ label: "Memory Recall", value: `${memoryCount} 条命中` });
  }

  const persistedMessages = readArrayCount(checkpoint.values.persisted_messages);
  if (persistedMessages !== null) {
    highlights.push({ label: "Persisted Turns", value: `${persistedMessages} 条写入` });
  }

  const reflectionEnqueued =
    typeof trace.reflection_enqueued === "boolean"
      ? trace.reflection_enqueued
      : readBooleanValue(graphMeta, "reflection_enqueued");
  if (reflectionEnqueued !== null) {
    highlights.push({ label: "Reflection", value: reflectionEnqueued ? "已入队" : "未触发" });
  }

  const reflectionStatus =
    typeof trace.reflection_status === "string" && trace.reflection_status.trim()
      ? trace.reflection_status
      : readStringValue(graphMeta, "reflection_status");
  if (reflectionStatus) {
    highlights.push({ label: "Reflection State", value: reflectionStatus });
  }

  return highlights.slice(0, 4);
}

function buildCheckpointDetails(checkpoint: ChatGraphHistoryCheckpointRecord): TraceDetailItem[] {
  const details: TraceDetailItem[] = [];
  const graphMeta = getGraphMeta(checkpoint);
  const stages = getGraphStages(checkpoint);
  const latestNode = readStringValue(graphMeta, "latest_node");
  const assistantMessage = checkpoint.values.assistant_message;
  const memoryCount = readArrayCount(checkpoint.values.relevant_memories);
  const reflectionResult = checkpoint.values.reflection_result;
  const latestStage = latestNode ? stages[latestNode] : undefined;

  if (latestNode) {
    details.push({ label: "节点", value: latestNode });
  }

  if (latestStage) {
    const durationMs = formatDuration(readNumberValue(latestStage, "duration_ms"));
    if (durationMs) {
      details.push({ label: "耗时", value: durationMs });
    }
  }

  if (memoryCount !== null) {
    details.push({ label: "检索命中", value: `${memoryCount} 条` });
  }

  if (assistantMessage && typeof assistantMessage === "string") {
    details.push({
      label: "回复草稿",
      value: assistantMessage.length > 56 ? `${assistantMessage.slice(0, 56)}...` : assistantMessage,
    });
  }

  if (reflectionResult && typeof reflectionResult === "object") {
    const durableMemories = readArrayCount((reflectionResult as Record<string, unknown>).durable_memories);
    if (durableMemories !== null) {
      details.push({ label: "反思沉淀", value: `${durableMemories} 条` });
    }
  }

  const persistedCounts = graphMeta.persisted_counts;
  if (persistedCounts && typeof persistedCounts === "object") {
    const memoryItems = (persistedCounts as Record<string, unknown>).memory_items;
    if (typeof memoryItems === "number") {
      details.push({ label: "导入写入", value: `${memoryItems} 条记忆` });
    }
  }

  return details.slice(0, 4);
}

function buildStageCards(
  latestCheckpoint: ChatGraphHistoryCheckpointRecord,
  checkpoints: ChatGraphHistoryCheckpointRecord[],
): TraceStageCard[] {
  const latestStatus = getCheckpointStatus(latestCheckpoint);
  const graphMeta = getGraphMeta(latestCheckpoint);
  const stages = Object.keys(latestCheckpoint.trace.stages).length > 0 ? latestCheckpoint.trace.stages : getGraphStages(latestCheckpoint);
  const retrievalStage = stages.retrieve_relevant_memory;
  const generationStage = stages.generate_response;
  const persistenceStage = stages.persist_session_turn;
  const reflectionStage = stages.enqueue_reflection;
  const memoryCount = readArrayCount(latestCheckpoint.values.relevant_memories);
  const persistedMessages = readArrayCount(latestCheckpoint.values.persisted_messages);
  const reflectionResult =
    latestCheckpoint.values.reflection_result && typeof latestCheckpoint.values.reflection_result === "object"
      ? (latestCheckpoint.values.reflection_result as Record<string, unknown>)
      : null;
  const durableMemoryCount = reflectionResult ? readArrayCount(reflectionResult.durable_memories) : null;
  const reflectionStatus =
    typeof latestCheckpoint.trace.reflection_status === "string" && latestCheckpoint.trace.reflection_status.trim()
      ? latestCheckpoint.trace.reflection_status
      : readStringValue(graphMeta, "reflection_status");
  const reflectionEnqueued =
    typeof latestCheckpoint.trace.reflection_enqueued === "boolean"
      ? latestCheckpoint.trace.reflection_enqueued
      : readBooleanValue(graphMeta, "reflection_enqueued");

  const retrievalReached = hasReachedStatus(latestStatus, checkpoints, [
    "memory_retrieved",
    "context_assembled",
    "response_generated",
    "persisted",
    "completed",
  ]);
  const generationReached = hasReachedStatus(latestStatus, checkpoints, [
    "response_generated",
    "persisted",
    "completed",
  ]);
  const persistenceReached = hasReachedStatus(latestStatus, checkpoints, ["persisted", "completed"]);
  const reflectionReached = Boolean(reflectionStatus || reflectionEnqueued || durableMemoryCount !== null);
  const retrievalDuration = formatDuration(
    retrievalStage ? readNumberValue(retrievalStage, "duration_ms") : null,
  );
  const generationDuration = formatDuration(
    generationStage ? readNumberValue(generationStage, "duration_ms") : null,
  );
  const persistenceDuration = formatDuration(
    persistenceStage ? readNumberValue(persistenceStage, "duration_ms") : null,
  );
  const reflectionDuration = formatDuration(
    reflectionStage ? readNumberValue(reflectionStage, "duration_ms") : null,
  );
  const retrievalHits = retrievalStage ? readNumberValue(retrievalStage, "memory_hits") : null;
  const stagePersistedMessages = persistenceStage ? readNumberValue(persistenceStage, "persisted_messages") : null;
  const stageDurableMemories = reflectionStage ? readNumberValue(reflectionStage, "durable_memories") : null;
  const stageReflectionStatus = reflectionStage ? readStringValue(reflectionStage, "reflection_status") : null;

  return [
    {
      key: "retrieval",
      label: "Retrieval",
      value:
        retrievalHits !== null
          ? `${retrievalHits} 条命中`
          : memoryCount !== null
            ? `${memoryCount} 条命中`
            : retrievalReached
              ? "已执行"
              : "等待触发",
      note: retrievalReached
        ? `已从长期记忆中取回上下文线索${retrievalDuration ? ` · ${retrievalDuration}` : ""}`
        : "这轮还没拿到可检索记忆",
      tone: getTraceTone(retrievalReached, latestStatus === "memory_retrieved"),
    },
    {
      key: "generation",
      label: "Generation",
      value:
        typeof latestCheckpoint.values.assistant_message === "string" ? "回复已生成" : generationReached ? "已执行" : "等待生成",
      note: generationReached
        ? `当前回复草稿已经产出${generationDuration ? ` · ${generationDuration}` : ""}`
        : "模型还没有给出本轮回复",
      tone: getTraceTone(generationReached, latestStatus === "response_generated"),
    },
    {
      key: "persistence",
      label: "Persistence",
      value:
        stagePersistedMessages !== null
          ? `${stagePersistedMessages} 条写入`
          : persistedMessages !== null
            ? `${persistedMessages} 条写入`
            : persistenceReached
              ? "已落库"
              : "尚未写入",
      note: persistenceReached
        ? `会话消息已经写入 session ledger${persistenceDuration ? ` · ${persistenceDuration}` : ""}`
        : "当前回复还没有形成可追溯会话记录",
      tone: getTraceTone(persistenceReached, latestStatus === "persisted"),
    },
    {
      key: "reflection",
      label: "Reflection",
      value:
        stageDurableMemories !== null
          ? `${stageDurableMemories} 条沉淀`
          : durableMemoryCount !== null
            ? `${durableMemoryCount} 条沉淀`
            : stageReflectionStatus
              ? formatStatusLabel(stageReflectionStatus)
              : reflectionStatus
                ? formatStatusLabel(reflectionStatus)
                : reflectionEnqueued
                  ? "已入队"
                  : "未触发",
      note: reflectionReached
        ? `会话后的关系更新与记忆沉淀已经进入后台链路${reflectionDuration ? ` · ${reflectionDuration}` : ""}`
        : "本轮还没有触发反思沉淀",
      tone: getTraceTone(reflectionReached, latestStatus === "completed"),
    },
  ];
}

function summarizeCheckpoint(checkpoint: ChatGraphHistoryCheckpointRecord): TraceDetailItem[] {
  const values = checkpoint.values;
  const summary: TraceDetailItem[] = [];

  if (typeof values.session_id === "string") {
    summary.push({ label: "Session", value: values.session_id });
  }

  if (typeof values.assistant_message === "string") {
    summary.push({
      label: "Reply",
      value:
        values.assistant_message.length > 42
          ? `${values.assistant_message.slice(0, 42)}...`
          : values.assistant_message,
    });
  }

  if (Array.isArray(values.relevant_memories)) {
    summary.push({ label: "Memories", value: `${values.relevant_memories.length} 条` });
  }

  const graphMeta = values.graph_meta;
  if (graphMeta && typeof graphMeta === "object" && "reflection_status" in graphMeta) {
    const reflectionStatus = graphMeta.reflection_status;
    if (typeof reflectionStatus === "string" && reflectionStatus.trim()) {
      summary.push({ label: "Reflection", value: reflectionStatus });
    }
  }

  return summary.slice(0, 3);
}

function renderCheckpointEntry(checkpoint: ChatGraphHistoryCheckpointRecord, index: number) {
  const checkpointStatus = getCheckpointStatus(checkpoint);
  const checkpointSummary = summarizeCheckpoint(checkpoint);
  const checkpointDetails = buildCheckpointDetails(checkpoint);
  const nextNodeCopy =
    checkpoint.next_nodes.length > 0 ? checkpoint.next_nodes.join(" -> ") : "流程已停在当前快照";

  return (
    <details key={checkpoint.checkpoint_id ?? `${checkpoint.thread_id}-${index}`} className="trace-drawer">
      <summary className="trace-drawer-summary">
        <div>
          <strong>{formatStatusLabel(checkpointStatus)}</strong>
          <span>{formatTimestamp(checkpoint.created_at)}</span>
        </div>
        <small>{checkpoint.checkpoint_id ? checkpoint.checkpoint_id.slice(-8) : `#${index + 1}`}</small>
      </summary>

      <div className="trace-drawer-body">
        <div className="trace-chip-row">
          <span className="filter-chip filter-chip-static">next · {nextNodeCopy}</span>
        </div>

        {checkpointSummary.length > 0 ? (
          <div className="trace-summary-grid">
            {checkpointSummary.map((item) => (
              <div key={`${checkpoint.checkpoint_id ?? index}-${item.label}`} className="trace-summary-card">
                <span>{item.label}</span>
                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
        ) : null}

        {checkpointDetails.length > 0 ? (
          <div className="trace-detail-list">
            {checkpointDetails.map((item) => (
              <div key={`${checkpoint.checkpoint_id ?? index}-detail-${item.label}`} className="trace-detail-row">
                <span>{item.label}</span>
                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
        ) : null}

        <pre className="trace-json-block">{JSON.stringify(checkpoint.values, null, 2)}</pre>
      </div>
    </details>
  );
}

export function ChatInsightsPanel({ context, personaCore, graphHistory, ragPreview }: ChatInsightsPanelProps) {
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

      {ragPreview ? (
        <section className="insight-card rag-preview-card">
          <div className="panel-header-row">
            <div>
              <p className="eyebrow">RAG Preview</p>
              <h4 className="insight-title">召回证据</h4>
            </div>
            <span className="note-badge">
              {ragPreview.memory_count + ragPreview.source_chunk_count} 条
            </span>
          </div>

          <p className="rag-preview-query">{ragPreview.query}</p>
          <div className="rag-plan-row">
            <span>{ragPreview.retrieval_plan.source === "model" ? "模型规划" : "本地规划"}</span>
            {ragPreview.retrieval_plan.keywords.slice(0, 5).map((keyword) => (
              <strong key={keyword}>{keyword}</strong>
            ))}
          </div>

          {ragPreview.memories.length > 0 ? (
            <div className="rag-preview-stack">
              {ragPreview.memories.slice(0, 3).map((memory) => (
                <article key={memory.id} className="rag-preview-entry">
                  <div className="memory-entry-top">
                    <span className="mode-pill">{getMemoryTypeLabel(memory.memory_type)}</span>
                    <small>置信 {Math.round(memory.confidence * 100)}%</small>
                  </div>
                  <p>{memory.summary}</p>
                  {memory.evidences.length > 0 ? (
                    <div className="rag-evidence-list">
                      {memory.evidences.slice(0, 2).map((evidence) => (
                        <blockquote key={`${memory.id}-${evidence.label}-${evidence.excerpt}`}>
                          <strong>{evidence.label}</strong>
                          <span>{evidence.excerpt}</span>
                        </blockquote>
                      ))}
                    </div>
                  ) : null}
                </article>
              ))}
            </div>
          ) : null}

          {ragPreview.source_chunks.length > 0 ? (
            <div className="rag-source-stack">
              {ragPreview.source_chunks.slice(0, 3).map((chunk) => (
                <article key={chunk.id} className="rag-source-entry">
                  <div className="memory-entry-top">
                    <span>{chunk.source_name}</span>
                    <small>{Math.round(chunk.score * 100)} 分</small>
                  </div>
                  <p>{chunk.content_text}</p>
                </article>
              ))}
            </div>
          ) : null}
        </section>
      ) : null}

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

      <GraphTracePanel graphHistory={graphHistory} />
    </aside>
  );
}
