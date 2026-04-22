import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, test, vi } from "vitest";

const { router, updateMemoryMock } = vi.hoisted(() => ({
  router: {
    push: vi.fn(),
    refresh: vi.fn(),
  },
  updateMemoryMock: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => router,
}));

vi.mock("../../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../../lib/api")>("../../lib/api");
  return {
    ...actual,
    updateMemory: updateMemoryMock,
  };
});

import { MemoryEditForm } from "../memory-edit-form";

beforeEach(() => {
  router.push.mockReset();
  router.refresh.mockReset();
  updateMemoryMock.mockReset();
});

function createHistory() {
  return {
    memory_id: "memory-1",
    origin_summary: "这条记忆当前归在 关于她 · 陪伴版 这个分身下。它来自对话后的反思沉淀，偏向阶段性观察和关系理解。",
    evidences: [
      {
        id: "evidence-1",
        memory_id: "memory-1",
        evidence_type: "chat_message" as const,
        source_id: "message-1",
        label: "用户消息",
        excerpt: "谢谢你一直陪我，我今天又想起海边那段很慢的对话。",
        created_at: "2026-04-21T08:36:00",
      },
    ],
    revisions: [
      {
        id: "rev-1",
        memory_id: "memory-1",
        editor: "manual",
        before_summary: "系统最初把它写得更笼统。",
        after_summary: "最近这版更容易把海边相关话题判成高优先。",
        before_importance: 0.52,
        after_importance: 0.74,
        before_confidence: 0.63,
        after_confidence: 0.81,
        before_status: "active",
        after_status: "active",
        created_at: "2026-04-21T09:10:00",
      },
    ],
    import_jobs: [
      {
        id: "import-1",
        subject_id: "subject-1",
        source_type: "chat" as const,
        status: "completed",
        source_path: "imports/import-1/chat.txt",
        original_filename: "chat.txt",
        created_at: "2026-04-20T19:20:00",
      },
    ],
  };
}

function createMemory() {
  return {
    id: "memory-1",
    memory_type: "reflection",
    summary: "最近这版更容易把海边相关话题判成高优先。",
    importance: 0.74,
    confidence: 0.81,
    status: "active" as const,
    agent_id: "agent-1",
  };
}

test("renders memory edit form with fallback hint and seeded values", () => {
  render(
    <MemoryEditForm
      memory={createMemory()}
      history={createHistory()}
      source="fallback"
      scopeLabel="关于她 · 陪伴版"
      returnHref="/memories"
      returnLabel="返回记忆目录"
    />,
  );

  expect(screen.getByLabelText("修正后的摘要")).toBeInTheDocument();
  expect(screen.getByDisplayValue("最近这版更容易把海边相关话题判成高优先。")).toBeInTheDocument();
  expect(screen.getByText("当前打开的是演示数据。你可以先确定表单结构和字段手感，等真实接口接上后这里就会直接保存。")).toBeInTheDocument();
  expect(screen.getByText("保存这条纠偏")).toBeInTheDocument();
  expect(screen.getByText("来源说明")).toBeInTheDocument();
  expect(screen.getByText("导入任务")).toBeInTheDocument();
  expect(screen.getByText("chat.txt")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "打开这次导入" })).toHaveAttribute(
    "href",
    "/imports?subject=subject-1&job=import-1&focus_memory=memory-1",
  );
  expect(screen.getByText("引用片段")).toBeInTheDocument();
  expect(screen.getByText("用户消息")).toBeInTheDocument();
  expect(screen.getByText("校订记录")).toBeInTheDocument();
  expect(screen.getByText("本次调整了：摘要、重要度、置信度")).toBeInTheDocument();
});

test("redirects back to the import page after saving a live correction from imports", async () => {
  updateMemoryMock.mockResolvedValue({
    ...createMemory(),
    summary: "她最近会把海边相关回忆当成更高优先级。",
    status: "corrected",
  });

  const user = userEvent.setup();

  render(
    <MemoryEditForm
      memory={createMemory()}
      history={createHistory()}
      source="live"
      scopeLabel="关于她 · 陪伴版"
      returnHref="/imports?subject=subject-1&job=import-1&focus_memory=memory-1"
      returnLabel="返回导入记录"
    />,
  );

  const summaryField = screen.getByLabelText("修正后的摘要");
  await user.clear(summaryField);
  await user.type(summaryField, "她最近会把海边相关回忆当成更高优先级。");
  await user.click(screen.getByRole("button", { name: "保存这条纠偏" }));

  await waitFor(() =>
    expect(updateMemoryMock).toHaveBeenCalledWith("memory-1", {
      summary: "她最近会把海边相关回忆当成更高优先级。",
      importance: 0.74,
      confidence: 0.81,
      status: "active",
    }),
  );

  await waitFor(() =>
    expect(router.push).toHaveBeenCalledWith(
      "/imports?subject=subject-1&job=import-1&focus_memory=memory-1&corrected=1",
    ),
  );
  expect(router.refresh).not.toHaveBeenCalled();
});
