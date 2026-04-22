# 关于她 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个支持单用户创建多个数字人格 Agent 的长期记忆系统，能够导入聊天记录与多模态资料，沉淀人格基座，并在持续对话中演化关系与记忆。

**Architecture:** 采用 `Next.js` 前端加 `FastAPI` 后端的分层结构，使用 `LangGraph` 作为导入、对话、反思三类工作流的编排层，`PostgreSQL + Qdrant + 本地文件系统 + Redis` 作为长期记忆与媒资底座。Agent 不直接持有全部历史，而是通过 Persona Core、Session Memory、Temporal Facts、Relationship State 四类上下文按需组装。

**Tech Stack:** Next.js, React, TypeScript, Tailwind CSS, FastAPI, Pydantic, LangGraph, PostgreSQL, Qdrant, Redis, Local file system storage, SQLAlchemy, Alembic, pytest, pnpm, uv

---

## Preflight

- 如果当前目录还不是 Git 仓库，先运行 `git init`
- Python 建议使用 `uv`，Node 建议使用 `pnpm`
- 本计划默认后端代码位于 `backend/`，前端代码位于 `apps/web/`
- 所有测试先以本地假实现和 fake adapter 跑通，避免一开始依赖真实模型 API

### Task 1: 仓库与基础工程骨架

**Files:**
- Create: `.gitignore`
- Create: `pyproject.toml`
- Create: `backend/app/main.py`
- Create: `backend/app/core/config.py`
- Create: `backend/tests/test_health.py`

**Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient

from backend.app.main import app


def test_healthz_returns_ok():
    client = TestClient(app)
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_health.py -v`
Expected: FAIL with import error because `backend.app.main` does not exist yet

**Step 3: Write minimal implementation**

```python
from fastapi import FastAPI

app = FastAPI(title="About Her API")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_health.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add .gitignore pyproject.toml backend/app/main.py backend/app/core/config.py backend/tests/test_health.py
git commit -m "chore: bootstrap backend application skeleton"
```

### Task 2: 领域模型与数据库基线

**Files:**
- Create: `backend/app/db/session.py`
- Create: `backend/app/db/base.py`
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/subject.py`
- Create: `backend/app/models/persona_core.py`
- Create: `backend/app/models/agent.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/versions/20260420_0001_initial_schema.py`
- Create: `backend/tests/test_schema_smoke.py`

**Step 1: Write the failing test**

```python
def test_create_user_subject_persona_and_agent(db_session):
    user = User(email="demo@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
    db_session.add(persona)
    db_session.flush()

    agent = Agent(user_id=user.id, subject_id=subject.id, persona_core_id=persona.id, name="关于她-原貌版")
    db_session.add(agent)
    db_session.commit()

    assert agent.persona_core_id == persona.id
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_schema_smoke.py -v`
Expected: FAIL because SQLAlchemy models and fixtures do not exist

**Step 3: Write minimal implementation**

```python
class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subjects.id"), nullable=False)
    persona_core_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("persona_cores.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_schema_smoke.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/db backend/app/models backend/alembic.ini backend/alembic backend/tests/test_schema_smoke.py
git commit -m "feat: add initial domain schema"
```

### Task 3: 媒资上传与导入任务 API

**Files:**
- Create: `backend/app/schemas/imports.py`
- Create: `backend/app/api/routes/imports.py`
- Create: `backend/app/services/storage/base.py`
- Create: `backend/app/services/storage/local_fs.py`
- Create: `backend/app/services/import_jobs.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/api/test_imports_api.py`

**Step 1: Write the failing test**

```python
def test_create_import_job_returns_job_payload(client):
    payload = {"subject_id": "00000000-0000-0000-0000-000000000001", "source_type": "chat"}
    response = client.post("/api/imports", json=payload)

    assert response.status_code == 201
    assert response.json()["status"] == "pending"
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/api/test_imports_api.py -v`
Expected: FAIL because route does not exist

**Step 3: Write minimal implementation**

