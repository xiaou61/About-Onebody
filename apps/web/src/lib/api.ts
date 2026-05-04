const DEFAULT_API_BASE_URL = "http://localhost:8000";
const DEFAULT_SUBJECT_NAME = "她";
const ARCHIVE_ITEMS = [
  {
    title: "聊天记录归档",
    detail: "2,431 条消息 · 已拆出事件线索",
  },
  {
    title: "照片整理包",
    detail: "64 张图片 · 待做视觉摘要",
  },
  {
    title: "纪念视频",
    detail: "3 段片段 · 待抽帧与转写",
  },
];

export type DataSource = "live" | "fallback";

export type PersonaCoreOption = {
  id: string;
  name: string;
  user_id?: string;
  subject_id?: string;
  summary?: string | null;
  is_active?: boolean;
};

export type AgentRecord = {
  id: string;
  user_id: string;
  subject_id: string;
  persona_core_id: string;
  name: string;
  mode: string;
  status: string;
};

export type AgentMode = "companion" | "original" | "growth";

export type AgentCreatePayload = {
  userId: string;
  subjectId: string;
  personaCoreId: string;
  name: string;
  mode: AgentMode;
};

export type DashboardSnapshot = {
  subjectName: string;
  personaCores: PersonaCoreOption[];
  agents: AgentRecord[];
  archiveItems: { title: string; detail: string }[];
  source: DataSource;
};

export type SubjectRecord = {
  id: string;
  user_id: string;
  name: string;
  description?: string | null;
};

export type ImportSourceType = "chat" | "image" | "video" | "audio" | "archive";

export type ImportJobRecord = {
  id: string;
  user_id: string;
  subject_id: string;
  source_type: ImportSourceType;
  status: string;
  storage_type: string;
  source_path?: string | null;
  original_filename?: string | null;
  created_at: string;
};

export type ImportJobInsightsRecord = {
  job_id: string;
  persona_core_id?: string | null;
  persona_core_name?: string | null;
  memory_count: number;
  evidence_count: number;
  source_label?: string | null;
  latest_excerpt?: string | null;
  memory_type_counts: Record<string, number>;
  recent_memories: Array<{
    id: string;
    memory_type: string;
    summary: string;
    importance: number;
    confidence: number;
    created_at: string;
  }>;
  recent_evidences: Array<{
    id: string;
    memory_id: string;
    memory_type: string;
    memory_summary: string;
    label: string;
    excerpt: string;
    created_at: string;
  }>;
};

export type UploadImportAssetResponse = {
  relative_path: string;
  mime_type: string;
  size_bytes: number;
};

export type ImportWorkspace = {
  source: DataSource;
  subjects: SubjectRecord[];
  importJobs: ImportJobRecord[];
  activeSubjectId?: string;
};

export type ImportGraphWorkspace = {
  source: DataSource;
  graphHistory: ChatGraphHistoryRecord | null;
};

export type ChatSessionRecord = {
  id: string;
  agent_id: string;
  user_id: string;
  title: string;
  created_at: string;
  message_count: number;
  last_message_preview?: string | null;
  last_message_at?: string | null;
};

export type ChatMessageRecord = {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
};

export type ChatStreamResult = {
  session_id: string;
  assistant_message: string;
};

export type ChatStreamHandlers = {
  onSession?: (sessionId: string) => void;
  onDelta?: (delta: string) => void;
  onDone?: (result: ChatStreamResult) => void;
};

export type ChatGraphCheckpointRecord = {
  node: string;
  phase?: string | null;
  status: string;
  started_at?: string | null;
  completed_at?: string | null;
  duration_ms?: number | null;
  [key: string]: unknown;
};

export type ChatGraphWarningRecord = {
  code: string;
  message: string;
  level: string;
  node?: string | null;
};

export type ChatGraphTraceRecord = {
  status: string;
  latest_node?: string | null;
  stages: Record<string, ChatGraphCheckpointRecord>;
  timeline: ChatGraphCheckpointRecord[];
  warnings: ChatGraphWarningRecord[];
  reflection_enqueued?: boolean | null;
  reflection_status?: string | null;
};

export type ChatGraphHistoryCheckpointRecord = {
  thread_id: string;
  checkpoint_id?: string | null;
  created_at?: string | null;
  next_nodes: string[];
  status: string;
  latest_node?: string | null;
  trace: ChatGraphTraceRecord;
  values: Record<string, unknown>;
};

export type ChatGraphHistoryRecord = {
  session_id: string;
  thread_id: string;
  current: ChatGraphHistoryCheckpointRecord;
  history: ChatGraphHistoryCheckpointRecord[];
};

export type MemoryRecord = {
  id: string;
  user_id?: string;
  subject_id?: string;
  persona_core_id?: string;
  memory_type: string;
  summary: string;
  importance: number;
  confidence: number;
  happened_at?: string | null;
  valid_from?: string | null;
  valid_to?: string | null;
  status?: string;
  agent_id?: string | null;
  created_at?: string | null;
};

export type MemoryStatus = "active" | "archived" | "corrected";

export type MemoryUpdatePayload = {
  summary?: string;
  importance?: number;
  confidence?: number;
  status?: MemoryStatus;
};

export type MemoryRevisionRecord = {
  id: string;
  memory_id: string;
  editor: string;
  before_summary: string;
  after_summary: string;
  before_importance: number;
  after_importance: number;
  before_confidence: number;
  after_confidence: number;
  before_status: string;
  after_status: string;
  created_at: string;
};

export type MemoryEvidenceRecord = {
  id: string;
  memory_id: string;
  evidence_type: string;
  source_id?: string | null;
  label: string;
  excerpt: string;
  created_at: string;
};

export type MemoryImportJobRecord = {
  id: string;
  subject_id: string;
  source_type: string;
  status: string;
  source_path?: string | null;
  original_filename?: string | null;
  created_at: string;
};

export type MemoryHistoryRecord = {
  memory_id: string;
  origin_summary: string;
  evidences: MemoryEvidenceRecord[];
  revisions: MemoryRevisionRecord[];
  import_jobs: MemoryImportJobRecord[];
};

export type RelationshipStateRecord = {
  trust: number;
  intimacy: number;
};

export type ProfileSnapshotRecord = {
  summary: string;
  memory_count: number;
};

export type AgentContextRecord = {
  agent_id: string;
  persona_core_id: string;
  session_id?: string | null;
  recent_turn_count: number;
  relationship_state: RelationshipStateRecord;
  profile_snapshot: ProfileSnapshotRecord;
  memory_items: MemoryRecord[];
};

