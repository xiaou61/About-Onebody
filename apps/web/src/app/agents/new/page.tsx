import { AgentCreateForm } from "../../../components/agent-create-form";
import { WorkspaceFrame } from "../../../components/workspace-frame";
import { getPersonaCoreCatalogue } from "../../../lib/api";

export default async function NewAgentPage() {
  const personaCatalogue = await getPersonaCoreCatalogue();

  return (
    <WorkspaceFrame
      eyebrow="Agent Studio"
      title="新建分身"
      description="不要急着定义模型参数，先定义这个版本的关系位置。"
      source={personaCatalogue.source}
      navItems={[
        { href: "/", label: "返回工作台" },
        { href: "/agents", label: "查看分身列表" },
        { href: "#editor", label: "编辑器" },
      ]}
      compactRail
    >
      <section id="editor">
        <AgentCreateForm personaCores={personaCatalogue.items} source={personaCatalogue.source} />
      </section>
    </WorkspaceFrame>
  );
}
