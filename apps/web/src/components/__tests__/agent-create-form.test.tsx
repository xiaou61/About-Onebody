import { render, screen } from "@testing-library/react";

import { AgentCreateForm } from "../agent-create-form";

test("renders create agent form", () => {
  render(
    <AgentCreateForm
      personaCores={[{ id: "p1", name: "关于她-基座" }]}
      source="fallback"
    />,
  );
  expect(screen.getByLabelText("Agent 名称")).toBeInTheDocument();
  expect(screen.getByText("当前页面展示的是演示基座。等后端服务和真实数据接上后，这里会直接创建到你的工作区。")).toBeInTheDocument();
});