export type AgentRagPreviewMemoryEvidenceRecord = {
  label: string;
  excerpt: string;
  evidence_type: string;
  created_at?: string | null;
};

export type AgentRagPreviewMemoryRecord = {
  id: string;
  memory_type: string;
  summary: string;
  importance: number;
  confidence: number;
  agent_id?: string | null;
  created_at?: string | null;
  evidences: AgentRagPreviewMemoryEvidenceRecord[];
};

export type AgentRagPreviewSourceChunkRecord = {
  id: string;
  source_name: string;
  speaker: string;
  content_text: string;
  raw_timestamp?: string | null;
  score: number;
};

export type AgentRagPreviewRecord = {
  agent_id: string;
  query: string;
  retrieval_plan: {
    original_query: string;
    semantic_query: string;
    keywords: string[];
    expanded_queries: string[];
    source: string;
  };
  memory_count: number;
  source_chunk_count: number;
  memories: AgentRagPreviewMemoryRecord[];
  source_chunks: AgentRagPreviewSourceChunkRecord[];
};

export type AgentChatWorkspace = {
  source: DataSource;
  agent: AgentRecord;
  personaCore?: PersonaCoreOption;
  sessions: ChatSessionRecord[];
  activeSessionId?: string;
  messages: ChatMessageRecord[];
  context: AgentContextRecord;
  graphHistory?: ChatGraphHistoryRecord | null;
  ragPreview?: AgentRagPreviewRecord | null;
};

export type MemoryWorkspace = {
  source: DataSource;
  agents: AgentRecord[];
  selectedAgentId?: string;
  selectedType?: string;
  query?: string;
  items: MemoryRecord[];
};

export type MemoryEditorWorkspace = {
  source: DataSource;
  agents: AgentRecord[];
  memory: MemoryRecord;
  history: MemoryHistoryRecord;
};

type JsonRequestInit = RequestInit & {
  next?: NextFetchRequestConfig;
};

export function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? DEFAULT_API_BASE_URL;
}

function withBaseUrl(path: string): string {
  return `${getApiBaseUrl()}${path}`;
}

async function fetchJson<T>(path: string, init?: JsonRequestInit): Promise<T> {
  const response = await fetch(withBaseUrl(path), {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    throw new Error(await buildErrorMessage(response, `API ${path} 请求失败`));
  }

  return (await response.json()) as T;
}

async function buildErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: string };
    if (typeof payload.detail === "string" && payload.detail.trim()) {
      return payload.detail;
    }
  } catch {}

  return `${fallback}: ${response.status}`;
}

function parseSseBlock(block: string): { event?: string; data?: string } | null {
  const lines = block
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  if (lines.length === 0) {
    return null;
  }

  const payload: { event?: string; data?: string } = {};
  for (const line of lines) {
    if (line.startsWith("event:")) {
      payload.event = line.slice("event:".length).trim();
      continue;
    }
    if (line.startsWith("data:")) {
      payload.data = line.slice("data:".length).trim();
    }
  }

  return payload;
}

async function readChatEventStream(
  response: Response,
  handlers?: ChatStreamHandlers,
): Promise<ChatStreamResult> {
  if (!response.body) {
    throw new Error("对话流没有返回可读取内容。");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let donePayload: ChatStreamResult | null = null;

  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value ?? new Uint8Array(), { stream: !done });
    buffer = buffer.replace(/\r\n/g, "\n");

    let boundaryIndex = buffer.indexOf("\n\n");
    while (boundaryIndex >= 0) {
      const rawBlock = buffer.slice(0, boundaryIndex);
      buffer = buffer.slice(boundaryIndex + 2);
      const block = parseSseBlock(rawBlock);

      if (block?.event && block.data) {
        const parsed = JSON.parse(block.data) as Record<string, string>;

        if (block.event === "session" && parsed.session_id) {
          handlers?.onSession?.(parsed.session_id);
        }

        if (block.event === "delta" && parsed.delta) {
          handlers?.onDelta?.(parsed.delta);
        }

        if (block.event === "done" && parsed.session_id && parsed.assistant_message) {
          donePayload = {
            session_id: parsed.session_id,
            assistant_message: parsed.assistant_message,
          };
          handlers?.onDone?.(donePayload);
        }

        if (block.event === "error" && parsed.detail) {
          throw new Error(parsed.detail);
        }
      }

      boundaryIndex = buffer.indexOf("\n\n");
    }

    if (done) {
      break;
    }
  }

  if (!donePayload) {
    throw new Error("对话流提前结束，没有收到完成事件。");
  }

  return donePayload;
}

function mockPersonaCores(): PersonaCoreOption[] {
  return [
    {
      id: "mock-core-1",
      name: "关于她 · 基座",
      user_id: "mock-user",
      subject_id: "mock-subject",
      summary: "保留她安静、克制、会认真回应细节的那一面。",
      is_active: true,
    },
    {
      id: "mock-core-2",
      name: "关于她 · 回忆版基座",
      user_id: "mock-user",
      subject_id: "mock-subject",
      summary: "更强调旧照片、海边和慢节奏谈话这些高频记忆。",
      is_active: true,
    },
  ];
}

function mockSubjects(): SubjectRecord[] {
  return [
    {
      id: "mock-subject",
      user_id: "mock-user",
      name: "她",
      description: "主档案已建立，适合继续导入聊天记录、照片和纪念视频。",
    },
  ];
}

function mockAgents(): AgentRecord[] {
  return [
    {
      id: "mock-agent-1",
      user_id: "mock-user",
      subject_id: "mock-subject",
      persona_core_id: "mock-core-1",
      name: "关于她 · 原貌版",
      mode: "original",
      status: "stable",
    },
    {
      id: "mock-agent-2",
      user_id: "mock-user",
      subject_id: "mock-subject",
      persona_core_id: "mock-core-1",
      name: "关于她 · 陪伴版",
      mode: "companion",
      status: "active",
    },
    {
      id: "mock-agent-3",
      user_id: "mock-user",
      subject_id: "mock-subject",
      persona_core_id: "mock-core-2",
      name: "关于她 · 成长版",
      mode: "growth",
      status: "draft",
    },
  ];
}

function mockImportJobs(): ImportJobRecord[] {
  return [
    {
      id: "mock-import-1",
      user_id: "mock-user",
      subject_id: "mock-subject",
      source_type: "chat",
      status: "completed",
      storage_type: "local_fs",
      source_path: "imports/mock-import-1/wechat-2024.txt",
      original_filename: "wechat-2024.txt",
      created_at: "2026-04-20T19:20:00",
    },
    {
      id: "mock-import-2",
      user_id: "mock-user",
      subject_id: "mock-subject",
      source_type: "image",
      status: "pending",
      storage_type: "local_fs",
      source_path: null,
      original_filename: "seaside-album.zip",
      created_at: "2026-04-21T09:40:00",
    },
  ];
}

