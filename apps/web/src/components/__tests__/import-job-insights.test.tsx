import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { ImportJobInsights } from "../import-job-insights";

const scrollIntoViewMock = vi.fn();

Object.defineProperty(HTMLElement.prototype, "scrollIntoView", {
  configurable: true,
  value: scrollIntoViewMock,
});

function createImportJobInsightsProps() {
  return {
    job: {
      id: "job-1",
      user_id: "user-1",
      subject_id: "subject-1",
      source_type: "chat" as const,
      status: "completed",
      storage_type: "local_fs",
      source_path: "imports/job-1/chat.txt",
      original_filename: "chat.txt",
      created_at: "2026-04-20T19:20:00",
    },
    insights: {
      job_id: "job-1",
      persona_core_id: "core-1",
      persona_core_name: "关于她 · 基座",
      memory_count: 1,
      evidence_count: 1,
      source_label: "chat.txt · 她",
      latest_excerpt: "她会轻声提醒：说慢一点也没关系。",
      memory_type_counts: { style_sample: 1 },
      recent_memories: [
        {
          id: "memory-1",
          memory_type: "style_sample",
          summary: "她的表达样本：说慢一点也没关系。",
          importance: 0.54,
          confidence: 0.74,
          created_at: "2026-04-20T19:26:00",
        },
      ],
      recent_evidences: [
        {
          id: "evidence-1",
          memory_id: "memory-1",
          memory_type: "style_sample",
          memory_summary: "她的表达样本：说慢一点也没关系。",
          label: "chat.txt · 她",
          excerpt: "说慢一点也没关系。",
          created_at: "2026-04-20T19:26:00",
        },
      ],
    },
  };
}

beforeEach(() => {
  scrollIntoViewMock.mockClear();
});

test("builds correction links that can return to the highlighted import job", () => {
  const props = createImportJobInsightsProps();

  render(<ImportJobInsights {...props} />);

  expect(screen.getByRole("link", { name: "去纠偏" })).toHaveAttribute(
    "href",
    "/memories/memory-1/edit?from=%2Fimports%3Fsubject%3Dsubject-1%26job%3Djob-1%26focus_memory%3Dmemory-1",
  );
  expect(screen.getByRole("link", { name: "查看并纠偏" })).toHaveAttribute(
    "href",
    "/memories/memory-1/edit?from=%2Fimports%3Fsubject%3Dsubject-1%26job%3Djob-1%26focus_memory%3Dmemory-1",
  );
});

test("highlights and scrolls to the corrected memory when focus_memory is present", async () => {
  const props = createImportJobInsightsProps();
  const { container } = render(
    <ImportJobInsights {...props} focusedMemoryId="memory-1" showFocusedMemoryHint />,
  );

  expect(screen.getByText("刚保存的纠偏已经回写到这次导入，你可以继续核对下面的记忆摘要和证据片段。")).toBeInTheDocument();
  expect(screen.getByText("刚完成纠偏，回到这里继续核对证据。").closest("article")).toHaveClass("import-memory-focused");
  expect(screen.getByText("说慢一点也没关系。").closest("article")).toHaveClass("archive-card-focused");
  expect(container.querySelector("details")).toHaveAttribute("open");

  await waitFor(() => expect(scrollIntoViewMock).toHaveBeenCalled());
});
