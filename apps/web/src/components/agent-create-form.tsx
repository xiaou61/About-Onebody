"use client";

import { useState, useTransition } from "react";

import {
  createAgent,
  type AgentMode,
  type DataSource,
  type PersonaCoreOption,
  getModeLabel,
} from "../lib/api";

type AgentCreateFormProps = {
  personaCores: PersonaCoreOption[];
  source: DataSource;
};

const modeOptions: { value: AgentMode; label: string }[] = [
  { value: "companion", label: "陪伴" },
  { value: "original", label: "原貌" },
  { value: "growth", label: "成长" },
];

export function AgentCreateForm({ personaCores, source }: AgentCreateFormProps) {
  const [name, setName] = useState("关于她 · 陪伴版");
  const [selectedPersonaCoreId, setSelectedPersonaCoreId] = useState(
    personaCores[0]?.id ?? "",
  );
  const [mode, setMode] = useState<AgentMode>("companion");
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const selectedPersonaCore = personaCores.find((item) => item.id === selectedPersonaCoreId);
  const canSubmit =
    personaCores.length > 0 &&
    source === "live" &&
    Boolean(selectedPersonaCore?.user_id) &&
    Boolean(selectedPersonaCore?.subject_id);

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedPersonaCoreId) {
      setMessage("请先选择一个人格基座。");
      return;
    }

    if (source !== "live") {
      setMessage("当前还是演示数据模式，等后端连通后就可以真正创建分身。");
      return;
    }

    if (!selectedPersonaCore?.user_id || !selectedPersonaCore.subject_id) {
      setMessage("所选人格基座缺少归属信息，暂时无法创建分身。");
      return;
    }

    const userId = selectedPersonaCore.user_id;
    const subjectId = selectedPersonaCore.subject_id;

    setMessage(null);
    startTransition(async () => {
      try {
        const created = await createAgent({
          userId,
          subjectId,
          personaCoreId: selectedPersonaCoreId,
          name,
          mode,
        });
        setMessage(`已提交创建请求：${created.name}`);
      } catch (error) {
        setMessage(error instanceof Error ? error.message : "创建失败，请稍后再试。");
      }
    });
  }

  return (
    <form className="panel form-panel" onSubmit={handleSubmit}>
      <div className="form-header">
        <p className="eyebrow">Create Agent</p>
        <h1 className="panel-title">新建一个分身</h1>
        <p className="panel-copy">
          这里不强调“智能体感”，而是强调角色感。先确定人格基座，再决定这个版本和用户要保持怎样的距离。
        </p>
      </div>

      {source === "fallback" ? (
        <div className="feedback-banner" role="status">
          当前页面展示的是演示基座。等后端服务和真实数据接上后，这里会直接创建到你的工作区。
        </div>
      ) : null}

      {message ? (
        <div className="feedback-banner feedback-banner-strong" role="status">
          {message}
        </div>
      ) : null}

      <div className="field-grid">
        <div className="field">
          <label htmlFor="name">Agent 名称</label>
          <input
            id="name"
            name="name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="例如：关于她 · 原貌版"
          />
        </div>

        <div className="field">
          <label htmlFor="personaCoreId">人格基座</label>
          <select
            id="personaCoreId"
            name="personaCoreId"
            value={selectedPersonaCoreId}
            onChange={(event) => setSelectedPersonaCoreId(event.target.value)}
          >
            {personaCores.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </div>

        <div className="field field-wide">
          <label htmlFor="mode">关系模式</label>
          <div id="mode" className="choice-row">
            {modeOptions.map((item) => (
              <button
                key={item.value}
                type="button"
                className={`chip${mode === item.value ? " chip-active" : ""}`}
                aria-pressed={mode === item.value}
                onClick={() => setMode(item.value)}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        <div className="field field-wide">
          <label htmlFor="notes">创建说明</label>
          <textarea
            id="notes"
            name="notes"
            rows={5}
            defaultValue="希望这个版本保留她温和的表达方式，但不要太像客服，也不要太像通用 AI 助手。"
          />
        </div>
      </div>

      <div className="form-footer">
        <div className="selection-card">
          <span className="selection-label">当前选择</span>
          <strong>{name}</strong>
          <span className="selection-meta">
            关系模式：{getModeLabel(mode)}
          </span>
          <span className="selection-meta">
            绑定到人格基座：
            {selectedPersonaCore?.name ?? "未选择"}
          </span>
        </div>

        <div className="form-actions">
          <button type="button" className="secondary-button">
            保存草稿
          </button>
          <button type="submit" className="primary-button" disabled={!canSubmit || isPending}>
            {isPending ? "正在提交..." : "创建分身"}
          </button>
        </div>
      </div>
    </form>
  );
}
