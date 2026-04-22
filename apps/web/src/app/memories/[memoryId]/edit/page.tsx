import { notFound } from "next/navigation";

import { MemoryEditForm } from "../../../../components/memory-edit-form";
import { WorkspaceFrame } from "../../../../components/workspace-frame";
import {
  getMemoryEditorWorkspace,
  getMemoryStatusLabel,
  getMemoryTypeLabel,
} from "../../../../lib/api";

type MemoryEditPageProps = {
  params: Promise<{ memoryId: string }>;
  searchParams?: Promise<{ from?: string }>;
};

function resolveScopeLabel(agentId: string | null | undefined, agents: { id: string; name: string }[]): string {
  if (!agentId) {
    return "基座共享";
  }

  return agents.find((agent) => agent.id === agentId)?.name ?? "分身记忆";
}

function appendFocusMemoryToReturnHref(returnHref: string, memoryId: string): string {
  if (!returnHref.startsWith("/imports")) {
    return returnHref;
  }

  const [hrefWithoutHash, hashFragment] = returnHref.split("#", 2);
  const [pathname, queryString = ""] = hrefWithoutHash.split("?", 2);
  const searchParams = new URLSearchParams(queryString);
  searchParams.set("focus_memory", memoryId);

  const nextHref = `${pathname}?${searchParams.toString()}`;
  return hashFragment ? `${nextHref}#${hashFragment}` : nextHref;
}

function resolveReturnLabel(returnHref: string): string {
  if (returnHref.startsWith("/imports")) {
    return "返回导入记录";
  }

  if (returnHref.startsWith("/chat")) {
    return "返回对话现场";
  }

  return "返回记忆目录";
}

export default async function MemoryEditPage({
  params,
  searchParams,
}: MemoryEditPageProps) {
  const { memoryId } = await params;
  const resolvedSearchParams = searchParams ? await searchParams : undefined;
  const workspace = await getMemoryEditorWorkspace(memoryId);

  if (!workspace) {
    notFound();
  }

  const returnHref = appendFocusMemoryToReturnHref(resolvedSearchParams?.from || "/memories", memoryId);
  const returnLabel = resolveReturnLabel(returnHref);
  const scopeLabel = resolveScopeLabel(workspace.memory.agent_id, workspace.agents);

  return (
    <WorkspaceFrame
      eyebrow="Memory Correction"
      title="记忆校订页"
      description="长期记忆不是黑箱结论，而是可以被人工勘误、修正和归档的一页档案。"
      source={workspace.source}
      navItems={[
        { href: "/", label: "返回工作台" },
        { href: returnHref, label: returnLabel },
        { href: "#revision", label: "勘误单" },
        { href: "#record", label: "当前底稿" },
        { href: "#source", label: "导入任务" },
        { href: "#evidence", label: "引用片段" },
        { href: "#history", label: "校订记录" },
      ]}
      compactRail
    >
      <header className="panel page-header">
        <div>
          <p className="eyebrow">Archive Correction</p>
          <h2 className="hero-title">让每条长期记忆都能被看见，也能被修正。</h2>
        </div>
        <p className="hero-copy">
          这里改的不是一句即时回复，而是之后会反复参与检索和表达组织的长期摘录，
          所以更适合把它当成一页档案勘误，而不是临时备注。
        </p>
      </header>

      <section className="board-grid">
        <article className="panel">
          <p className="eyebrow">记忆类型</p>
          <h3 className="panel-title">{getMemoryTypeLabel(workspace.memory.memory_type)}</h3>
          <p className="panel-copy">不同类型会进入不同的上下文拼装路径，这里优先修正摘要和权重。</p>
        </article>

        <article className="panel">
          <p className="eyebrow">归属范围</p>
          <h3 className="panel-title">{scopeLabel}</h3>
          <p className="panel-copy">共享基座会影响同一人格基座下的多个分身，分身记忆只影响当前版本。</p>
        </article>

        <article className="panel">
          <p className="eyebrow">当前状态</p>
          <h3 className="panel-title">{getMemoryStatusLabel(workspace.memory.status)}</h3>
          <p className="panel-copy">你可以继续使用、手工纠偏，或先把它归档，避免继续参与主检索。</p>
        </article>
      </section>

      <section id="revision">
        <MemoryEditForm
          memory={workspace.memory}
          history={workspace.history}
          source={workspace.source}
          scopeLabel={scopeLabel}
          returnHref={returnHref}
          returnLabel={returnLabel}
        />
      </section>
    </WorkspaceFrame>
  );
}