function mockImportJobInsights(jobId: string): ImportJobInsightsRecord | undefined {
  if (jobId !== "mock-import-1") {
    return {
      job_id: jobId,
      persona_core_id: null,
      persona_core_name: null,
      memory_count: 0,
      evidence_count: 0,
      source_label: null,
      latest_excerpt: null,
      memory_type_counts: {},
      recent_memories: [],
      recent_evidences: [],
    };
  }

  const recentMemories = [
    {
      id: "mock-import-memory-1",
      memory_type: "fact",
      summary: "她喜欢海边",
      importance: 0.82,
      confidence: 0.9,
      created_at: "2026-04-20T19:24:00",
    },
    {
      id: "mock-import-memory-2",
      memory_type: "profile_trait",
      summary: "她对旧照片和慢节奏谈话的回应更强。",
      importance: 0.7,
      confidence: 0.63,
      created_at: "2026-04-20T19:25:00",
    },
    {
      id: "mock-import-memory-3",
      memory_type: "style_sample",
      summary: "她的表达样本：说慢一点也没关系，我们可以先从照片里那处细节讲起。",
      importance: 0.54,
      confidence: 0.74,
      created_at: "2026-04-20T19:26:00",
    },
  ];
  const recentEvidences = [
    {
      id: "mock-import-evidence-1",
      memory_id: "mock-import-memory-1",
      memory_type: "fact",
      memory_summary: "她喜欢海边",
      label: "wechat-2024.txt · 她",
      excerpt: "我最喜欢海边，风一大一点我就会想多待一会儿。",
      created_at: "2026-04-20T19:24:00",
    },
    {
      id: "mock-import-evidence-2",
      memory_id: "mock-import-memory-3",
      memory_type: "style_sample",
      memory_summary: "她的表达样本：说慢一点也没关系，我们可以先从照片里那处细节讲起。",
      label: "wechat-2024.txt · 她",
      excerpt: "说慢一点也没关系，我们可以先从照片里最像她的那个角落讲起。",
      created_at: "2026-04-20T19:26:00",
    },
    {
      id: "mock-import-evidence-3",
      memory_id: "mock-import-memory-2",
      memory_type: "profile_trait",
      memory_summary: "她对旧照片和慢节奏谈话的回应更强。",
      label: "wechat-2024.txt · 她",
      excerpt: "旧照片这种东西不能一下子看太久，慢一点才会把细节都记住。",
      created_at: "2026-04-20T19:25:00",
    },
  ];

  return {
    job_id: jobId,
    persona_core_id: "mock-core-1",
    persona_core_name: "关于她 · 基座",
    memory_count: 3,
    evidence_count: 3,
    source_label: "wechat-2024.txt · 她",
    latest_excerpt: "说慢一点也没关系，我们可以先从照片里最像她的那个角落讲起。",
    memory_type_counts: {
      fact: 1,
      profile_trait: 1,
      style_sample: 1,
    },
    recent_memories: recentMemories,
    recent_evidences: recentEvidences,
  };
}

function mockChatSessions(agentId: string): ChatSessionRecord[] {
  return [
    {
      id: `mock-session-${agentId}-1`,
      agent_id: agentId,
      user_id: "mock-user",
      title: "关于海边的那次闲聊",
      created_at: "2026-04-21T08:30:00",
      message_count: 4,
      last_message_preview: "如果你真的想去海边，我们可以先从那张旧照片聊起。",
      last_message_at: "2026-04-21T08:34:00",
    },
    {
      id: `mock-session-${agentId}-2`,
      agent_id: agentId,
      user_id: "mock-user",
      title: "夜里那段很慢的对话",
      created_at: "2026-04-20T22:10:00",
      message_count: 2,
      last_message_preview: "我记得你那时候只是想找个人安静说说话。",
      last_message_at: "2026-04-20T22:12:00",
    },
  ];
}

function mockChatMessages(sessionId: string): ChatMessageRecord[] {
  if (sessionId.endsWith("-2")) {
    return [
      {
        id: `${sessionId}-m1`,
        session_id: sessionId,
        role: "user",
        content: "昨晚忽然很想她，但我不想被一句太标准的安慰打发。",
        created_at: "2026-04-20T22:10:00",
      },
      {
        id: `${sessionId}-m2`,
        session_id: sessionId,
        role: "assistant",
        content: "那我们就先不急着解释情绪。你可以只把她想到的那个瞬间说出来，我慢一点接住。",
        created_at: "2026-04-20T22:12:00",
      },
    ];
  }

  return [
    {
      id: `${sessionId}-m1`,
      session_id: sessionId,
      role: "user",
      content: "今天路过海边的时候，我又想起她以前会突然安静下来。",
      created_at: "2026-04-21T08:30:00",
    },
    {
      id: `${sessionId}-m2`,
      session_id: sessionId,
      role: "assistant",
      content: "你记得的不是一个地点本身，更像是她在那个场景里会出现的节奏。那种安静，对你来说其实很具体。",
      created_at: "2026-04-21T08:31:00",
    },
    {
      id: `${sessionId}-m3`,
      session_id: sessionId,
      role: "user",
      content: "对，我甚至记得她看向远处时会把话说得更慢一点。",
      created_at: "2026-04-21T08:33:00",
    },
    {
      id: `${sessionId}-m4`,
      session_id: sessionId,
      role: "assistant",
      content: "如果你真的想去海边，我们可以先从那张旧照片聊起。你不一定要一次把想念说完整，可以先说照片里最像她的一处细节。",
      created_at: "2026-04-21T08:34:00",
    },
  ];
}

