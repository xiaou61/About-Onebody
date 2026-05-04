# About Onebody

About Onebody 是一个“长期记忆 + 数字人格分身”实验项目。它把聊天记录、资料包等个人数据导入成可追溯的长期记忆，再基于同一份人格基座创建多个不同取向的对话分身。

项目目前包含完整的前端页面和后端 API：

- 前端：Next.js 工作台，包含首页、分身列表、创建分身、聊天、导入、记忆库和记忆编辑页。
- 后端：FastAPI + SQLAlchemy + LangGraph，负责资料导入、记忆抽取、RAG 检索、聊天回复、反思更新和运行轨迹记录。
- 本地默认可离线跑通：不配置 OpenAI 时会使用本地 fallback LLM 与 hash embedding，方便测试和演示。
- 可选模型增强：配置 OpenAI 后，聊天回复、结构化记忆抽取、检索 query planning、embedding 召回都会接入模型。

## 当前能力

- **资料导入**：支持上传 `.txt`、`.json`、`.csv`、`.zip`，当前自动解析主要覆盖聊天记录和文本资料包。
- **长期记忆沉淀**：从导入内容中抽取人物事实、偏好、习惯、关系线索和画像片段，并保留 evidence。
- **RAG 检索**：聊天时同时召回长期记忆和原始资料片段，组装进 prompt。
- **多分身**：多个 agent 可以共享同一个 persona core，同时拥有不同模式和独立会话演化。
- **关系与画像状态**：会话后通过 reflection graph 更新关系状态和 profile snapshot。
- **可观测图流程**：聊天、导入、反思链路都有 LangGraph checkpoint/trace，前端可查看每个阶段的耗时、状态和 warning。
- **前端 fallback**：后端不可用时，前端会显示内置 mock 数据，方便先看 UI。

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | Next.js 15、React 19、TypeScript、Vitest |
| 后端 | FastAPI、Pydantic、SQLAlchemy、Alembic |
| 图流程 | LangGraph |
| 模型适配 | OpenAI Responses API、OpenAI Embeddings、本地 FakeLLM |
| 向量检索 | 本地内存索引、可选 Qdrant |
| 默认数据库 | SQLite `about_her.db` |

## 目录结构

```text
.
├─ apps/web/                  # Next.js 前端
│  ├─ src/app/                # App Router 页面
│  ├─ src/components/         # 工作台组件、聊天组件、trace 面板
│  └─ src/lib/api.ts          # 前端 API client 和 fallback mock 数据
├─ backend/
│  ├─ alembic/                # 数据库迁移
│  ├─ app/api/routes/         # FastAPI 路由
│  ├─ app/graphs/             # chat / ingestion / reflection LangGraph
│  ├─ app/models/             # SQLAlchemy models
│  ├─ app/repositories/       # 数据访问层
│  └─ app/services/           # 导入、抽取、检索、向量、prompt 等服务
├─ docs/plans/                # 早期设计和实现计划
├─ personas/templates/        # 人格模板草稿
└─ pyproject.toml             # 后端包和测试配置
```

## 快速启动

下面命令默认在仓库根目录执行。Windows PowerShell 示例使用 `py -3.14`，如果你的默认 `python` 已经是 3.10+，也可以把命令里的 `py -3.14` 换成 `python`。

### 1. 安装后端依赖

```powershell
py -3.14 -m pip install -e ".[dev]"
```

项目要求 Python 3.10+。如果运行测试时看到 `unsupported operand type(s) for |: 'type' and 'NoneType'`，通常是当前 shell 里的 `python` 版本低于 3.10。

### 2. 初始化数据库

```powershell
py -3.14 -m alembic -c backend/alembic.ini upgrade head
```

默认数据库文件是仓库根目录下的 `about_her.db`。它是本地运行产物，已经在 `.gitignore` 中忽略。

### 3. 启动后端

```powershell
py -3.14 -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
```

