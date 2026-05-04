import {
  type ChatGraphCheckpointRecord,
  type ChatGraphHistoryCheckpointRecord,
  type ChatGraphHistoryRecord,
  type ChatGraphWarningRecord,
} from "../lib/api";

type GraphTracePanelProps = {
  graphHistory?: ChatGraphHistoryRecord | null;
  eyebrow?: string;
  title?: string;
  emptyTitle?: string;
  emptyCopy?: string;
  summaryCopy?: string;
  className?: string;
};

type TraceTone = "neutral" | "active" | "success";
type TraceDetailItem = { label: string; value: string };
type TraceStageCard = { key: string; label: string; value: string; note: string; tone: TraceTone };
type GraphStageMap = Record<string, Record<string, unknown>>;
type TraceMetricCard = { label: string; value: string; note: string };
type WarningMetricCard = { label: string; value: string; tone: "critical" | "warning" | "info" };
type TimelineTone = "default" | "warning";

const STATUS_LABELS: Record<string, string> = {
  runtime_loaded: "已载入运行时",
  memory_retrieved: "已完成记忆检索",
  context_assembled: "已组装上下文",
  response_generated: "已生成回复",
  persisted: "已写入会话",
  completed: "已完成",
  registered: "已登记导入",
  normalized: "已标准化",
  segmented: "已切分片段",
  extracted: "已提取记忆",
  merged: "已合并冲突",
  loaded: "已载入上下文",
  memories_extracted: "已提取反思记忆",
  relationship_updated: "已更新关系",
  profile_updated: "已更新画像",
  idle: "空闲",
  running: "执行中",
  unavailable: "暂无状态",
};

const PHASE_LABELS: Record<string, string> = {
  setup: "Setup",
  retrieval: "Retrieval",
  generation: "Generation",
  persistence: "Persistence",
  reflection: "Reflection",
  processing: "Processing",
};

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

function formatStatusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status.replaceAll("_", " ");
}