function mockContextMemories(agentId: string): MemoryRecord[] {
  const agent = mockAgents().find((item) => item.id === agentId);
  const personaCoreId = agent?.persona_core_id ?? "mock-core-1";

  return [
    {
      id: `mock-memory-${agentId}-1`,
      user_id: "mock-user",
      subject_id: "mock-subject",
      persona_core_id: personaCoreId,
      memory_type: "fact",
      summary: "她喜欢海边，也更容易在海边相关的话题里露出安静的一面。",
      importance: 0.88,
      confidence: 0.91,
      status: "active",
      agent_id: null,
      created_at: "2026-04-19T11:20:00",
    },
    {
      id: `mock-memory-${agentId}-2`,
      user_id: "mock-user",
      subject_id: "mock-subject",
      persona_core_id: personaCoreId,
      memory_type: "reflection",
      summary: "最近这版分身更擅长接住用户的怀念情绪，语气偏慢、偏陪伴。",
      importance: 0.82,
      confidence: 0.74,
      status: "active",
      agent_id: agentId,
      created_at: "2026-04-21T08:40:00",
    },
    {
      id: `mock-memory-${agentId}-3`,
      user_id: "mock-user",
      subject_id: "mock-subject",
      persona_core_id: personaCoreId,
      memory_type: "profile_trait",
      summary: "对旧照片、慢节奏谈话和带点留白的表达更有回应。",
      importance: 0.7,
      confidence: 0.76,
      status: "active",
      agent_id: null,
      created_at: "2026-04-18T16:00:00",
    },
  ];
}

function mockMemoryLibrary(agentId?: string, memoryType?: string, query?: string): MemoryRecord[] {
  const agents = mockAgents();
  const baseItems = agents.flatMap((agent) => mockContextMemories(agent.id));
  const selectedAgent = agents.find((agent) => agent.id === agentId);

  return baseItems.filter((item) => {
    if (selectedAgent && item.persona_core_id !== selectedAgent.persona_core_id) {
      return false;
    }

    if (agentId && item.agent_id && item.agent_id !== agentId) {
      return false;
    }

    if (memoryType && item.memory_type !== memoryType) {
      return false;
    }

    if (query && !item.summary.includes(query)) {
      return false;
    }

    return true;
  });
}

function getMockMemory(memoryId: string): MemoryRecord | undefined {
  return mockMemoryLibrary().find((item) => item.id === memoryId);
}

function buildMockOriginSummary(memory: MemoryRecord, agents: AgentRecord[]): string {
  const scopeLabel = memory.agent_id
    ? `${agents.find((agent) => agent.id === memory.agent_id)?.name ?? "当前分身"} 这个分身`
    : "共享基座";
  const typeMap: Record<string, string> = {
    fact: "它更接近稳定事实，会优先参与后续检索。",
    reflection: "它来自对话后的反思沉淀，偏向阶段性观察和关系理解。",
    profile_trait: "它用于补充人物画像，会影响系统对她的整体侧写。",
    style_sample: "它更偏向语气样本，主要影响表达方式和措辞取向。",
    relationship: "它会参与关系状态理解，影响后续回复里的距离感和分寸。",
  };
  return `这条记忆当前归在 ${scopeLabel} 下。${typeMap[memory.memory_type] ?? "它会作为长期记忆的一部分参与后续上下文组装。"}`;
}

function mockMemoryHistory(memoryId: string): MemoryHistoryRecord | undefined {
  const agents = mockAgents();
  const memory = getMockMemory(memoryId);
  if (!memory) {
    return undefined;
  }

  const evidences: MemoryEvidenceRecord[] =
    memory.memory_type === "reflection"
      ? [
          {
            id: `${memory.id}-evidence-1`,
            memory_id: memory.id,
            evidence_type: "chat_message",
            source_id: `${memory.id}-source-user`,
            label: "用户消息",
            excerpt: "谢谢你一直陪我，我今天又想起海边那段很慢的对话。",
            created_at: "2026-04-21T08:36:00",
          },
          {
            id: `${memory.id}-evidence-2`,
            memory_id: memory.id,
            evidence_type: "chat_message",
            source_id: `${memory.id}-source-assistant`,
            label: "分身回复",
            excerpt: "我记得你不是在找标准安慰，你只是想让那段想念被慢慢接住。",
            created_at: "2026-04-21T08:37:00",
          },
        ]
      : [
          {
            id: `${memory.id}-evidence-1`,
            memory_id: memory.id,
            evidence_type: "import_file",
            source_id: "mock-import-1",
            label: "聊天导入",
            excerpt: "聊天记录归档里多次出现海边、旧照片和慢节奏谈话这些关键词。",
            created_at: "2026-04-20T19:20:00",
          },
        ];

  const importJobs: MemoryImportJobRecord[] =
    memory.memory_type === "reflection"
      ? []
      : [
          {
            id: "mock-import-1",
            subject_id: "mock-subject",
            source_type: "chat",
            status: "completed",
            source_path: "imports/mock-import-1/wechat-2024.txt",
            original_filename: "wechat-2024.txt",
            created_at: "2026-04-20T19:20:00",
          },
        ];

  const revisions: MemoryRevisionRecord[] =
    memory.memory_type === "reflection"
      ? [
          {
            id: `${memory.id}-rev-1`,
            memory_id: memory.id,
            editor: "manual",
            before_summary: "系统最初把这条记忆写得更像笼统安慰，没有保留海边和旧照片的触发条件。",
            after_summary: memory.summary,
            before_importance: Math.max(0.45, memory.importance - 0.18),
            after_importance: memory.importance,
            before_confidence: Math.max(0.4, memory.confidence - 0.12),
            after_confidence: memory.confidence,
            before_status: "active",
            after_status: memory.status ?? "active",
            created_at: "2026-04-21T09:10:00",
          },
        ]
      : [];

  return {
    memory_id: memory.id,
    origin_summary: buildMockOriginSummary(memory, agents),
    evidences,
    revisions,
    import_jobs: importJobs,
  };
}

function mockAgentContext(agent: AgentRecord, sessionId?: string): AgentContextRecord {
  return {
    agent_id: agent.id,
    persona_core_id: agent.persona_core_id,
    session_id: sessionId,
    recent_turn_count: sessionId?.endsWith("-2") ? 2 : 4,
    relationship_state: {
      trust: sessionId?.endsWith("-2") ? 0.28 : 0.46,
      intimacy: sessionId?.endsWith("-2") ? 0.12 : 0.26,
    },
    profile_snapshot: {
      summary: sessionId?.endsWith("-2")
        ? "最近对话更偏向情绪陪伴，用户会主动说出不想被标准安慰打发。"
        : "最近话题明显围绕海边、旧照片和她特有的安静节奏展开。",
      memory_count: 3,
    },
    memory_items: mockContextMemories(agent.id),
  };
}

