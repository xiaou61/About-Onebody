import {
  type AgentRecord,
  type PersonaCoreOption,
  getModeLabel,
  getStatusLabel,
} from "../lib/api";

type AgentRosterProps = {
  agents: AgentRecord[];
  personaCores: PersonaCoreOption[];
  emptyTitle?: string;
  emptyCopy?: string;
};

export function AgentRoster({
  agents,
  personaCores,
  emptyTitle = "还没有分身",
  emptyCopy = "可以先从一个人格基座开始，逐步拆出原貌版、陪伴版和成长版。",
}: AgentRosterProps) {
  if (agents.length === 0) {
    return (
      <div className="empty-state">
        <h4>{emptyTitle}</h4>
        <p>{emptyCopy}</p>
      </div>
    );
  }

  return (
    <div className="roster-grid">
      {agents.map((agent) => {
        const boundPersona = personaCores.find((item) => item.id === agent.persona_core_id);

        return (
          <article key={agent.id} className="roster-card">
            <div className="roster-card-header">
              <div>
                <p className="eyebrow">Agent</p>
                <h4>{agent.name}</h4>
              </div>
              <span className="status-pill">{getStatusLabel(agent.status)}</span>
            </div>

            <div className="meta-row">
              <span className="mode-pill">{getModeLabel(agent.mode)}</span>
              <span>{boundPersona?.name ?? "未绑定人格基座"}</span>
            </div>

            <p className="roster-copy">
              {boundPersona?.summary ??
                "这个版本会继承同一个人格基座，但关系状态与长期记忆会继续独立生长。"}
            </p>

            <div className="roster-actions">
              <a className="text-link" href={`/chat/${agent.id}`}>
                进入对谈
              </a>
              <a className="subtle-link" href="/agents/new">
                再拆一个相近版本
              </a>
            </div>
          </article>
        );
      })}
    </div>
  );
}