function formatPhaseLabel(phase?: string | null): string {
  if (!phase) {
    return "Processing";
  }

  return PHASE_LABELS[phase] ?? phase;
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

function getCheckpointStatus(checkpoint: ChatGraphHistoryCheckpointRecord): string {
  if (typeof checkpoint.status === "string" && checkpoint.status.trim()) {
    return checkpoint.status;
  }

  return checkpoint.next_nodes.length > 0 ? "running" : "idle";
}

function getGraphMeta(checkpoint: ChatGraphHistoryCheckpointRecord): Record<string, unknown> {
  const graphMeta = checkpoint.values.graph_meta;
  return graphMeta && typeof graphMeta === "object" ? (graphMeta as Record<string, unknown>) : {};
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

function formatDurationCompact(value: number): string {
  if (value < 1000) {
    return `${value} ms`;
  }

  return `${(value / 1000).toFixed(2)} s`;
}

function hasReachedStatus(status: string, checkpoints: ChatGraphHistoryCheckpointRecord[], candidates: string[]): boolean {
  if (candidates.includes(status)) {
    return true;
  }
  return checkpoints.some((checkpoint) => candidates.includes(getCheckpointStatus(checkpoint)));
}

function getTraceTone(hasSignal: boolean, isLatestStage: boolean): TraceTone {
  if (hasSignal) return "success";
  if (isLatestStage) return "active";
  return "neutral";
}

function findStage(
  checkpoint: ChatGraphHistoryCheckpointRecord,
  names: string[],
): ChatGraphCheckpointRecord | null {
  const stages = checkpoint.trace.stages;
  for (const name of names) {
    const stage = stages[name];
    if (stage) {
      return stage;
    }
  }
  return null;
}

function buildCurrentTraceHighlights(checkpoint: ChatGraphHistoryCheckpointRecord): TraceDetailItem[] {
  const graphMeta = getGraphMeta(checkpoint);
  const trace = checkpoint.trace;
  const highlights: TraceDetailItem[] = [];

  const memoryCount = readArrayCount(checkpoint.values.relevant_memories);
  if (memoryCount !== null) highlights.push({ label: "Memory Recall", value: `${memoryCount} 条命中` });

  const persistedMessages = readArrayCount(checkpoint.values.persisted_messages);
  if (persistedMessages !== null) highlights.push({ label: "Persisted Turns", value: `${persistedMessages} 条写入` });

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
  if (reflectionStatus) highlights.push({ label: "Reflection State", value: reflectionStatus });

  const persistedCounts = graphMeta.persisted_counts;
  if (persistedCounts && typeof persistedCounts === "object") {
    const memoryItems = readNumberValue(persistedCounts as Record<string, unknown>, "memory_items");
    if (memoryItems !== null) highlights.push({ label: "Imported Memories", value: `${memoryItems} 条写入` });
  }

  return highlights.slice(0, 4);
}

function buildCheckpointDetails(checkpoint: ChatGraphHistoryCheckpointRecord): TraceDetailItem[] {
  const details: TraceDetailItem[] = [];
  const graphMeta = getGraphMeta(checkpoint);
  const stages = getGraphStages(checkpoint);
  const latestNode = checkpoint.latest_node ?? readStringValue(graphMeta, "latest_node");
  const assistantMessage = checkpoint.values.assistant_message;
  const memoryCount = readArrayCount(checkpoint.values.relevant_memories);
  const reflectionResult = checkpoint.values.reflection_result;
  const latestStage = latestNode ? stages[latestNode] : undefined;

  if (latestNode) details.push({ label: "节点", value: latestNode });

  if (latestStage) {
    const durationMs = formatDuration(readNumberValue(latestStage, "duration_ms"));
    if (durationMs) details.push({ label: "耗时", value: durationMs });
  }

  if (memoryCount !== null) details.push({ label: "检索命中", value: `${memoryCount} 条` });

  if (assistantMessage && typeof assistantMessage === "string") {
    details.push({
      label: "回复草稿",
      value: assistantMessage.length > 56 ? `${assistantMessage.slice(0, 56)}...` : assistantMessage,
    });
  }

  if (reflectionResult && typeof reflectionResult === "object") {
    const durableMemories = readArrayCount((reflectionResult as Record<string, unknown>).durable_memories);
    if (durableMemories !== null) details.push({ label: "反思沉淀", value: `${durableMemories} 条` });
  }

  const persistedCounts = graphMeta.persisted_counts;
  if (persistedCounts && typeof persistedCounts === "object") {
    const memoryItems = readNumberValue(persistedCounts as Record<string, unknown>, "memory_items");
    if (memoryItems !== null) details.push({ label: "导入写入", value: `${memoryItems} 条记忆` });
  }

  return details.slice(0, 4);
}

function buildStageCards(
  latestCheckpoint: ChatGraphHistoryCheckpointRecord,
  checkpoints: ChatGraphHistoryCheckpointRecord[],
): TraceStageCard[] {
  const latestStatus = getCheckpointStatus(latestCheckpoint);
  const graphMeta = getGraphMeta(latestCheckpoint);
  const retrievalStage =
    findStage(latestCheckpoint, ["retrieve_relevant_memory", "assemble_prompt_context", "extract_memories"]) ?? null;
  const generationStage = findStage(latestCheckpoint, ["generate_response", "merge_conflicts"]) ?? null;
  const persistenceStage = findStage(latestCheckpoint, ["persist_session_turn", "persist_results"]) ?? null;
  const reflectionStage = findStage(latestCheckpoint, ["enqueue_reflection", "store_reflection"]) ?? null;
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
    "extracted",
    "response_generated",
    "persisted",
    "completed",
  ]);
  const generationReached = hasReachedStatus(latestStatus, checkpoints, [
    "response_generated",
    "merged",
    "persisted",
    "completed",
  ]);
  const persistenceReached = hasReachedStatus(latestStatus, checkpoints, ["persisted", "completed"]);
  const reflectionReached = Boolean(reflectionStatus || reflectionEnqueued || durableMemoryCount !== null);

  const retrievalDuration = formatDuration(retrievalStage ? readNumberValue(retrievalStage, "duration_ms") : null);
  const generationDuration = formatDuration(generationStage ? readNumberValue(generationStage, "duration_ms") : null);
  const persistenceDuration = formatDuration(
    persistenceStage ? readNumberValue(persistenceStage, "duration_ms") : null,
  );
  const reflectionDuration = formatDuration(
    reflectionStage ? readNumberValue(reflectionStage, "duration_ms") : null,
  );

  const retrievalHits =
    (retrievalStage && readNumberValue(retrievalStage, "memory_hits")) ??
    (retrievalStage && readNumberValue(retrievalStage, "facts"));
  const stagePersistedMessages =
    (persistenceStage && readNumberValue(persistenceStage, "persisted_messages")) ??
    (persistenceStage && readNumberValue(persistenceStage, "memory_items"));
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
        ? `已取回或整理上下文线索${retrievalDuration ? ` · ${retrievalDuration}` : ""}`
        : "这轮还没拿到可用的上下文材料",
      tone: getTraceTone(retrievalReached, latestStatus === "memory_retrieved" || latestStatus === "extracted"),
    },
    {
      key: "generation",
      label: "Generation",
      value:
        typeof latestCheckpoint.values.assistant_message === "string"
          ? "回复已生成"
          : generationReached
            ? "已执行"
            : "等待生成",
      note: generationReached
        ? `中间结果已经产出${generationDuration ? ` · ${generationDuration}` : ""}`
        : "当前链路还没有形成可用结果",
      tone: getTraceTone(generationReached, latestStatus === "response_generated" || latestStatus === "merged"),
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
        ? `结果已经落到持久层${persistenceDuration ? ` · ${persistenceDuration}` : ""}`
        : "当前结果还没有形成可追溯记录",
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
        ? `后处理链路已经进入收尾${reflectionDuration ? ` · ${reflectionDuration}` : ""}`
        : "这条链路没有额外后处理阶段",
      tone: getTraceTone(reflectionReached, latestStatus === "completed"),
    },
  ];
}