### 4. 安装并启动前端

```powershell
cd apps/web
npm install
npm run dev
```

打开：

```text
http://localhost:3000
```

前端默认访问 `http://localhost:8000`。如果后端地址不同，可以设置：

```powershell
$env:NEXT_PUBLIC_API_BASE_URL="http://127.0.0.1:8000"
```

## 前端页面

| 路由 | 说明 |
| --- | --- |
| `/` | 工作台首页，展示人物档案、分身、导入概览 |
| `/agents` | 分身列表 |
| `/agents/new` | 创建新分身 |
| `/chat/[agentId]` | 对话页，包含会话册、消息流、关系/记忆侧栏、RAG Preview 和 LangGraph Trace |
| `/imports` | 导入页，创建导入任务、上传资料、运行导入、查看导入洞察和 ingestion trace |
| `/memories` | 记忆库，查看和筛选长期记忆 |
| `/memories/[memoryId]/edit` | 编辑记忆，并保留 revision history |

## 导入资料格式

当前导入任务只会自动处理 `chat` 和 `archive` 类型。上传文件可以是 `.txt`、`.json`、`.csv` 或包含这些文件的 `.zip`。

### TXT

支持普通逐行文本、`说话人: 内容`，以及带时间戳的行：

```text
她: 我最喜欢海边
我: 我记得你也会把旧照片收好
2026-04-20 10:00 她: 海边让我觉得很安静
```

### JSON

支持数组、单个对象，或包含 `messages` / `items` 字段的对象：

```json
{
  "messages": [
    {
      "speaker": "她",
      "text": "我最喜欢海边",
      "timestamp": "2026-04-20 10:00"
    }
  ]
}
```

字段名会兼容 `speaker/name/from/author`、`text/content/message/body`、`timestamp/created_at/time`。

### CSV

优先读取表头字段：

```csv
timestamp,speaker,text
2026-04-20 10:00,她,我最喜欢海边
```

没有表头时，也会尝试按 `speaker,text` 或 `timestamp,speaker,text` 解析。

## 模型与 RAG 配置

后端默认使用本地 fallback 模式，所以测试和离线演示不依赖外部模型。

如果要开启 OpenAI 模型路径，可以设置：

```powershell
$env:AI_PROVIDER="openai"
$env:OPENAI_API_KEY="sk-..."
$env:OPENAI_RESPONSE_MODEL="gpt-4o-mini"
$env:OPENAI_EMBEDDING_MODEL="text-embedding-3-small"
$env:MODEL_EXTRACTION_ENABLED="true"
$env:MODEL_RETRIEVAL_PLANNING_ENABLED="true"
$env:RAG_MEMORY_LIMIT="8"
$env:RAG_EVIDENCE_LIMIT_PER_MEMORY="2"
$env:RAG_SOURCE_CHUNK_LIMIT="4"
$env:RAG_SOURCE_CHUNK_SCAN_LIMIT="200"
$env:RAG_SOURCE_CHUNK_CANDIDATE_MULTIPLIER="12"
```

开启后：

- 聊天回复会使用配置的 OpenAI Responses 模型；
- 导入抽取会优先尝试结构化模型抽取，失败时回退到本地规则；
- 检索前会用模型生成 semantic query、keywords 和 expanded queries；
- 长期记忆会使用 embedding 语义召回，再与数据库词法召回合并；
- 原始 source chunks 会预索引，并作为证据级 RAG context 注入 prompt。

embedding 会按模型名和内容 hash 持久化到：

- `memory_embeddings`
- `import_source_chunk_embeddings`

这样重启后可以重建本地索引，而不必重复计算未变化文本的 embedding。

## Qdrant 配置

默认向量索引是进程内本地索引，适合开发。要切换到 Qdrant：

