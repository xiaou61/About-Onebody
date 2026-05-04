import { GraphTracePanel } from "../../components/graph-trace-panel";
import { ImportIntakeForm } from "../../components/import-intake-form";
import { ImportJobInsights } from "../../components/import-job-insights";
import { ImportRunButton } from "../../components/import-run-button";
import { WorkspaceFrame } from "../../components/workspace-frame";
import {
  getImportJobGraphHistoryWorkspace,
  getImportJobInsightsWorkspace,
  getImportSourceLabel,
  getImportStatusLabel,
  getImportWorkspace,
} from "../../lib/api";

type ImportsPageProps = {
  searchParams?: Promise<{ subject?: string; job?: string; focus_memory?: string; corrected?: string }>;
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

export default async function ImportsPage({ searchParams }: ImportsPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : undefined;
  const focusedMemoryId = resolvedSearchParams?.focus_memory;
  const showFocusedMemoryHint = resolvedSearchParams?.corrected === "1" && Boolean(focusedMemoryId);
  const workspace = await getImportWorkspace(resolvedSearchParams?.subject);
  const activeSubject =
    workspace.subjects.find((item) => item.id === workspace.activeSubjectId) ?? workspace.subjects[0];
  const highlightedJob =
    workspace.importJobs.find((item) => item.id === resolvedSearchParams?.job) ?? workspace.importJobs[0];
  const [importInsightsWorkspace, importGraphWorkspace] = highlightedJob
    ? await Promise.all([
        getImportJobInsightsWorkspace(highlightedJob.id),
        getImportJobGraphHistoryWorkspace(highlightedJob.id),
      ])
    : [{ source: workspace.source, insights: null }, { source: workspace.source, graphHistory: null }];
  const importInsights = importInsightsWorkspace.insights;

  return (
    <WorkspaceFrame
      eyebrow="Archive Intake"
      title="导入任务"
      description="每一次导入都不是简单上传，而是在为未来的人格基座补证据链。"
      source={workspace.source}
      navItems={[
        { href: "/", label: "返回工作台" },
        { href: "#intake", label: "资料入册台" },
        { href: "#ledger", label: "导入记录" },
      ]}
      compactRail
    >
      <header className="panel page-header">
        <div>
          <p className="eyebrow">Archive Flow</p>
          <h2 className="hero-title">把聊天、照片和片段整理成能追溯的人物证据，而不是一堆散文件。</h2>
        </div>
        <p className="hero-copy">
          导入页负责把资料先放进本地存储，再交给后台解析。你看到的是一册册被收进档案夹的原始材料，不是技术性的文件桶。
        </p>
      </header>

      <section className="summary-strip" aria-label="Import summary">
        <article className="summary-tile panel">
          <span className="summary-number">{workspace.subjects.length}</span>
          <span className="summary-label">人物档案</span>
        </article>
        <article className="summary-tile panel">
          <span className="summary-number">{workspace.importJobs.length}</span>
          <span className="summary-label">当前记录</span>
        </article>
        <article className="summary-tile panel">
          <span className="summary-number">{highlightedJob ? 1 : 0}</span>
          <span className="summary-label">重点查看</span>
        </article>
      </section>

      <section className="intake-layout">
        <section id="intake">
          <ImportIntakeForm
            subjects={workspace.subjects}
            source={workspace.source}
            activeSubjectId={workspace.activeSubjectId}
          />
        </section>

        <aside id="ledger" className="panel ledger-panel">
          <div className="panel-header-row">
            <div>
              <p className="eyebrow">Ledger</p>
              <h3 className="panel-title">导入记录</h3>
            </div>
            {activeSubject ? <span className="note-badge">{activeSubject.name}</span> : null}
          </div>

          {workspace.importJobs.length === 0 ? (
            <div className="empty-state">
              <h4>还没有导入记录</h4>
              <p>先上传第一份资料，系统会从这里开始生成一条新的导入任务。</p>
            </div>
          ) : (
            <div className="ledger-list">
              {workspace.importJobs.map((job) => (
                <a
                  key={job.id}
                  className={`ledger-entry${job.id === highlightedJob?.id ? " ledger-entry-active" : ""}`}
                  href={`/imports?subject=${job.subject_id}&job=${job.id}`}
                >
                  <div className="ledger-entry-top">
                    <strong>{getImportSourceLabel(job.source_type)}导入</strong>
                    <span className="status-pill">{getImportStatusLabel(job.status)}</span>
                  </div>
                  <span>{job.original_filename ?? "尚未补充文件名"}</span>
                  <small>{formatTime(job.created_at)}</small>
                </a>
              ))}
            </div>
          )}
        </aside>
      </section>

      <section className="board-grid">
        <article className="panel">
          <p className="eyebrow">当前人物</p>
          <h3 className="panel-title">{activeSubject?.name ?? "未选择档案"}</h3>
          <p className="panel-copy">
            {activeSubject?.description ?? "先选中一个人物档案，再为她补充聊天记录、照片和其他可追溯资料。"}
          </p>
        </article>

        <article className="panel">
          <p className="eyebrow">已选记录</p>
          <h3 className="panel-title">
            {highlightedJob ? getImportSourceLabel(highlightedJob.source_type) : "暂无记录"}
          </h3>
          <p className="panel-copy">
            {highlightedJob
              ? `${getImportStatusLabel(highlightedJob.status)}，文件为 ${highlightedJob.original_filename ?? "未命名文件"}。`
              : "导入完成后，这里会显示当前高亮记录的摘要。"}
          </p>
          {highlightedJob ? <ImportRunButton job={highlightedJob} source={workspace.source} /> : null}
        </article>

        <article className="panel">
          <p className="eyebrow">存储路径</p>
          <h3 className="panel-title">本地文件系统</h3>
          <p className="panel-copy">
            {highlightedJob?.source_path ??
              "上传后的资料会先落到本地存储目录，后续再由后台图谱做标准化与解析。"}
          </p>
        </article>
      </section>

      {highlightedJob ? (
        <>
          <ImportJobInsights
            job={highlightedJob}
            insights={importInsights}
            focusedMemoryId={focusedMemoryId}
            showFocusedMemoryHint={showFocusedMemoryHint}
          />

          <GraphTracePanel
            className="panel import-trace-panel"
            graphHistory={importGraphWorkspace.graphHistory}
            eyebrow="Ingestion Trace"
            title="导入轨迹"
            emptyTitle="还没有导入图状态"
            emptyCopy="这次导入还没真正跑过图流程，所以这里暂时没有 checkpoint 轨迹。"
            summaryCopy="这里记录的是这次导入任务在 LangGraph ingestion 链路里的 checkpoint 历史，方便核对资料是如何被标准化、提取并写入的。"
          />
        </>
      ) : null}
    </WorkspaceFrame>
  );
}