function summarizeCheckpoint(checkpoint: ChatGraphHistoryCheckpointRecord): TraceDetailItem[] {
  const values = checkpoint.values;
  const summary: TraceDetailItem[] = [];
  if (typeof values.session_id === "string") summary.push({ label: "Session", value: values.session_id });
  if (typeof values.assistant_message === "string") {
    summary.push({
      label: "Reply",
      value: values.assistant_message.length > 42 ? `${values.assistant_message.slice(0, 42)}...` : values.assistant_message,
    });
  }
  if (Array.isArray(values.relevant_memories)) {
    summary.push({ label: "Memories", value: `${values.relevant_memories.length} 条` });
  }
  if (typeof values.job_id === "string") summary.push({ label: "Job", value: values.job_id });
  return summary.slice(0, 3);
}

function buildTimelineMetrics(graphHistory: ChatGraphHistoryRecord): TraceMetricCard[] {
  const timeline = graphHistory.current.trace.timeline;
  const totalDuration = timeline.reduce((sum, item) => sum + (item.duration_ms ?? 0), 0);
  const longestStage = timeline.reduce<ChatGraphCheckpointRecord | null>((current, item) => {
    if (!current) {
      return item;
    }

    return (item.duration_ms ?? 0) > (current.duration_ms ?? 0) ? item : current;
  }, null);
  const completedStages = timeline.filter((item) => item.status && item.status !== "running").length;

  return [
    {
      label: "Timeline",
      value: `${timeline.length} 个阶段`,
      note: "这次图流程实际记录下来的节点数",
    },
    {
      label: "Total Duration",
      value: formatDurationCompact(totalDuration),
      note: "按 timeline 累计的节点执行耗时",
    },
    {
      label: "Slowest Stage",
      value: longestStage ? formatStatusLabel(longestStage.status) : "n/a",
      note: longestStage?.duration_ms ? `${formatDurationCompact(longestStage.duration_ms)} · ${longestStage.node}` : "暂无耗时记录",
    },
    {
      label: "Completed",
      value: `${completedStages}/${timeline.length}`,
      note: "已结束阶段占当前 timeline 的比例",
    },
  ];
}

