import { AgentRoster } from "../../components/agent-roster";
import { WorkspaceFrame } from "../../components/workspace-frame";
import { getDashboardSnapshot } from "../../lib/api";

export default async function AgentsPage() {
  const snapshot = await getDashboardSnapshot();

  return (
    <WorkspaceFrame
      eyebrow="Agent Ledger"
      title="分身列表"
      description="多个分身共享同一份历史来源，但不共享正在生长的关系和短期上下文。"
      source={snapshot.source}
      navItems={[
        { href: "/", label: "返回工作台" },
        { href: "#roster", label: "分身档案" },
        { href: "/agents/new", label: "新建分身" },
      ]}
      compactRail
    >
      <header className="panel page-header">
        <div>
          <p className="eyebrow">Roster</p>
          <h2 className="hero-title">同一份人格基座，可以拆成不同关系距离的多个版本。</h2>
        </div>
        <p className="hero-copy">
          这里更像角色目录，不像参数后台。你看到的是每个版本面向用户时的站位，而不是一堆模型开关。
        </p>
      </header>

      <section className="board-grid">
        <article className="panel">
          <p className="eyebrow">正在使用</p>
          <h3 className="panel-title">{snapshot.agents.length} 个分身</h3>
          <p className="panel-copy">建议从原貌版、陪伴版、成长版三种距离开始，再逐步做更细的变体。</p>
        </article>

        <article className="panel">
          <p className="eyebrow">共享来源</p>
          <h3 className="panel-title">{snapshot.personaCores.length} 份基座</h3>
          <p className="panel-copy">基座负责保留可追溯的人格证据，分身负责承接不同运行中的关系状态。</p>
        </article>

        <article className="panel">
          <p className="eyebrow">下一步</p>
          <h3 className="panel-title">继续拆角色</h3>
          <p className="panel-copy">如果你想让某个版本更接住情绪，可以先复制陪伴版，再调整它的关系模式和提示策略。</p>
        </article>
      </section>

      <section id="roster" className="panel">
        <div className="panel-header-row">
          <div>
            <p className="eyebrow">Roster Detail</p>
            <h3 className="panel-title">全部分身档案</h3>
          </div>
          <a className="text-link" href="/agents/new">
            去创建新版本
          </a>
        </div>

        <AgentRoster
          agents={snapshot.agents}
          personaCores={snapshot.personaCores}
          emptyTitle="这里暂时还没有分身"
          emptyCopy="先从一个基座开始创建第一个版本，后续再围绕关系距离继续复制和演化。"
        />
      </section>
    </WorkspaceFrame>
  );
}