```powershell
$env:VECTOR_BACKEND="qdrant"
$env:QDRANT_URL="http://localhost:6333"
$env:QDRANT_API_KEY=""
$env:QDRANT_COLLECTION="about_onebody_memories"
$env:QDRANT_SOURCE_CHUNK_COLLECTION="about_onebody_source_chunks"
```

本地启动 Qdrant 的一种方式：

```powershell
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

## LangGraph Checkpointer

默认使用内存 checkpointer：

```powershell
$env:LANGGRAPH_CHECKPOINTER_BACKEND="memory"
```

这适合本地开发，但服务重启后 graph checkpoint 会丢失。代码里也预留了 Postgres checkpointer：

```powershell
$env:LANGGRAPH_CHECKPOINTER_BACKEND="postgres"
$env:LANGGRAPH_CHECKPOINTER_DB_URI="postgresql://user:password@localhost:5432/about_onebody"
```

使用 Postgres checkpointer 时，需要额外安装 `langgraph-checkpoint-postgres`。

## 常用 API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/healthz` | 健康检查 |
| `GET` | `/api/subjects` | 人物档案列表 |
| `GET` | `/api/persona-cores` | 人格基座列表 |
| `POST` | `/api/persona-cores/build` | 构建人格基座 |
| `GET` | `/api/agents` | 分身列表 |
| `POST` | `/api/agents` | 创建分身 |
| `POST` | `/api/agents/{agent_id}/clone` | 克隆分身 |
| `GET` | `/api/agents/{agent_id}/context` | 查看分身上下文 |
| `GET` | `/api/agents/{agent_id}/rag-preview?query=...` | 预览某个 query 会召回哪些记忆和原始资料片段 |
| `POST` | `/api/chat/{agent_id}/stream` | SSE 聊天回复 |
| `GET` | `/api/chat/sessions/{session_id}/graph` | 查看聊天图运行轨迹 |
| `POST` | `/api/imports` | 创建导入任务 |
| `POST` | `/api/imports/{job_id}/upload` | 上传导入文件 |
| `POST` | `/api/imports/{job_id}/run` | 运行导入图流程 |
| `GET` | `/api/imports/{job_id}/insights` | 查看导入结果洞察 |
| `GET` | `/api/imports/{job_id}/graph` | 查看导入图运行轨迹 |
| `GET` | `/api/memories` | 记忆列表 |
| `GET` | `/api/memories/{memory_id}/history` | 记忆修订和证据历史 |
| `PATCH` | `/api/memories/{memory_id}` | 编辑记忆 |

## 测试与构建

后端测试：

```powershell
py -3.14 -m pytest
```

前端测试：

```powershell
cd apps/web
npm test
```

前端生产构建：

```powershell
cd apps/web
npm run build
```

当前已验证：

- 后端：`49 passed`
- 前端测试：`7 passed`
- 前端构建：通过

## 开发注意事项

- `about_her.db`、`*.tsbuildinfo`、`.next/`、`storage/` 等运行产物不会提交。
- 前端 API client 失败时会切换到 fallback mock 数据，所以看到页面不代表后端一定已连接。
- `image`、`video`、`audio` 类型目前主要是 UI 和任务模型层预留，自动解析链路优先支持文本聊天和资料包。
- OpenAI 与 Qdrant 依赖已写入 `pyproject.toml`，但本地 fallback 不强制依赖外部服务。
- Alembic 默认读取 `backend/alembic.ini`，默认迁移目标是 `sqlite:///./about_her.db`。

## 项目状态

这是一个可运行的 MVP。核心闭环已经具备：上传资料、抽取记忆、创建分身、聊天召回、图流程可观测、前端查看和编辑记忆。后续更适合继续补的方向包括：

- 更完整的媒体资料解析，如图片 OCR、音频转写、视频抽帧；
- 更严格的权限和多用户隔离；
- 生产级 checkpointer、队列和后台任务；
- 真实 Qdrant/OpenAI 环境下的端到端压测；
- 更细的导入冲突合并和人工审核工作流。
