import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, test, vi } from "vitest";

const { router, sendChatMessageMock } = vi.hoisted(() => ({
  router: {
    replace: vi.fn(),
    refresh: vi.fn(),
  },
  sendChatMessageMock: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => router,
}));

vi.mock("../../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../../lib/api")>("../../lib/api");
  return {
    ...actual,
    sendChatMessage: sendChatMessageMock,
  };
});

import { ChatComposer } from "../chat-composer";

beforeEach(() => {
  router.replace.mockReset();
  router.refresh.mockReset();
  sendChatMessageMock.mockReset();
  window.localStorage.clear();
});

test("restores the saved draft from local storage", async () => {
  window.localStorage.setItem("about-her:chat-draft:mock-agent-1:mock-session-1", "我想继续补那张旧照片的细节。");

  render(<ChatComposer agentId="mock-agent-1" sessionId="mock-session-1" source="live" />);

  await waitFor(() =>
    expect(screen.getByLabelText("继续这段对谈")).toHaveValue("我想继续补那张旧照片的细节。"),
  );
  expect(screen.getByText("草稿已暂存在本地")).toBeInTheDocument();
});

test("submits with ctrl enter and clears the saved draft", async () => {
  sendChatMessageMock.mockResolvedValue({
    session_id: "mock-session-9",
    assistant_message: "我们可以继续从那张照片里最像她的细节开始。",
  });

  const user = userEvent.setup();
  render(<ChatComposer agentId="mock-agent-1" sessionId="mock-session-1" source="live" />);

  const textarea = screen.getByLabelText("继续这段对谈");
  await user.type(textarea, "今天我还想继续讲那张旧照片。");
  await user.keyboard("{Control>}{Enter}{/Control}");

  await waitFor(() =>
    expect(sendChatMessageMock).toHaveBeenCalledWith({
      agentId: "mock-agent-1",
      message: "今天我还想继续讲那张旧照片。",
      sessionId: "mock-session-1",
    }),
  );
  await waitFor(() =>
    expect(router.replace).toHaveBeenCalledWith("/chat/mock-agent-1?session=mock-session-9"),
  );
  expect(router.refresh).toHaveBeenCalled();
  expect(window.localStorage.getItem("about-her:chat-draft:mock-agent-1:mock-session-1")).toBeNull();
});