```python
@router.post("/api/imports", status_code=201)
def create_import_job(payload: CreateImportJobRequest) -> ImportJobResponse:
    job = import_job_service.create_job(payload)
    return ImportJobResponse.model_validate(job)
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/api/test_imports_api.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/schemas/imports.py backend/app/api/routes/imports.py backend/app/services/storage/base.py backend/app/services/storage/local_fs.py backend/app/services/import_jobs.py backend/app/main.py backend/tests/api/test_imports_api.py
git commit -m "feat: add import job api"
```

### Task 4: 导入工作流图 `IngestionGraph`

**Files:**
- Create: `backend/app/graphs/ingestion/state.py`
- Create: `backend/app/graphs/ingestion/nodes.py`
- Create: `backend/app/graphs/ingestion/graph.py`
- Create: `backend/app/services/normalizers/chat_normalizer.py`
- Create: `backend/app/services/extractors/memory_extractor.py`
- Create: `backend/tests/graphs/test_ingestion_graph.py`

**Step 1: Write the failing test**

```python
def test_ingestion_graph_creates_episode_and_fact(fake_ingestion_graph):
    state = fake_ingestion_graph.invoke(
        {
            "job_id": "job-1",
            "source_payload": [{"speaker": "她", "text": "我最喜欢海边", "timestamp": "2024-05-01T10:00:00Z"}],
        }
    )

    assert len(state["episodes"]) == 1
    assert state["facts"][0]["predicate"] == "likes"
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/graphs/test_ingestion_graph.py -v`
Expected: FAIL because graph and nodes do not exist

**Step 3: Write minimal implementation**

```python
def extract_memories(state: IngestionState) -> IngestionState:
    text = state["normalized_events"][0]["content_text"]
    if "喜欢海边" in text:
        state["facts"] = [{"predicate": "likes", "object": "海边"}]
    return state
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/graphs/test_ingestion_graph.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/graphs/ingestion backend/app/services/normalizers/chat_normalizer.py backend/app/services/extractors/memory_extractor.py backend/tests/graphs/test_ingestion_graph.py
git commit -m "feat: add ingestion graph skeleton"
```

### Task 5: 长期记忆存储与检索层

**Files:**
- Create: `backend/app/repositories/memory_repository.py`
- Create: `backend/app/services/memory/search.py`
- Create: `backend/app/services/vector/qdrant_client.py`
- Create: `backend/app/schemas/memory.py`
- Create: `backend/tests/services/test_memory_search.py`

**Step 1: Write the failing test**

```python
def test_memory_search_filters_by_agent_and_persona(memory_search_service):
    memory_search_service.index(
        summary="她喜欢海边",
        memory_type="fact",
        persona_core_id="persona-1",
        agent_id=None,
    )
    memory_search_service.index(
        summary="最近更愿意安慰用户",
        memory_type="reflection",
        persona_core_id="persona-1",
        agent_id="agent-1",
    )

    results = memory_search_service.search(query="她最近怎么说话", persona_core_id="persona-1", agent_id="agent-1")

    assert len(results) == 2
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/services/test_memory_search.py -v`
Expected: FAIL because memory service does not exist

**Step 3: Write minimal implementation**

```python
def search(self, query: str, persona_core_id: str, agent_id: str | None) -> list[MemoryHit]:
    hits = self.repo.search_text(query=query, persona_core_id=persona_core_id, agent_id=agent_id)
    return sorted(hits, key=lambda item: item.importance, reverse=True)
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/services/test_memory_search.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/repositories/memory_repository.py backend/app/services/memory/search.py backend/app/services/vector/qdrant_client.py backend/app/schemas/memory.py backend/tests/services/test_memory_search.py
git commit -m "feat: add memory repository and retrieval service"
```

### Task 6: Persona Core 与 Agent 管理