function mockAgentRagPreview(agent: AgentRecord, query: string): AgentRagPreviewRecord {
  const memories = mockContextMemories(agent.id).slice(0, 2).map((memory, index) => ({
    id: memory.id,
    memory_type: memory.memory_type,
    summary: memory.summary,
    importance: memory.importance,
    confidence: memory.confidence,
    agent_id: memory.agent_id,
    created_at: memory.created_at,
    evidences: [
      {
        label: index === 0 ? "wechat-2024.txt · 她" : "session ledger",
        excerpt:
          index === 0
            ? "我最喜欢海边，风一大一点我就会想多待一会儿。"
            : "如果你真的想去海边，我们可以先从那张旧照片聊起。",
        evidence_type: index === 0 ? "import_chunk" : "chat_message",
        created_at: memory.created_at,
      },
    ],
  }));

  return {
    agent_id: agent.id,
    query,
    retrieval_plan: {
      original_query: query,
      semantic_query: query,
      keywords: ["海边", "旧照片", "安静"],
      expanded_queries: [],
      source: "local",
    },
    memory_count: memories.length,
    source_chunk_count: 2,
    memories,
    source_chunks: [
      {
        id: `mock-source-${agent.id}-1`,
        source_name: "wechat-2024.txt",
        speaker: "她",
        content_text: "我最喜欢海边，风一大一点我就会想多待一会儿。",
        raw_timestamp: "2026-04-20 19:24",
        score: 1.24,
      },
      {
        id: `mock-source-${agent.id}-2`,
        source_name: "session-ledger",
        speaker: "assistant",
        content_text: "如果你真的想去海边，我们可以先从那张旧照片聊起。",
        raw_timestamp: "2026-04-21 08:34",
        score: 0.92,
      },
    ],
  };
}

function mockChatGraphHistory(agentId: string, sessionId: string): ChatGraphHistoryRecord {
  const threadId = `chat:${agentId}:${sessionId}`;
  return {
    session_id: sessionId,
    thread_id: threadId,
    current: {
      thread_id: threadId,
      checkpoint_id: "mock-checkpoint-current",
      created_at: "2026-04-21T08:34:00+00:00",
      next_nodes: [],
      status: "completed",
      latest_node: "enqueue_reflection",
      trace: {
        status: "completed",
        latest_node: "enqueue_reflection",
        warnings: [
          {
            code: "empty_reflection_memories",
            message: "反思流程已完成，但没有沉淀出新的长期记忆。",
            level: "info",
            node: "enqueue_reflection",
          },
        ],
        reflection_enqueued: true,
        reflection_status: "completed",
        stages: {
          retrieve_relevant_memory: {
            node: "retrieve_relevant_memory",
            status: "memory_retrieved",
            duration_ms: 8,
            memory_hits: 2,
          },
          generate_response: {
            node: "generate_response",
            status: "response_generated",
            duration_ms: 34,
            assistant_chars: 28,
          },
          persist_session_turn: {
            node: "persist_session_turn",
            status: "persisted",
            duration_ms: 12,
            persisted_messages: 2,
          },
          enqueue_reflection: {
            node: "enqueue_reflection",
            status: "completed",
            duration_ms: 18,
            reflection_status: "completed",
            durable_memories: 1,
          },
        },
        timeline: [
          {
            node: "retrieve_relevant_memory",
            status: "memory_retrieved",
            duration_ms: 8,
            memory_hits: 2,
          },
          {
            node: "generate_response",
            status: "response_generated",
            duration_ms: 34,
            assistant_chars: 28,
          },
          {
            node: "persist_session_turn",
            status: "persisted",
            duration_ms: 12,
            persisted_messages: 2,
          },
          {
            node: "enqueue_reflection",
            status: "completed",
            duration_ms: 18,
            reflection_status: "completed",
            durable_memories: 1,
          },
        ],
      },
      values: {
        session_id: sessionId,
        graph_meta: {
          status: "completed",
          latest_node: "enqueue_reflection",
          reflection_enqueued: true,
          reflection_status: "completed",
          stages: {
            retrieve_relevant_memory: {
              node: "retrieve_relevant_memory",
              status: "memory_retrieved",
              duration_ms: 8,
              memory_hits: 2,
            },
            generate_response: {
              node: "generate_response",
              status: "response_generated",
              duration_ms: 34,
              assistant_chars: 28,
            },
            persist_session_turn: {
              node: "persist_session_turn",
              status: "persisted",
              duration_ms: 12,
              persisted_messages: 2,
            },
            enqueue_reflection: {
              node: "enqueue_reflection",
              status: "completed",
              duration_ms: 18,
              reflection_status: "completed",
              durable_memories: 1,
            },
          },
        },
        runtime: {
          persona: { name: "关于她 · 基座" },
        },
      },
    },
    history: [
      {
        thread_id: threadId,
        checkpoint_id: "mock-checkpoint-current",
        created_at: "2026-04-21T08:34:00+00:00",
        next_nodes: [],
        status: "completed",
        latest_node: "enqueue_reflection",
        trace: {
          status: "completed",
          latest_node: "enqueue_reflection",
          warnings: [
            {
              code: "empty_reflection_memories",
              message: "反思流程已完成，但没有沉淀出新的长期记忆。",
              level: "info",
              node: "enqueue_reflection",
            },
          ],
          stages: {
            enqueue_reflection: {
              node: "enqueue_reflection",
              status: "completed",
              duration_ms: 18,
              reflection_status: "completed",
              durable_memories: 1,
            },
          },
          timeline: [
            {
              node: "enqueue_reflection",
              status: "completed",
              duration_ms: 18,
              reflection_status: "completed",
              durable_memories: 1,
            },
          ],
          reflection_status: "completed",
        },
        values: {
          graph_meta: {
            status: "completed",
            latest_node: "enqueue_reflection",
            stages: {
              enqueue_reflection: {
                node: "enqueue_reflection",
                status: "completed",
                duration_ms: 18,
                reflection_status: "completed",
                durable_memories: 1,
              },
            },
          },
          session_id: sessionId,
        },
      },
      {
        thread_id: threadId,
        checkpoint_id: "mock-checkpoint-persisted",
        created_at: "2026-04-21T08:33:50+00:00",
        next_nodes: ["enqueue_reflection"],
        status: "persisted",
        latest_node: "persist_session_turn",
        trace: {
          status: "persisted",
          latest_node: "persist_session_turn",
          warnings: [],
          stages: {
            persist_session_turn: {
              node: "persist_session_turn",
              status: "persisted",
              duration_ms: 12,
              persisted_messages: 2,
            },
          },
          timeline: [
            {
              node: "persist_session_turn",
              status: "persisted",
              duration_ms: 12,
              persisted_messages: 2,
            },
          ],
        },
        values: {
          graph_meta: {
            status: "persisted",
            latest_node: "persist_session_turn",
            stages: {
              persist_session_turn: {
                node: "persist_session_turn",
                status: "persisted",
                duration_ms: 12,
                persisted_messages: 2,
              },
            },
          },
          session_id: sessionId,
          assistant_message: "如果你真的想去海边，我们可以先从那张旧照片聊起。",
        },
      },
      {
        thread_id: threadId,
        checkpoint_id: "mock-checkpoint-context",
        created_at: "2026-04-21T08:33:20+00:00",
        next_nodes: ["generate_response"],
        status: "context_assembled",
        latest_node: "assemble_prompt_context",
        trace: {
          status: "context_assembled",
          latest_node: "assemble_prompt_context",
          warnings: [],
          stages: {
            assemble_prompt_context: {
              node: "assemble_prompt_context",
              status: "context_assembled",
              duration_ms: 8,
              memory_hits: 2,
            },
          },
          timeline: [
            {
              node: "assemble_prompt_context",
              status: "context_assembled",
              duration_ms: 8,
              memory_hits: 2,
            },
          ],
        },
        values: {
          graph_meta: {
            status: "context_assembled",
            latest_node: "assemble_prompt_context",
            stages: {
              assemble_prompt_context: {
                node: "assemble_prompt_context",
                status: "context_assembled",
                duration_ms: 8,
                memory_hits: 2,
              },
            },
          },
          relevant_memories: ["她喜欢海边", "对旧照片更有回应"],
        },
      },
    ],
  };
}

