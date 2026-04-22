import { MemoryCatalog, buildMemoryCatalogOverview } from "../../components/memory-catalog";
import { WorkspaceFrame } from "../../components/workspace-frame";
import { getMemoryWorkspace, getModeLabel } from "../../lib/api";

type MemoriesPageProps = {
  searchParams?: Promise<{ agent?: string; type?: string; q?: string }>;
};

const memoryTypes = [
  { value: "fact", label: "事实" },
  { value: "reflection", label: "反思" },
  { value: "profile_trait", label: "画像" },
  { value: "style_sample", label: "语气样本" },
];

function buildMemoryHref(
  current: { agent?: string; type?: string; q?: string },
  patch: Partial<{ agent: string; type: string; q: string }>,
) {
  const params = new URLSearchParams();
  const next = {
    agent: current.agent,
    type: current.type,
    q: current.q,
    ...patch,
  };

  if (next.agent) {
    params.set("agent", next.agent);
  }
  if (next.type) {
    params.set("type", next.type);
  }
  if (next.q) {
    params.set("q", next.q);
  }

  const queryString = params.toString();
  return `/memories${queryString ? `?${queryString}` : ""}`;
}

export default async function MemoriesPage({ searchParams }: MemoriesPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : undefined;
  const clearFiltersHref = buildMemoryHref(
    {
      agent: resolvedSearchParams?.agent,
      type: resolvedSearchParams?.type,
      q: resolvedSearchParams?.q,
    },
    { agent: "", type: "", q: "" },
  );
  const currentHref = buildMemoryHref(
    {
      agent: resolvedSearchParams?.agent,
      type: resolvedSearchParams?.type,
      q: resolvedSearchParams?.q,
    },
    {},
  );
  const workspace = await getMemoryWorkspace({
    agentId: resolvedSearchParams?.agent,
    memoryType: resolvedSearchParams?.type,
    query: resolvedSearchParams?.q,
  });
  const catalogOverview = buildMemoryCatalogOverview(workspace.items, workspace.agents);
  const selectedAgent = workspace.agents.find((item) => item.id === workspace.selectedAgentId);
  const activeFilters = [workspace.selectedAgentId, workspace.selectedType, workspace.query].filter(Boolean)
    .length;
  const mergedCount = workspace.items.length - catalogOverview.uniqueEntries;

  return (
    <WorkspaceFrame
      eyebrow="Memory Index"
      title="记忆查看器"
      description="把已经沉淀出来的长期记忆单独拉出来看，才知道这个分身到底记住了什么。"
      source={workspace.source}
      navItems={[
        { href: "/", label: "返回工作台" },
        { href: "/agents", label: "返回分身列表" },
        { href: "#filters", label: "筛选器" },
        { href: "#catalog", label: "记忆目录" },
      ]}
      compactRail
    >
      <header className="panel page-header">
        <div>
          <p className="eyebrow">Memory Room</p>
          <h2 className="hero-title">这里看到的不是聊天记录本身，而是已经被系统判定值得长期保留的摘录。</h2>
        </div>
        <p className="hero-copy">
          你可以按分身或记忆类型筛选，看看哪些内容属于人格基座共享，哪些又是某个版本在持续对话里新长出来的。
        </p>
      </header>

      <section className="summary-strip" aria-label="Memory summary">
        <article className="summary-tile panel">
          <span className="summary-number">{catalogOverview.uniqueEntries}</span>
          <span className="summary-label">目录条目</span>
        </article>
        <article className="summary-tile panel">
          <span className="summary-number">{catalogOverview.sharedUniqueCount}</span>
          <span className="summary-label">共享基座</span>
        </article>
        <article className="summary-tile panel">
          <span className="summary-number">{catalogOverview.privateUniqueCount}</span>
          <span className="summary-label">分身私有</span>
        </article>
      </section>

      <section id="filters" className="panel memory-filter-panel">
        <div className="panel-header-row">
          <div>
            <p className="eyebrow">Filters</p>
            <h3 className="panel-title">按分身与记忆类型筛选</h3>
          </div>
          {selectedAgent ? <span className="note-badge">{selectedAgent.name}</span> : null}
        </div>

        <form className="memory-search-form" action="/memories" method="get">
          {workspace.selectedAgentId ? <input type="hidden" name="agent" value={workspace.selectedAgentId} /> : null}
          {workspace.selectedType ? <input type="hidden" name="type" value={workspace.selectedType} /> : null}
          <input
            className="memory-search-input"
            type="search"
            name="q"
            defaultValue={workspace.query ?? ""}
            placeholder="搜关键词，例如：海边 / 陪伴 / 旧照片"
          />
          <button className="primary-button" type="submit">
            搜索记忆
          </button>
        </form>

        <div className="filter-group">
          <span className="filter-group-label">分身范围</span>
          <div className="memory-chip-row">
            <a
              className={`filter-chip${!workspace.selectedAgentId ? " filter-chip-active" : ""}`}
              href={buildMemoryHref(
                { agent: workspace.selectedAgentId, type: workspace.selectedType, q: workspace.query },
                { agent: "" },
              )}
            >
              全部分身
            </a>
            {workspace.agents.map((agent) => (
              <a
                key={agent.id}
                className={`filter-chip${workspace.selectedAgentId === agent.id ? " filter-chip-active" : ""}`}
                href={buildMemoryHref(
                  { agent: workspace.selectedAgentId, type: workspace.selectedType, q: workspace.query },
                  { agent: agent.id },
                )}
              >
                {agent.name}
              </a>
            ))}
          </div>
        </div>

        <div className="filter-group">
          <span className="filter-group-label">记忆类型</span>
          <div className="memory-chip-row">
            <a
              className={`filter-chip${!workspace.selectedType ? " filter-chip-active" : ""}`}
              href={buildMemoryHref(
                { agent: workspace.selectedAgentId, type: workspace.selectedType, q: workspace.query },
                { type: "" },
              )}
            >
              全部类型
            </a>
            {memoryTypes.map((memoryType) => (
              <a
                key={memoryType.value}
                className={`filter-chip${workspace.selectedType === memoryType.value ? " filter-chip-active" : ""}`}
                href={buildMemoryHref(
                  { agent: workspace.selectedAgentId, type: workspace.selectedType, q: workspace.query },
                  { type: memoryType.value },
                )}
              >
                {memoryType.label}
              </a>
            ))}
          </div>
        </div>
      </section>

      <section className="panel memory-filter-receipt">
        <div className="panel-header-row">
          <div>
            <p className="eyebrow">Filter Receipt</p>
            <h3 className="panel-title">当前筛选回执</h3>
          </div>
          {activeFilters > 0 ? (
            <a className="text-link" href={clearFiltersHref}>
              清空全部筛选
            </a>
          ) : (
            <span className="note-badge">未额外筛选</span>
          )}
        </div>

        <p className="panel-copy">
          {activeFilters > 0
            ? "你现在看到的是被筛选条件收窄后的记忆结果，适合直接核对某个分身、某类记忆或某个关键词。"
            : "当前展示的是完整记忆集合，适合先从整体沉淀结构开始浏览。"}
        </p>

        <div className="memory-chip-row">
          {selectedAgent ? <span className="filter-chip filter-chip-static">分身 · {selectedAgent.name}</span> : null}
          {workspace.selectedType ? (
            <span className="filter-chip filter-chip-static">
              类型 · {memoryTypes.find((item) => item.value === workspace.selectedType)?.label ?? workspace.selectedType}
            </span>
          ) : null}
          {workspace.query ? <span className="filter-chip filter-chip-static">关键词 · {workspace.query}</span> : null}
          {activeFilters === 0 ? <span className="filter-chip filter-chip-static">全部分身 · 全部类型</span> : null}
        </div>

        <div className="memory-receipt-strip">
          <article className="memory-receipt-card">
            <strong>{catalogOverview.sections.length}</strong>
            <span>归档分区</span>
          </article>
          <article className="memory-receipt-card">
            <strong>{activeFilters}</strong>
            <span>筛选条件</span>
          </article>
          <article className="memory-receipt-card">
            <strong>{mergedCount > 0 ? mergedCount : 0}</strong>
            <span>{mergedCount > 0 ? "重复摘录已折叠" : "暂无重复摘录"}</span>
          </article>
        </div>
      </section>

      <section className="board-grid">
        <article className="panel">
          <p className="eyebrow">共享基座</p>
          <h3 className="panel-title">{catalogOverview.sharedUniqueCount} 组</h3>
          <p className="panel-copy">
            {catalogOverview.sharedUniqueCount > 0
              ? "这些摘录更接近人物档案的公共底稿，会在多个版本之间被反复引用。"
              : "当前结果里还没有共享基座记忆，说明筛选条件已经把视角收得很窄。"}
          </p>
        </article>

        <article className="panel">
          <p className="eyebrow">当前范围</p>
          <h3 className="panel-title">{selectedAgent?.name ?? "全部分身"}</h3>
          <p className="panel-copy">
            {selectedAgent
              ? `当前正在查看 ${getModeLabel(selectedAgent.mode)} 取向的记忆目录，会同时包含共享基座记忆与这个分身独有的沉淀。`
              : "当前展示的是所有分身可见的记忆集合，适合先粗看整体沉淀结构。"}
          </p>
        </article>

        <article className="panel">
          <p className="eyebrow">浏览提示</p>
          <h3 className="panel-title">
            {workspace.query ??
              memoryTypes.find((item) => item.value === workspace.selectedType)?.label ??
              "从共享底稿开始"}
          </h3>
          <p className="panel-copy">
            {workspace.query
              ? "当前结果已经按关键词做过一轮文本筛选，适合直接核对主题命中是否准确。"
              : workspace.selectedType
                ? "当前结果已经被类型收窄，可以直接判断这一类记忆的沉淀是否过强或过弱。"
                : "建议先看共享基座，再看各分身私有页边，判断哪些差异是真正长出来的。"}
          </p>
        </article>
      </section>

      <section id="catalog" className="panel memory-catalog-panel">
        <div className="panel-header-row">
          <div>
            <p className="eyebrow">Catalog</p>
            <h3 className="panel-title">记忆目录</h3>
          </div>
          <div className="memory-catalog-header-meta">
            <span className="note-badge">{catalogOverview.uniqueEntries} 组目录</span>
            {mergedCount > 0 ? <span className="note-badge">由 {workspace.items.length} 条结果折叠而来</span> : null}
          </div>
        </div>

        <p className="panel-copy memory-catalog-intro">
          目录会先把共享基座放在前面，再把各分身的私有沉淀拆成独立区块，方便你判断哪些内容是共同底稿，哪些只是某个版本的近期生长。
        </p>

        <MemoryCatalog items={workspace.items} agents={workspace.agents} returnHref={currentHref} />
      </section>
    </WorkspaceFrame>
  );
}