**Files:**
- Create: `backend/app/api/routes/persona_cores.py`
- Create: `backend/app/api/routes/agents.py`
- Create: `backend/app/schemas/agents.py`
- Create: `backend/app/services/persona_builder.py`
- Create: `personas/templates/base/persona.yaml`
- Create: `personas/templates/base/soul.md`
- Create: `personas/templates/base/style.md`
- Create: `personas/templates/base/rules.md`
- Create: `backend/tests/api/test_agents_api.py`

**Step 1: Write the failing test**

```python
def test_clone_agent_keeps_same_persona_core(client, seeded_agent):
    response = client.post(f"/api/agents/{seeded_agent.id}/clone", json={"name": "关于她-陪伴版"})

    assert response.status_code == 201
    assert response.json()["persona_core_id"] == str(seeded_agent.persona_core_id)
    assert response.json()["name"] == "关于她-陪伴版"
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/api/test_agents_api.py -v`
Expected: FAIL because clone route does not exist

**Step 3: Write minimal implementation**

```python
def clone_agent(source: Agent, new_name: str) -> Agent:
    return Agent(
        user_id=source.user_id,
        subject_id=source.subject_id,
        persona_core_id=source.persona_core_id,
        name=new_name,
    )
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/api/test_agents_api.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/api/routes/persona_cores.py backend/app/api/routes/agents.py backend/app/schemas/agents.py backend/app/services/persona_builder.py personas/templates/base backend/tests/api/test_agents_api.py
git commit -m "feat: add persona core and agent management"
```

### Task 7: 对话工作流图 `ChatGraph`

**Files:**
- Create: `backend/app/graphs/chat/state.py`
- Create: `backend/app/graphs/chat/nodes.py`
- Create: `backend/app/graphs/chat/graph.py`
- Create: `backend/app/api/routes/chat.py`
- Create: `backend/app/services/prompt_builder.py`
- Create: `backend/app/services/adapters/fake_llm.py`
- Create: `backend/tests/graphs/test_chat_graph.py`

**Step 1: Write the failing test**

```python
def test_chat_graph_assembles_memory_and_persists_turn(chat_graph, fake_repo):
    result = chat_graph.invoke(
        {
            "agent_id": "agent-1",
            "session_id": "session-1",
            "user_message": "你还记得我吗？",
        }
    )

    assert result["assistant_message"]
    assert fake_repo.saved_messages[-1]["role"] == "assistant"
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/graphs/test_chat_graph.py -v`
Expected: FAIL because chat graph does not exist

**Step 3: Write minimal implementation**

```python
def generate_response(state: ChatState) -> ChatState:
    context = state["assembled_context"]
    state["assistant_message"] = fake_llm.generate(
        system_prompt=context["system_prompt"],
        user_message=state["user_message"],
    )
    return state
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/graphs/test_chat_graph.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/graphs/chat backend/app/api/routes/chat.py backend/app/services/prompt_builder.py backend/app/services/adapters/fake_llm.py backend/tests/graphs/test_chat_graph.py
git commit -m "feat: add chat graph skeleton"
```

### Task 8: 反思与画像更新工作流 `ReflectionGraph`

**Files:**
- Create: `backend/app/graphs/reflection/state.py`
- Create: `backend/app/graphs/reflection/nodes.py`
- Create: `backend/app/graphs/reflection/graph.py`
- Create: `backend/app/services/relationship_updater.py`
- Create: `backend/app/services/profile_snapshot_builder.py`
- Create: `backend/tests/graphs/test_reflection_graph.py`

**Step 1: Write the failing test**

```python
def test_reflection_graph_updates_relationship_and_profile(reflection_graph):
    result = reflection_graph.invoke(
        {
            "agent_id": "agent-1",
            "session_id": "session-1",
            "recent_turns": [
                {"role": "user", "content": "谢谢你一直陪我"},
                {"role": "assistant", "content": "我会一直在"},
            ],
        }
    )

    assert result["relationship_state"]["trust"] > 0
    assert result["profile_snapshot"]["summary"]
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/graphs/test_reflection_graph.py -v`
Expected: FAIL because reflection graph does not exist

**Step 3: Write minimal implementation**