function mockImportGraphHistory(jobId: string): ChatGraphHistoryRecord {
  const threadId = `ingestion:${jobId}`;
  return {
    session_id: jobId,
    thread_id: threadId,
    current: {
      thread_id: threadId,
      checkpoint_id: "mock-import-checkpoint-current",
      created_at: "2026-04-21T09:12:00+00:00",
      next_nodes: [],
      status: "completed",
      latest_node: "refresh_persona_core",
      trace: {
        status: "completed",
        latest_node: "refresh_persona_core",
        warnings: [],
        stages: {
          register_import: {
            node: "register_import",
            status: "registered",
            duration_ms: 2,
            source_name: "chat.txt",
          },
          normalize_source: {
            node: "normalize_source",
            status: "normalized",
            duration_ms: 9,
            normalized_events: 3,
          },
          extract_memories: {
            node: "extract_memories",
            status: "extracted",
            duration_ms: 16,
            facts: 2,
            style_samples: 1,
          },
          persist_results: {
            node: "persist_results",
            status: "persisted",
            duration_ms: 14,
            memory_items: 3,
          },
          refresh_persona_core: {
            node: "refresh_persona_core",
            status: "completed",
            duration_ms: 3,
            persona_refresh_needed: true,
          },
        },
        timeline: [
          { node: "register_import", status: "registered", duration_ms: 2, source_name: "chat.txt" },
          { node: "normalize_source", status: "normalized", duration_ms: 9, normalized_events: 3 },
          { node: "extract_memories", status: "extracted", duration_ms: 16, facts: 2, style_samples: 1 },
          { node: "persist_results", status: "persisted", duration_ms: 14, memory_items: 3 },
          { node: "refresh_persona_core", status: "completed", duration_ms: 3, persona_refresh_needed: true },
        ],
      },
      values: {
        job_id: jobId,
        graph_meta: {
          status: "completed",
          latest_node: "refresh_persona_core",
          persisted_counts: {
            episodes: 3,
            facts: 2,
            style_samples: 1,
            profile_traits: 0,
            memory_items: 3,
          },
        },
      },
    },
    history: [
      {
        thread_id: threadId,
        checkpoint_id: "mock-import-checkpoint-current",
        created_at: "2026-04-21T09:12:00+00:00",
        next_nodes: [],
        status: "completed",
        latest_node: "refresh_persona_core",
        trace: {
          status: "completed",
          latest_node: "refresh_persona_core",
          warnings: [],
          stages: {
            refresh_persona_core: {
              node: "refresh_persona_core",
              status: "completed",
              duration_ms: 3,
              persona_refresh_needed: true,
            },
          },
          timeline: [{ node: "refresh_persona_core", status: "completed", duration_ms: 3, persona_refresh_needed: true }],
        },
        values: {
          job_id: jobId,
          graph_meta: { status: "completed", latest_node: "refresh_persona_core" },
        },
      },
      {
        thread_id: threadId,
        checkpoint_id: "mock-import-checkpoint-persisted",
        created_at: "2026-04-21T09:11:55+00:00",
        next_nodes: ["refresh_persona_core"],
        status: "persisted",
        latest_node: "persist_results",
        trace: {
          status: "persisted",
          latest_node: "persist_results",
          warnings: [],
          stages: {
            persist_results: {
              node: "persist_results",
              status: "persisted",
              duration_ms: 14,
              memory_items: 3,
            },
          },
          timeline: [{ node: "persist_results", status: "persisted", duration_ms: 14, memory_items: 3 }],
        },
        values: {
          job_id: jobId,
          graph_meta: {
            status: "persisted",
            latest_node: "persist_results",
            persisted_counts: { memory_items: 3 },
          },
        },
      },
      {
        thread_id: threadId,
        checkpoint_id: "mock-import-checkpoint-extracted",
        created_at: "2026-04-21T09:11:40+00:00",
        next_nodes: ["merge_conflicts"],
        status: "extracted",
        latest_node: "extract_memories",
        trace: {
          status: "extracted",
          latest_node: "extract_memories",
          warnings: [],
          stages: {
            extract_memories: {
              node: "extract_memories",
              status: "extracted",
              duration_ms: 16,
              facts: 2,
              style_samples: 1,
            },
          },
          timeline: [{ node: "extract_memories", status: "extracted", duration_ms: 16, facts: 2, style_samples: 1 }],
        },
        values: {
          job_id: jobId,
          graph_meta: { status: "extracted", latest_node: "extract_memories" },
        },
      },
    ],
  };
}

export function getModeLabel(mode: string): string {
  if (mode === "original") {
    return "原貌";
  }

  if (mode === "growth") {
    return "成长";
  }

  return "陪伴";
}

export function getStatusLabel(status: string): string {
  if (status === "draft") {
    return "草稿";
  }

  if (status === "uploaded") {
    return "已上传";
  }

  if (status === "pending") {
    return "待处理";
  }

  if (status === "stable") {
    return "稳定";
  }

  return "活跃";
}

export function getImportSourceLabel(sourceType: ImportSourceType | string): string {
  if (sourceType === "image") {
    return "照片";
  }

  if (sourceType === "video") {
    return "视频";
  }

  if (sourceType === "audio") {
    return "音频";
  }

  if (sourceType === "archive") {
    return "资料包";
  }

  return "聊天记录";
}

