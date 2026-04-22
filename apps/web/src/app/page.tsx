import { AgentRoster } from "../components/agent-roster";
import { WorkspaceFrame } from "../components/workspace-frame";
import { getDashboardSnapshot } from "../lib/api";

export default async function HomePage() {
  const snapshot = await getDashboardSnapshot();
  const highlightedPersona = snapshot.personaCores[0];
  const archiveLead = snapshot.archiveItems[0];

  return (
    <WorkspaceFrame
      eyebrow="About Her"
      title="关于她"
      description="把记忆整理成可对话的人格，不把它做成一块发光的 AI 面板。"
      source={snapshot.source}
      navItems={[
        { href: "#subjects", label: "人物档案" },
        { href: "#personas", label: "人格基座" },
        { href: "/agents", label: "分身列表" },
        { href: "/memories", label: "记忆查看器" },
        { href: "/imports", label: "导入任务" },
        { href: "/agents/new", label: "新建分身" },
      ]}
    >
        <header className="hero-panel panel">
          <div>
            <p className="eyebrow">Workspace</p>
            <h2 className="hero-title">更像一本工作中的档案册，而不是一个喊着智能的控制台。</h2>
          </div>
          <p className="hero-copy">
            先整理人物，再拆出人格基座，最后生成多个版本的分身。每一个版本都共享来源，但拥有自己的关系状态和成长路径。
          </p>
        </header>

        <section className="summary-strip" aria-label="Workspace summary">
          <article className="summary-tile panel">
            <span className="summary-number">{snapshot.personaCores.length}</span>
            <span className="summary-label">人格基座</span>
          </article>
          <article className="summary-tile panel">
            <span className="summary-number">{snapshot.agents.length}</span>
            <span className="summary-label">运行分身</span>
          </article>
          <article className="summary-tile panel">
            <span className="summary-number">{snapshot.archiveItems.length}</span>
            <span className="summary-label">档案批次</span>
          </article>
        </section>

        <section className="home-ledger-layout">
          <article className="panel dossier-panel">
            <div className="panel-header-row">
              <div>
                <p className="eyebrow">Dossier Brief</p>
                <h3 className="panel-title">当前档案重心</h3>
              </div>
              <span className="note-badge">{snapshot.subjectName}</span>
            </div>
            <p className="panel-copy">
              现在最值得继续补强的是可追溯资料与人格拆分之间的那一层：让导入材料先变成基座，再让不同分身沿着不同关系状态长出自己的记忆边缘。
            </p>

            <div className="editorial-brief-grid">
              <article className="brief-card">
                <span className="brief-label">当前基座</span>
                <strong>{highlightedPersona?.name ?? "还没有基座"}</strong>
                <p>{highlightedPersona?.summary ?? "先收齐聊天与影像资料，再开始人格拆分。"}</p>
              </article>
              <article className="brief-card">
                <span className="brief-label">最新入册</span>
                <strong>{archiveLead?.title ?? "等待新资料"}</strong>
                <p>{archiveLead?.detail ?? "下一次导入会从这里开始补证据链。"}</p>
              </article>
            </div>
          </article>

          <article className="panel dispatch-panel">
            <div className="panel-header-row">
              <div>
                <p className="eyebrow">Current Route</p>
                <h3 className="panel-title">继续推进的顺序</h3>
              </div>
              <a className="text-link" href="/imports">
                去补资料
              </a>
            </div>

            <div className="dispatch-list">
              <article className="dispatch-step">
                <span className="dispatch-index">01</span>
                <div>
                  <strong>导入原始材料</strong>
                  <p>把聊天记录、照片和视频收进本地档案夹，确保每一条后续记忆都有来处。</p>
                </div>
              </article>
              <article className="dispatch-step">
                <span className="dispatch-index">02</span>
                <div>
                  <strong>沉淀共享基座</strong>
                  <p>先形成稳定的人物底稿，再决定哪些部分应该被多个版本共同继承。</p>
                </div>
              </article>
              <article className="dispatch-step">
                <span className="dispatch-index">03</span>
                <div>
                  <strong>分化多个版本</strong>
                  <p>让每个分身在持续对话里保留自己的关系状态、表达节奏和新增记忆。</p>
                </div>
              </article>
            </div>
          </article>
        </section>

        <section className="board-grid">
          <article id="subjects" className="panel">
            <p className="eyebrow">Current Subject</p>
            <h3 className="panel-title">{snapshot.subjectName}</h3>
            <p className="panel-copy">
              已整理出基础聊天档案、影像资料和第一版人物摘要，适合继续做人格拆分。
            </p>
          </article>

          <article id="personas" className="panel">
            <p className="eyebrow">Persona Core</p>
            <h3 className="panel-title">{highlightedPersona?.name ?? "还没有基座"}</h3>
            <p className="panel-copy">
              {highlightedPersona?.summary ??
                "核心气质偏安静、细腻、克制。资料里能明显看到她对海边、旧照片和慢节奏谈话的偏爱。"}
            </p>
          </article>

          <article id="imports" className="panel">
            <p className="eyebrow">Archive</p>
            <ul className="quiet-list">
              {snapshot.archiveItems.map((item) => (
                <li key={item.title}>
                  <strong>{item.title}</strong>
                  <span>{item.detail}</span>
                </li>
              ))}
            </ul>
          </article>
        </section>

        <section id="agents" className="panel">
          <div className="panel-header-row">
            <div>
              <p className="eyebrow">Agents</p>
              <h3 className="panel-title">当前分身</h3>
            </div>
            <a className="text-link" href="/agents">
              查看全部分身
            </a>
          </div>

          <AgentRoster agents={snapshot.agents} personaCores={snapshot.personaCores} />
        </section>

        <section className="panel">
          <div className="panel-header-row">
            <div>
              <p className="eyebrow">Import Desk</p>
              <h3 className="panel-title">继续导入资料</h3>
            </div>
            <a className="text-link" href="/imports">
              打开导入任务页
            </a>
          </div>
          <p className="panel-copy">
            想把新聊天记录、照片整理包或者纪念视频继续收入档案，可以直接去资料入册台创建新任务。
          </p>
        </section>

        <section className="panel">
          <div className="panel-header-row">
            <div>
              <p className="eyebrow">Memory Room</p>
              <h3 className="panel-title">检查长期记忆</h3>
            </div>
            <a className="text-link" href="/memories">
              打开记忆查看器
            </a>
          </div>
          <p className="panel-copy">
            如果你想确认系统到底记住了什么、哪些内容属于共享基座、哪些来自某个分身的最近演化，可以直接进记忆页查看。
          </p>
        </section>
    </WorkspaceFrame>
  );
}