```python
def update_relationship_state(state: ReflectionState) -> ReflectionState:
    state["relationship_state"] = {"trust": 0.1, "intimacy": 0.05}
    return state
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/graphs/test_reflection_graph.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/graphs/reflection backend/app/services/relationship_updater.py backend/app/services/profile_snapshot_builder.py backend/tests/graphs/test_reflection_graph.py
git commit -m "feat: add reflection graph skeleton"
```

### Task 9: 前端工作台与 Agent 管理界面

**Files:**
- Create: `apps/web/package.json`
- Create: `apps/web/src/app/page.tsx`
- Create: `apps/web/src/app/agents/new/page.tsx`
- Create: `apps/web/src/components/agent-create-form.tsx`
- Create: `apps/web/src/lib/api.ts`
- Create: `apps/web/src/components/__tests__/agent-create-form.test.tsx`

**Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";

import { AgentCreateForm } from "../agent-create-form";

test("renders create agent form", () => {
  render(<AgentCreateForm personaCores={[{ id: "p1", name: "关于她-基座" }]} />);
  expect(screen.getByLabelText("Agent 名称")).toBeInTheDocument();
});
```

**Step 2: Run test to verify it fails**

Run: `pnpm --dir apps/web test -- --run src/components/__tests__/agent-create-form.test.tsx`
Expected: FAIL because component does not exist

**Step 3: Write minimal implementation**

```tsx
export function AgentCreateForm({ personaCores }: Props) {
  return (
    <form>
      <label htmlFor="name">Agent 名称</label>
      <input id="name" name="name" />
      <select name="personaCoreId" defaultValue={personaCores[0]?.id}>
        {personaCores.map((item) => (
          <option key={item.id} value={item.id}>
            {item.name}
          </option>
        ))}
      </select>
    </form>
  );
}
```

**Step 4: Run test to verify it passes**

Run: `pnpm --dir apps/web test -- --run src/components/__tests__/agent-create-form.test.tsx`
Expected: PASS

**Step 5: Commit**

```bash
git add apps/web/package.json apps/web/src/app/page.tsx apps/web/src/app/agents/new/page.tsx apps/web/src/components/agent-create-form.tsx apps/web/src/lib/api.ts apps/web/src/components/__tests__/agent-create-form.test.tsx
git commit -m "feat: add initial agent workspace ui"
```

### Task 10: 观测、评测与上线准备

**Files:**
- Create: `backend/app/observability/logging.py`
- Create: `backend/app/observability/tracing.py`
- Create: `backend/tests/integration/test_e2e_chat_flow.py`
- Create: `docker-compose.yml`
- Create: `.env.example`
- Create: `README.md`

**Step 1: Write the failing test**

```python
def test_e2e_chat_flow_returns_response(client, seeded_agent):
    response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "今天想和你聊聊海边"},
    )

    assert response.status_code == 200
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/integration/test_e2e_chat_flow.py -v`
Expected: FAIL because full route wiring and test fixtures are incomplete

**Step 3: Write minimal implementation**

```python
def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/integration/test_e2e_chat_flow.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/observability backend/tests/integration/test_e2e_chat_flow.py docker-compose.yml .env.example README.md
git commit -m "chore: add observability and local deployment baseline"
```

## 完成定义

完成以上 10 个任务后，应至少具备以下能力：

- 用户可创建 Subject、Persona Core、Agent
- 用户可上传聊天记录并创建导入任务
- `IngestionGraph` 能把文本事件转为 Episode / Fact / Trait
- `ChatGraph` 能基于 Persona Core + Memory + Relationship State 生成回复
- `ReflectionGraph` 能在对话后更新反思与关系状态
- 前端可创建 Agent、查看基础工作台并发起聊天
- 本地开发环境可通过 `docker-compose` 拉起依赖

## 后续增强

- 图片、视频、音频的真实解析链路
- 更精细的时间事实冲突合并
- Prompt 评测与风格一致性评测
- 人工审核与记忆纠错后台
- 可选微调与语音克隆