export function getImportStatusLabel(status: string): string {
  if (status === "uploaded") {
    return "已上传";
  }

  if (status === "pending") {
    return "等待补件";
  }

  if (status === "processing") {
    return "解析中";
  }

  if (status === "completed") {
    return "已入册";
  }

  if (status === "failed") {
    return "解析失败";
  }

  return status;
}

export function getMemoryTypeLabel(memoryType: string): string {
  if (memoryType === "fact") {
    return "事实";
  }

  if (memoryType === "reflection") {
    return "反思";
  }

  if (memoryType === "profile_trait") {
    return "画像";
  }

  if (memoryType === "style_sample") {
    return "语气样本";
  }

  if (memoryType === "relationship") {
    return "关系";
  }

  return "记忆";
}

export function getMemoryStatusLabel(status?: string): string {
  if (status === "archived") {
    return "已归档";
  }

  if (status === "corrected") {
    return "已纠偏";
  }

  return "有效";
}

export async function listPersonaCores(): Promise<PersonaCoreOption[]> {
  return fetchJson<PersonaCoreOption[]>("/api/persona-cores", {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function listAgents(): Promise<AgentRecord[]> {
  return fetchJson<AgentRecord[]>("/api/agents", {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function listSubjects(): Promise<SubjectRecord[]> {
  return fetchJson<SubjectRecord[]>("/api/subjects", {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function listImportJobs(subjectId?: string): Promise<ImportJobRecord[]> {
  const query = subjectId ? `?subject_id=${encodeURIComponent(subjectId)}` : "";
  return fetchJson<ImportJobRecord[]>(`/api/imports${query}`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function getAgent(agentId: string): Promise<AgentRecord> {
  return fetchJson<AgentRecord>(`/api/agents/${agentId}`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function listChatSessions(agentId: string): Promise<ChatSessionRecord[]> {
  return fetchJson<ChatSessionRecord[]>(`/api/chat/${agentId}/sessions`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function listChatMessages(sessionId: string): Promise<ChatMessageRecord[]> {
  return fetchJson<ChatMessageRecord[]>(`/api/chat/sessions/${sessionId}/messages`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function getChatGraphHistory(sessionId: string): Promise<ChatGraphHistoryRecord> {
  return fetchJson<ChatGraphHistoryRecord>(`/api/chat/sessions/${sessionId}/graph`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function getImportGraphHistory(jobId: string): Promise<ChatGraphHistoryRecord> {
  return fetchJson<ChatGraphHistoryRecord>(`/api/imports/${jobId}/graph`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function getAgentContext(
  agentId: string,
  sessionId?: string,
): Promise<AgentContextRecord> {
  const query = sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : "";
  return fetchJson<AgentContextRecord>(`/api/agents/${agentId}/context${query}`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function getAgentRagPreview(agentId: string, query: string): Promise<AgentRagPreviewRecord> {
  const searchParams = new URLSearchParams({ query });
  return fetchJson<AgentRagPreviewRecord>(
    `/api/agents/${agentId}/rag-preview?${searchParams.toString()}`,
    {
      cache: "no-store",
      next: { revalidate: 0 },
    },
  );
}

export async function listMemories(filters?: {
  agentId?: string;
  memoryType?: string;
  query?: string;
}): Promise<MemoryRecord[]> {
  const searchParams = new URLSearchParams();
  if (filters?.agentId) {
    searchParams.set("agent_id", filters.agentId);
  }
  if (filters?.memoryType) {
    searchParams.set("memory_type", filters.memoryType);
  }
  if (filters?.query) {
    searchParams.set("query", filters.query);
  }

  const queryString = searchParams.toString();
  return fetchJson<MemoryRecord[]>(`/api/memories${queryString ? `?${queryString}` : ""}`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function getMemory(memoryId: string): Promise<MemoryRecord> {
  return fetchJson<MemoryRecord>(`/api/memories/${memoryId}`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function updateMemory(
  memoryId: string,
  payload: MemoryUpdatePayload,
): Promise<MemoryRecord> {
  return fetchJson<MemoryRecord>(`/api/memories/${memoryId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function getMemoryHistory(memoryId: string): Promise<MemoryHistoryRecord> {
  return fetchJson<MemoryHistoryRecord>(`/api/memories/${memoryId}/history`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function getDashboardSnapshot(): Promise<DashboardSnapshot> {
  try {
    const [personaCores, agents, importJobs] = await Promise.all([
      listPersonaCores(),
      listAgents(),
      listImportJobs(),
    ]);
    const archiveItems =
      importJobs.length > 0
        ? importJobs.slice(0, 3).map((job) => ({
            title: `${getImportSourceLabel(job.source_type)}导入`,
            detail: `${getImportStatusLabel(job.status)}${job.original_filename ? ` · ${job.original_filename}` : ""}`,
          }))
        : ARCHIVE_ITEMS;

    return {
      subjectName: DEFAULT_SUBJECT_NAME,
      personaCores,
      agents,
      archiveItems,
      source: "live",
    };
  } catch {
    return {
      subjectName: DEFAULT_SUBJECT_NAME,
      personaCores: mockPersonaCores(),
      agents: mockAgents(),
      archiveItems: mockImportJobs().map((job) => ({
        title: `${getImportSourceLabel(job.source_type)}导入`,
        detail: `${getImportStatusLabel(job.status)}${job.original_filename ? ` · ${job.original_filename}` : ""}`,
      })),
      source: "fallback",
    };
  }
}

export async function getPersonaCoreCatalogue(): Promise<{
  items: PersonaCoreOption[];
  source: DataSource;
}> {
  try {
    return {
      items: await listPersonaCores(),
      source: "live",
    };
  } catch {
    return {
      items: mockPersonaCores(),
      source: "fallback",
    };
  }
}

export async function createAgent(payload: AgentCreatePayload): Promise<AgentRecord> {
  return fetchJson<AgentRecord>("/api/agents", {
    method: "POST",
    body: JSON.stringify({
      user_id: payload.userId,
      subject_id: payload.subjectId,
      persona_core_id: payload.personaCoreId,
      name: payload.name,
      mode: payload.mode,
    }),
  });
}

export async function createImportJob(payload: {
  subjectId: string;
  sourceType: ImportSourceType;
  originalFilename?: string;
}): Promise<ImportJobRecord> {
  return fetchJson<ImportJobRecord>("/api/imports", {
    method: "POST",
    body: JSON.stringify({
      subject_id: payload.subjectId,
      source_type: payload.sourceType,
      original_filename: payload.originalFilename,
    }),
  });
}

export async function uploadImportAsset(
  jobId: string,
  file: File,
): Promise<UploadImportAssetResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(withBaseUrl(`/api/imports/${jobId}/upload`), {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await buildErrorMessage(response, "导入文件上传失败"));
  }

  return (await response.json()) as UploadImportAssetResponse;
}

export async function runImportJob(jobId: string): Promise<ImportJobRecord> {
  return fetchJson<ImportJobRecord>(`/api/imports/${jobId}/run`, {
    method: "POST",
  });
}

export async function getImportJobInsights(jobId: string): Promise<ImportJobInsightsRecord> {
  return fetchJson<ImportJobInsightsRecord>(`/api/imports/${jobId}/insights`, {
    cache: "no-store",
    next: { revalidate: 0 },
  });
}

export async function streamChatMessage(
  payload: {
    agentId: string;
    message: string;
    sessionId?: string;
  },
  handlers?: ChatStreamHandlers,
): Promise<ChatStreamResult> {
  const response = await fetch(withBaseUrl(`/api/chat/${payload.agentId}/stream`), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify({
      message: payload.message,
      session_id: payload.sessionId,
    }),
  });

  if (!response.ok) {
    throw new Error(await buildErrorMessage(response.clone(), "对话流启动失败"));
  }

  return readChatEventStream(response, handlers);
}

export async function sendChatMessage(payload: {
  agentId: string;
  message: string;
  sessionId?: string;
}): Promise<ChatStreamResult> {
  return streamChatMessage(payload);
}

export async function getAgentChatWorkspace(
  agentId: string,
  requestedSessionId?: string,
): Promise<AgentChatWorkspace> {
  try {
    const [agent, personaCores, sessions] = await Promise.all([
      getAgent(agentId),
      listPersonaCores(),
      listChatSessions(agentId),
    ]);
    const activeSessionId = requestedSessionId ?? sessions[0]?.id;
    const [messages, context, graphHistory] = await Promise.all([
      activeSessionId ? listChatMessages(activeSessionId) : Promise.resolve([]),
      getAgentContext(agent.id, activeSessionId),
      activeSessionId ? getChatGraphHistory(activeSessionId) : Promise.resolve(null),
    ]);
    const latestUserMessage = [...messages].reverse().find((message) => message.role === "user")?.content;
    const ragPreview = latestUserMessage
      ? await getAgentRagPreview(agent.id, latestUserMessage).catch(() => null)
      : null;
    return {
      source: "live",
      agent,
      personaCore: personaCores.find((item) => item.id === agent.persona_core_id),
      sessions,
      activeSessionId,
      messages,
      context,
      graphHistory,
      ragPreview,
    };
  } catch {
    const agents = mockAgents();
    const agent = agents.find((item) => item.id === agentId) ?? agents[0];
    const personaCores = mockPersonaCores();
    const sessions = mockChatSessions(agent.id);
    const activeSessionId = requestedSessionId ?? sessions[0]?.id;
    const messages = activeSessionId ? mockChatMessages(activeSessionId) : [];
    const latestUserMessage = [...messages].reverse().find((message) => message.role === "user")?.content;
    return {
      source: "fallback",
      agent,
      personaCore: personaCores.find((item) => item.id === agent.persona_core_id),
      sessions,
      activeSessionId,
      messages,
      context: mockAgentContext(agent, activeSessionId),
      graphHistory: activeSessionId ? mockChatGraphHistory(agent.id, activeSessionId) : null,
      ragPreview: latestUserMessage ? mockAgentRagPreview(agent, latestUserMessage) : null,
    };
  }
}

export async function getImportWorkspace(activeSubjectId?: string): Promise<ImportWorkspace> {
  try {
    const subjects = await listSubjects();
    const resolvedSubjectId = activeSubjectId ?? subjects[0]?.id;
    const importJobs = await listImportJobs(resolvedSubjectId);
    return {
      source: "live",
      subjects,
      importJobs,
      activeSubjectId: resolvedSubjectId,
    };
  } catch {
    const subjects = mockSubjects();
    const resolvedSubjectId = activeSubjectId ?? subjects[0]?.id;
    return {
      source: "fallback",
      subjects,
      importJobs: mockImportJobs().filter((job) => job.subject_id === resolvedSubjectId),
      activeSubjectId: resolvedSubjectId,
    };
  }
}

export async function getImportJobInsightsWorkspace(
  jobId: string,
): Promise<{ source: DataSource; insights: ImportJobInsightsRecord | null }> {
  try {
    return {
      source: "live",
      insights: await getImportJobInsights(jobId),
    };
  } catch {
    return {
      source: "fallback",
      insights: mockImportJobInsights(jobId) ?? null,
    };
  }
}

export async function getImportJobGraphHistoryWorkspace(jobId: string): Promise<ImportGraphWorkspace> {
  try {
    return {
      source: "live",
      graphHistory: await getImportGraphHistory(jobId),
    };
  } catch {
    return {
      source: "fallback",
      graphHistory: mockImportGraphHistory(jobId),
    };
  }
}

export async function getMemoryWorkspace(filters?: {
  agentId?: string;
  memoryType?: string;
  query?: string;
}): Promise<MemoryWorkspace> {
  try {
    const agents = await listAgents();
    const items = await listMemories(filters);
    return {
      source: "live",
      agents,
      selectedAgentId: filters?.agentId,
      selectedType: filters?.memoryType,
      query: filters?.query,
      items,
    };
  } catch {
    return {
      source: "fallback",
      agents: mockAgents(),
      selectedAgentId: filters?.agentId,
      selectedType: filters?.memoryType,
      query: filters?.query,
      items: mockMemoryLibrary(filters?.agentId, filters?.memoryType, filters?.query),
    };
  }
}

export async function getMemoryEditorWorkspace(
  memoryId: string,
): Promise<MemoryEditorWorkspace | null> {
  try {
    const [memory, agents, history] = await Promise.all([
      getMemory(memoryId),
      listAgents(),
      getMemoryHistory(memoryId),
    ]);
    return {
      source: "live",
      agents,
      memory,
      history,
    };
  } catch {
    const memory = getMockMemory(memoryId);
    const history = mockMemoryHistory(memoryId);
    if (!memory) {
      return null;
    }
    if (!history) {
      return null;
    }

    return {
      source: "fallback",
      agents: mockAgents(),
      memory,
      history,
    };
  }
}
