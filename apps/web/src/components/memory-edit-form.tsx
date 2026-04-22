"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import {
  getImportSourceLabel,
  getMemoryStatusLabel,
  getMemoryTypeLabel,
  updateMemory,
  type DataSource,
  type MemoryEvidenceRecord,
  type MemoryHistoryRecord,
  type MemoryImportJobRecord,
  type MemoryRecord,
  type MemoryRevisionRecord,
  type MemoryStatus,
} from "../lib/api";

type MemoryEditFormProps = {
  memory: MemoryRecord;
  history: MemoryHistoryRecord;
  source: DataSource;
  scopeLabel: string;
  returnHref: string;
  returnLabel?: string;
};

const statusOptions: { value: MemoryStatus; label: string; note: string }[] = [
  { value: "active", label: "继续使用", note: "保留为当前有效记忆，允许继续参与检索。" },
  { value: "corrected", label: "已纠偏", note: "保留这条记忆，但明确它已经过人工修正。" },
  { value: "archived", label: "先归档", note: "暂时不让它参与主要检索，留作后续复核。" },
];

const formatter = new Intl.DateTimeFormat("zh-CN", {
  month: "numeric",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

function formatTime(value?: string | null): string {
  if (!value) {
    return "未记录时间";
  }

  return formatter.format(new Date(value));
}

function clampScore(value: number): number {
  if (Number.isNaN(value)) {
    return 0;
  }

  return Math.max(0, Math.min(1, value));
}

function getRevisionEditorLabel(editor: string): string {
  if (editor === "manual") {
    return "人工校订";
  }

  if (editor === "system") {
    return "系统修订";
  }

  return editor;
}

function describeChangedFields(revision: MemoryRevisionRecord): string {
  const changedFields: string[] = [];

  if (revision.before_summary !== revision.after_summary) {
    changedFields.push("摘要");
  }
  if (revision.before_importance !== revision.after_importance) {
    changedFields.push("重要度");
  }
  if (revision.before_confidence !== revision.after_confidence) {
    changedFields.push("置信度");
  }
  if (revision.before_status !== revision.after_status) {
    changedFields.push("状态");
  }

  return changedFields.length > 0 ? changedFields.join("、") : "无字段变化";
}

function getEvidenceTypeLabel(evidence: MemoryEvidenceRecord): string {
  if (evidence.evidence_type === "chat_message") {
    return evidence.label;
  }

  if (evidence.evidence_type === "import_job") {
    return "导入记录";
  }

  if (evidence.evidence_type === "import_file") {
    return evidence.label || "导入片段";
  }

  return evidence.label;
}

function buildImportJobHref(job: MemoryImportJobRecord, memoryId: string): string {
  const searchParams = new URLSearchParams();
  searchParams.set("subject", job.subject_id);
  searchParams.set("job", job.id);
  searchParams.set("focus_memory", memoryId);
  return `/imports?${searchParams.toString()}`;
}

function buildPostSaveReturnHref(returnHref: string): string {
  if (!returnHref.startsWith("/imports")) {
    return returnHref;
  }

  const [hrefWithoutHash, hashFragment] = returnHref.split("#", 2);
  const [pathname, queryString = ""] = hrefWithoutHash.split("?", 2);
  const searchParams = new URLSearchParams(queryString);
  searchParams.set("corrected", "1");

  const nextHref = `${pathname}?${searchParams.toString()}`;
  return hashFragment ? `${nextHref}#${hashFragment}` : nextHref;
}

export function MemoryEditForm({
  memory,
  history,
  source,
  scopeLabel,
  returnHref,
  returnLabel = "返回记忆目录",
}: MemoryEditFormProps) {
  const router = useRouter();
  const postSaveReturnHref = buildPostSaveReturnHref(returnHref);
  const [summary, setSummary] = useState(memory.summary);
  const [importance, setImportance] = useState(memory.importance);
  const [confidence, setConfidence] = useState(memory.confidence);
  const [status, setStatus] = useState<MemoryStatus>(
    memory.status === "archived" || memory.status === "corrected" ? memory.status : "active",
  );
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const normalizedSummary = summary.trim();
    if (!normalizedSummary) {
      setMessage("请先写下修正后的摘要。");
      return;
    }

    if (source !== "live") {
      setMessage("当前是演示模式。表单结构已经就位，等后端接通后这里会真正落库。");
      return;
    }

    setMessage(null);
    startTransition(async () => {
      try {
        const updated = await updateMemory(memory.id, {
          summary: normalizedSummary,
          importance,
          confidence,
          status,
        });
        setSummary(updated.summary);
        setImportance(updated.importance);
        setConfidence(updated.confidence);
        setStatus(
          updated.status === "archived" || updated.status === "corrected"
            ? updated.status
            : "active",
        );
        if (postSaveReturnHref.startsWith("/imports")) {
          router.push(postSaveReturnHref);
          return;
        }

        setMessage("这条记忆已经保存为新的校订版本。");
        router.refresh();
      } catch (error) {
        setMessage(error instanceof Error ? error.message : "保存失败，请稍后再试。");
      }
    });
  }

  return (
    <form className="panel memory-edit-form" onSubmit={handleSubmit}>
      <div className="panel-header-row">
        <div>
          <p className="eyebrow">Correction Sheet</p>
          <h3 className="panel-title">记忆勘误单</h3>
        </div>
        <span className="note-badge">{source === "live" ? "实时落库" : "演示模式"}</span>
      </div>

      {source === "fallback" ? (
        <div className="feedback-banner" role="status">
          当前打开的是演示数据。你可以先确定表单结构和字段手感，等真实接口接上后这里就会直接保存。
        </div>
      ) : null}

      {message ? (
        <div className="feedback-banner feedback-banner-strong" role="status">
          {message}
        </div>
      ) : null}

      <div className="memory-edit-layout">
        <div className="memory-edit-main">
          <section className="memory-edit-sheet">
            <div className="memory-edit-tags">
              <span className="mode-pill">{getMemoryTypeLabel(memory.memory_type)}</span>
              <span className="status-pill">{scopeLabel}</span>
              <span className="status-pill">{getMemoryStatusLabel(status)}</span>
            </div>

            <div className="field field-wide">
              <label htmlFor="summary">修正后的摘要</label>
              <textarea
                id="summary"
                name="summary"
                rows={8}
                value={summary}
                onChange={(event) => setSummary(event.target.value)}
                placeholder="把真正希望系统长期记住的那句话，整理成更准确的一段。"
              />
              <p className="field-hint">
                建议写成一条清晰、可长期复用的摘录，不必照搬原聊天措辞。
              </p>
            </div>

            <div className="memory-meter-grid">
              <div className="memory-meter-card">
                <div className="meter-copy">
                  <strong>重要度</strong>
                  <span>{formatPercent(importance)}</span>
                </div>
                <input
                  className="memory-range"
                  type="range"
                  min="0"
                  max="1"
                  step="0.01"
                  value={importance}
                  onChange={(event) => setImportance(clampScore(Number(event.target.value)))}
                />
                <p className="field-hint">越高表示越值得长期参与召回。</p>
              </div>

              <div className="memory-meter-card">
                <div className="meter-copy">
                  <strong>置信度</strong>
                  <span>{formatPercent(confidence)}</span>
                </div>
                <input
                  className="memory-range"
                  type="range"
                  min="0"
                  max="1"
                  step="0.01"
                  value={confidence}
                  onChange={(event) => setConfidence(clampScore(Number(event.target.value)))}
                />
                <p className="field-hint">越高表示这条记忆越接近可确认事实。</p>
              </div>
            </div>

            <div className="field field-wide">
              <label htmlFor="status">处理方式</label>
              <div id="status" className="choice-row">
                {statusOptions.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    className={`chip${status === option.value ? " chip-active" : ""}`}
                    aria-pressed={status === option.value}
                    onClick={() => setStatus(option.value)}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
              <p className="field-hint">
                {statusOptions.find((option) => option.value === status)?.note}
              </p>
            </div>
          </section>
        </div>

        <aside className="memory-edit-aside">
          <article id="record" className="memory-reference-card">
            <p className="eyebrow">Origin Note</p>
            <h4 className="insight-title">来源说明</h4>
            <p className="memory-reference-copy">{history.origin_summary}</p>
          </article>

          <article id="source" className="memory-reference-card">
            <div className="panel-header-row">
              <div>
                <p className="eyebrow">Import Trail</p>
                <h4 className="insight-title">导入任务</h4>
              </div>
              <span className="note-badge">{history.import_jobs.length} 条</span>
            </div>

            {history.import_jobs.length === 0 ? (
              <p className="memory-reference-copy">这条记忆目前没有挂接导入任务，说明它更可能来自聊天反思或人工录入。</p>
            ) : (
              <div className="revision-log">
                {history.import_jobs.map((job) => (
                  <article key={job.id} className="revision-entry">
                    <div className="revision-entry-top">
                      <strong>{getImportSourceLabel(job.source_type)}导入</strong>
                      <span>{formatTime(job.created_at)}</span>
                    </div>
                    <p className="revision-entry-note">{job.original_filename ?? "未命名文件"}</p>
                    <p className="revision-entry-copy">
                      {job.source_path ?? "这次导入还没有记录本地路径。"}
                    </p>
                    <a className="text-link" href={buildImportJobHref(job, memory.id)}>
                      打开这次导入
                    </a>
                  </article>
                ))}
              </div>
            )}
          </article>

          <article className="memory-reference-card">
            <p className="eyebrow">Current Record</p>
            <h4 className="insight-title">当前记忆底稿</h4>
            <p className="memory-reference-copy">{memory.summary}</p>
            <dl className="memory-reference-meta">
              <div>
                <dt>更新时间</dt>
                <dd>{formatTime(memory.created_at)}</dd>
              </div>
              <div>
                <dt>当前状态</dt>
                <dd>{getMemoryStatusLabel(memory.status)}</dd>
              </div>
            </dl>
          </article>

          <article id="evidence" className="memory-reference-card">
            <div className="panel-header-row">
              <div>
                <p className="eyebrow">Evidence Clips</p>
                <h4 className="insight-title">引用片段</h4>
              </div>
              <span className="note-badge">{history.evidences.length} 条</span>
            </div>

            {history.evidences.length === 0 ? (
              <p className="memory-reference-copy">这条记忆还没有挂接可见证据，后续可以从聊天、导入文件或人工备注继续补链。</p>
            ) : (
              <div className="evidence-log">
                {history.evidences.map((evidence) => (
                  <article key={evidence.id} className="evidence-entry">
                    <div className="evidence-entry-top">
                      <strong>{getEvidenceTypeLabel(evidence)}</strong>
                      <span>{formatTime(evidence.created_at)}</span>
                    </div>
                    <p className="evidence-entry-copy">{evidence.excerpt}</p>
                  </article>
                ))}
              </div>
            )}
          </article>

          <article id="history" className="memory-reference-card">
            <div className="panel-header-row">
              <div>
                <p className="eyebrow">Revision Log</p>
                <h4 className="insight-title">校订记录</h4>
              </div>
              <span className="note-badge">{history.revisions.length} 次</span>
            </div>

            {history.revisions.length === 0 ? (
              <p className="memory-reference-copy">这条记忆还没有发生过人工校订，当前看到的是第一次入册后的版本。</p>
            ) : (
              <div className="revision-log">
                {history.revisions.map((revision) => (
                  <article key={revision.id} className="revision-entry">
                    <div className="revision-entry-top">
                      <strong>{getRevisionEditorLabel(revision.editor)}</strong>
                      <span>{formatTime(revision.created_at)}</span>
                    </div>
                    <p className="revision-entry-note">本次调整了：{describeChangedFields(revision)}</p>
                    <p className="revision-entry-copy">{revision.after_summary}</p>
                  </article>
                ))}
              </div>
            )}
          </article>

          <article className="memory-reference-card">
            <p className="eyebrow">Preview</p>
            <h4 className="insight-title">保存后的样子</h4>
            <p className="memory-reference-copy">{summary.trim() || "这里会显示修正后的摘要预览。"}</p>
            <div className="memory-preview-meters">
              <div className="memory-preview-row">
                <span>重要度</span>
                <strong>{formatPercent(importance)}</strong>
              </div>
              <div className="meter-track">
                <span className="meter-fill" style={{ width: formatPercent(importance) }} />
              </div>
              <div className="memory-preview-row">
                <span>置信度</span>
                <strong>{formatPercent(confidence)}</strong>
              </div>
              <div className="meter-track">
                <span className="meter-fill meter-fill-soft" style={{ width: formatPercent(confidence) }} />
              </div>
            </div>
          </article>
        </aside>
      </div>

      <div className="form-footer">
        <div className="selection-card">
          <span className="selection-label">正在校订</span>
          <strong>{getMemoryTypeLabel(memory.memory_type)}</strong>
          <span className="selection-meta">{scopeLabel}</span>
        </div>

        <div className="form-actions">
          <a className="secondary-button memory-link-button" href={returnHref}>
            {returnLabel}
          </a>
          <button className="primary-button" type="submit" disabled={isPending}>
            {isPending ? "正在保存..." : "保存这条纠偏"}
          </button>
        </div>
      </div>
    </form>
  );
}