function buildWarningMetrics(warnings: ChatGraphWarningRecord[]): WarningMetricCard[] {
  if (warnings.length === 0) {
    return [];
  }

  const criticalCount = warnings.filter((item) => item.level === "critical").length;
  const warningCount = warnings.filter((item) => item.level === "warning").length;
  const infoCount = warnings.filter((item) => item.level === "info").length;
  const items: WarningMetricCard[] = [
    { label: "Critical", value: `${criticalCount}`, tone: "critical" },
    { label: "Warnings", value: `${warningCount}`, tone: "warning" },
    { label: "Infos", value: `${infoCount}`, tone: "info" },
  ];

  return items.filter((item) => item.value !== "0");
}

function getTimelineTone(stage: ChatGraphCheckpointRecord): TimelineTone {
  if (typeof stage.duration_ms === "number" && stage.duration_ms >= 250) {
    return "warning";
  }

  return "default";
}

function renderTimelineEntry(stage: ChatGraphCheckpointRecord, index: number) {
  const durationCopy = formatDuration(stage.duration_ms ?? null) ?? "暂无耗时";
  const tone = getTimelineTone(stage);
  return (
    <article key={`${stage.node}-${index}`} className={`trace-timeline-entry trace-timeline-entry-${tone}`}>
      <div className="trace-timeline-marker">
        <span>{index + 1}</span>
      </div>
      <div className="trace-timeline-body">
        <div className="trace-timeline-top">
          <strong>{formatStatusLabel(stage.status)}</strong>
          <small>{durationCopy}</small>
        </div>
        <div className="trace-timeline-meta">
          <span>{formatPhaseLabel(typeof stage.phase === "string" ? stage.phase : null)} · {stage.node}</span>
          <span>{stage.completed_at ? formatTimestamp(stage.completed_at) : stage.started_at ? formatTimestamp(stage.started_at) : "暂无时间"}</span>
        </div>
      </div>
    </article>
  );
}

function renderWarnings(warnings: ChatGraphWarningRecord[]) {
  if (warnings.length === 0) {
    return null;
  }

  return (
    <div className="trace-warning-stack">
      {warnings.map((warning, index) => (
        <article
          key={`${warning.code}-${warning.node ?? "global"}-${index}`}
          className={`trace-warning-card trace-warning-card-${warning.level}`}
        >
          <div className="trace-warning-top">
            <strong>
              {warning.level === "critical" ? "异常" : warning.level === "info" ? "提醒" : "注意"}
            </strong>
            {warning.node ? <span>{warning.node}</span> : null}
          </div>
          <p>{warning.message}</p>
        </article>
      ))}
    </div>
  );
}

function renderCheckpointEntry(checkpoint: ChatGraphHistoryCheckpointRecord, index: number) {
  const checkpointStatus = getCheckpointStatus(checkpoint);
  const checkpointSummary = summarizeCheckpoint(checkpoint);
  const checkpointDetails = buildCheckpointDetails(checkpoint);
  const nextNodeCopy = checkpoint.next_nodes.length > 0 ? checkpoint.next_nodes.join(" -> ") : "流程已停在当前快照";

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

        <details className="trace-raw-drawer">
          <summary className="trace-raw-summary">Raw State</summary>
          <pre className="trace-json-block">{JSON.stringify(checkpoint.values, null, 2)}</pre>
        </details>
      </div>
    </details>
  );
}

