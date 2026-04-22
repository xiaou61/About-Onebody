"use client";

import { useEffect } from "react";

import {
  getImportSourceLabel,
  getMemoryTypeLabel,
  type ImportJobInsightsRecord,
  type ImportJobRecord,
} from "../lib/api";

type ImportJobInsightsProps = {
  job: ImportJobRecord;
  insights: ImportJobInsightsRecord | null;
  focusedMemoryId?: string | null;
  showFocusedMemoryHint?: boolean;
};

const timeFormatter = new Intl.DateTimeFormat("zh-CN", {
  month: "numeric",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

function formatTime(value: string): string {
  return timeFormatter.format(new Date(value));
}

function buildImportReturnHref(job: ImportJobRecord, focusMemoryId?: string): string {
  const searchParams = new URLSearchParams();
  searchParams.set("subject", job.subject_id);
  searchParams.set("job", job.id);
  if (focusMemoryId) {
    searchParams.set("focus_memory", focusMemoryId);
  }
  return `/imports?${searchParams.toString()}`;
}

function buildMemoryCorrectionHref(memoryId: string, job: ImportJobRecord): string {
  return `/memories/${memoryId}/edit?from=${encodeURIComponent(buildImportReturnHref(job, memoryId))}`;
}

function buildEmptyMessage(job: ImportJobRecord): string {
  if (job.status === "completed") {
    return "这次解析已经跑完，但还没有形成可保留的长期记忆。可以检查导入文本内容，看看是否需要补更明确的聊天片段。";
  }

  if (job.status === "processing") {
    return "后台正在把资料拆成证据与记忆，回执会在完成后自动补齐。";
  }

  if (job.status === "failed") {
    return "这次解析没有顺利完成，所以还没有回执结果。你可以修正文件格式后再重新解析。";
  }

  if (job.source_type === "image" || job.source_type === "video" || job.source_type === "audio") {
    return `${getImportSourceLabel(job.source_type)} 当前先负责入册与存储，自动解析结果会在多模态能力接入后出现在这里。`;
  }

  return "上传完成后，这里会生成一份入册回执，告诉你这次资料最终写进了哪些长期记忆。";
}

export function ImportJobInsights({
  job,
  insights,
  focusedMemoryId = null,
  showFocusedMemoryHint = false,
}: ImportJobInsightsProps) {
  const typeCounts = Object.entries(insights?.memory_type_counts ?? {}).sort((left, right) => right[1] - left[1]);
  const recentMemories = insights?.recent_memories ?? [];
  const recentEvidences = insights?.recent_evidences ?? [];
  const hasResults = Boolean(insights && insights.memory_count > 0);
  const hasFocusedEvidence = Boolean(
    focusedMemoryId && recentEvidences.some((evidence) => evidence.memory_id === focusedMemoryId),
  );
  const shouldOpenEvidenceDrawer = recentEvidences.length > 0 && (hasResults || hasFocusedEvidence);

  useEffect(() => {
    if (!focusedMemoryId) {
      return;
    }

    const timerId = window.setTimeout(() => {
      const target =
        document.querySelector<HTMLElement>(`[data-memory-focus-id="${focusedMemoryId}"]`) ??
        document.querySelector<HTMLElement>(`[data-evidence-focus-id="${focusedMemoryId}"]`);

      target?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 120);

    return () => window.clearTimeout(timerId);
  }, [focusedMemoryId]);

  return (
    <section className="import-insights-grid">
      <article className="panel import-insight-panel">
        <div className="panel-header-row">
          <div>
            <p className="eyebrow">Intake Receipt</p>
            <h3 className="panel-title">入册回执</h3>
          </div>
          {insights?.persona_core_name ? <span className="note-badge">{insights.persona_core_name}</span> : null}
        </div>

        {hasResults ? (
          <>
            <div className="import-insight-strip">
              <article className="import-insight-tile">
                <strong>{insights?.memory_count ?? 0}</strong>
                <span>已写入记忆</span>
              </article>
              <article className="import-insight-tile">
                <strong>{insights?.evidence_count ?? 0}</strong>
                <span>证据片段</span>
              </article>
              <article className="import-insight-tile">
                <strong>{typeCounts.length}</strong>
                <span>记忆类型</span>
              </article>
            </div>

            {typeCounts.length > 0 ? (
              <div className="import-type-group">
                {typeCounts.map(([memoryType, count]) => (
                  <span key={memoryType} className="type-count-chip">
                    {getMemoryTypeLabel(memoryType)} · {count}
                  </span>
                ))}
              </div>
            ) : null}

            {insights?.latest_excerpt ? (
              <blockquote className="import-quote">
                <span>{insights.source_label ?? "来源片段"}</span>
                <p>{insights.latest_excerpt}</p>
              </blockquote>
            ) : null}

            <p className="panel-copy">
              这批资料已经归入 {insights?.persona_core_name ?? "当前人物基座"}。后续聊天检索会优先参考这里沉淀出的事实、
              画像和表达样本。
            </p>
          </>
        ) : (
          <div className="empty-state compact-empty">
            <h4>回执还在生成中</h4>
            <p>{buildEmptyMessage(job)}</p>
          </div>
        )}
      </article>

      <article className="panel import-memory-panel">
        <div className="panel-header-row">
          <div>
            <p className="eyebrow">Recent Memory</p>
            <h3 className="panel-title">最近写入</h3>
          </div>
          {hasResults ? (
            <a className="subtle-link" href="/memories">
              打开记忆目录
            </a>
          ) : null}
        </div>

        {showFocusedMemoryHint && focusedMemoryId ? (
          <div className="feedback-banner import-return-banner" role="status">
            刚保存的纠偏已经回写到这次导入，你可以继续核对下面的记忆摘要和证据片段。
          </div>
        ) : null}

        {recentMemories.length > 0 ? (
          <div className="memory-ledger import-memory-ledger">
            {recentMemories.map((memory) => (
              <article
                key={memory.id}
                data-memory-focus-id={memory.id}
                className={`memory-entry${focusedMemoryId === memory.id ? " import-memory-focused" : ""}`}
              >
                <div className="memory-entry-top">
                  <strong>{getMemoryTypeLabel(memory.memory_type)}</strong>
                  <small>{formatTime(memory.created_at)}</small>
                </div>
                <p>{memory.summary}</p>
                <div className="memory-entry-footer">
                  <span className="memory-card-status">
                    {focusedMemoryId === memory.id ? "刚完成纠偏，回到这里继续核对证据。" : "来自这次导入的最新沉淀"}
                  </span>
                  <a className="text-link" href={buildMemoryCorrectionHref(memory.id, job)}>
                    去纠偏
                  </a>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-state compact-empty">
            <h4>还没有可展示的记忆</h4>
            <p>等解析完成后，这里会出现本次导入新写入的记忆条目。</p>
          </div>
        )}

        <details className="archive-drawer" open={shouldOpenEvidenceDrawer}>
          <summary className="archive-drawer-summary">
            <span>证据抽屉</span>
            <small>{recentEvidences.length > 0 ? `最近 ${recentEvidences.length} 张证据卡` : "等待生成证据卡"}</small>
          </summary>

          {recentEvidences.length > 0 ? (
            <div className="archive-drawer-body">
              {recentEvidences.map((evidence) => (
                <article
                  key={evidence.id}
                  data-evidence-focus-id={evidence.memory_id}
                  className={`archive-card${focusedMemoryId === evidence.memory_id ? " archive-card-focused" : ""}`}
                >
                  <div className="archive-card-top">
                    <div>
                      <strong>{evidence.label}</strong>
                      <span>{getMemoryTypeLabel(evidence.memory_type)}</span>
                    </div>
                    <small>{formatTime(evidence.created_at)}</small>
                  </div>

                  <p className="archive-card-copy">{evidence.excerpt}</p>

                  <div className="archive-card-footer">
                    <div className="archive-card-memory">
                      <span>关联记忆</span>
                      <strong>{evidence.memory_summary}</strong>
                    </div>
                    <a className="text-link" href={buildMemoryCorrectionHref(evidence.memory_id, job)}>
                      查看并纠偏
                    </a>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-state compact-empty">
              <h4>证据卡片还没整理好</h4>
              <p>解析完成后，这里会展开每条导入片段与它映射出的记忆条目。</p>
            </div>
          )}
        </details>
      </article>
    </section>
  );
}