export function GraphTracePanel({
  graphHistory,
  eyebrow = "LangGraph Trace",
  title = "运行轨迹",
  emptyTitle = "还没有可读的图状态",
  emptyCopy = "等当前流程真正跑过一次后，这里会显示 checkpoint 历史和当时的关键状态。",
  summaryCopy = "这里记录的是最近一次流程在 LangGraph 里的 checkpoint 轨迹，方便看清它停在哪一步、当时握着哪些状态。",
  className = "insight-card",
}: GraphTracePanelProps) {
  const latestCheckpoint = graphHistory?.current;
  const latestStatus = latestCheckpoint ? getCheckpointStatus(latestCheckpoint) : "unavailable";
  const traceHighlights = latestCheckpoint ? buildCurrentTraceHighlights(latestCheckpoint) : [];
  const traceStageCards =
    latestCheckpoint && graphHistory ? buildStageCards(latestCheckpoint, graphHistory.history) : [];
  const timelineMetrics = graphHistory ? buildTimelineMetrics(graphHistory) : [];
  const warnings = graphHistory?.current.trace.warnings ?? [];
  const warningMetrics = buildWarningMetrics(warnings);

  return (
    <section className={className}>
      <div className="panel-header-row">
        <div>
          <p className="eyebrow">{eyebrow}</p>
          <h4 className="insight-title">{title}</h4>
        </div>
        <span className="note-badge">{graphHistory?.history.length ?? 0} 个快照</span>
      </div>

      {latestCheckpoint ? (
        <>
          <div className="trace-summary-grid">
            <div className="trace-summary-card">
              <span>Status</span>
              <strong>{formatStatusLabel(latestStatus)}</strong>
            </div>
            <div className="trace-summary-card">
              <span>Thread</span>
              <strong>{graphHistory?.thread_id.split(":").slice(-1)[0] ?? "n/a"}</strong>
            </div>
            <div className="trace-summary-card">
              <span>Updated</span>
              <strong>{formatTimestamp(latestCheckpoint.created_at)}</strong>
            </div>
          </div>

          <div className="trace-stage-grid">
            {traceStageCards.map((card) => (
              <article key={card.key} className={`trace-stage-card trace-stage-card-${card.tone}`}>
                <div className="trace-stage-top">
                  <span>{card.label}</span>
                  <strong>{card.value}</strong>
                </div>
                <p>{card.note}</p>
              </article>
            ))}
          </div>

          {renderWarnings(warnings)}

          {warningMetrics.length > 0 ? (
            <div className="trace-warning-metrics">
              {warningMetrics.map((metric) => (
                <article key={metric.label} className={`trace-warning-metric trace-warning-metric-${metric.tone}`}>
                  <span>{metric.label}</span>
                  <strong>{metric.value}</strong>
                </article>
              ))}
            </div>
          ) : null}

          {timelineMetrics.length > 0 ? (
            <div className="trace-metric-grid">
              {timelineMetrics.map((metric) => (
                <article key={metric.label} className="trace-metric-card">
                  <span>{metric.label}</span>
                  <strong>{metric.value}</strong>
                  <small>{metric.note}</small>
                </article>
              ))}
            </div>
          ) : null}

          {traceHighlights.length > 0 ? (
            <div className="trace-detail-list">
              {traceHighlights.map((item) => (
                <div key={`current-${item.label}`} className="trace-detail-row">
                  <span>{item.label}</span>
                  <strong>{item.value}</strong>
                </div>
              ))}
            </div>
          ) : null}

          <p className="insight-summary">{summaryCopy}</p>

          {graphHistory.current.trace.timeline.length > 0 ? (
            <div className="trace-timeline">
              {graphHistory.current.trace.timeline.map((stage, index) => renderTimelineEntry(stage, index))}
            </div>
          ) : null}

          <div className="trace-list">
            {graphHistory?.history.slice(0, 6).map((checkpoint, index) => renderCheckpointEntry(checkpoint, index))}
          </div>
        </>
      ) : (
        <div className="empty-state compact-empty">
          <h4>{emptyTitle}</h4>
          <p>{emptyCopy}</p>
        </div>
      )}
    </section>
  );
}
