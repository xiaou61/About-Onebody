# 关于她 系统设计

## 1. 产品定义

`关于她` 不是单一聊天机器人，而是一个 `单用户 -> 多 Subject -> 多 Persona Core -> 多 Agent` 的数字人格系统。

系统的核心目标有三个：

1. 让用户可以导入某个人的聊天记录、图片、视频、语音等资料，构建一个可追溯的人格基座。
2. 允许同一用户基于同一人格基座创建多个 Agent，例如“原貌版”“陪伴版”“成长版”“治愈版”。
3. 让 Agent 在持续对话中形成新的关系记忆与阶段性成长，但又不污染最初的人格历史。

这意味着系统必须同时支持两种看起来矛盾、实际上互补的能力：

- `历史复刻`：尽可能忠于导入资料中的表达方式、偏好、关系模式与时间线。
- `持续成长`：在用户继续使用的过程中，基于新对话不断形成新的会话记忆、关系状态与反思总结。

## 2. 核心设计原则

### 2.1 双层人格

- `历史人格层`：来源于原始资料，是“她曾经是谁”，强调证据、时间、可追溯和低篡改。
- `成长人格层`：来源于系统运行后的新对话，是“她现在如何继续存在”，允许新增记忆与关系变化。

### 2.2 记忆优先，微调可选

第一版系统以 `长期记忆系统` 为中心，而不是把“训练一个模型”当作主路径。微调只作为后续增强风格一致性、口头禅拟合和表达细节的可选层。

### 2.3 Agent 负责编排，不负责一切

需要使用 Agent，但 Agent 主要用于：

- 记忆抽取
- 检索规划
- 对话上下文组装
- 反思与画像刷新

而不是把上传、清洗、存储、权限校验、转码等确定性逻辑全部做成 Agent。

### 2.4 所有长期记忆都必须可追溯

任何画像、事实、偏好、关系判断，都应能回溯到：

- 原始聊天片段
- 图片/视频帧
- OCR/ASR/VLM 结果
- 后续会话中的具体消息

### 2.5 一个用户可以有多个 Agent

Agent 是运行时人格实例，不等同于 Subject，也不等同于 Persona Core。多个 Agent 可以共享同一人格基座，但必须拥有独立的：

- 会话历史
- 关系状态
- 成长反思
- 运行配置

### 2.6 从一开始就按多模态设计，但按阶段交付

第一版优先支持文本导入与人格构建，图片/视频/语音解析作为第二阶段扩展，但数据模型和存储设计要从开始就为多模态预留。

## 3. 核心领域模型

### 3.1 User

平台用户。拥有多个 Subject、Persona Core、Agent、会话、导入任务。

### 3.2 Subject

现实世界中的“被复刻对象”，例如“她”。一个 Subject 对应一组原始资料来源，但不直接用于对话。

### 3.3 Persona Core

从 Subject 的历史资料中提炼出的人格基座。内容包括：

- 稳定自我叙述
- 语言风格
- 高置信偏好
- 价值观与关系模式
- 典型表达样本
- 时间线摘要

Persona Core 可以存在多个版本，用于保留重新抽取或人工修订后的版本快照。

### 3.4 Agent

具体可聊天的实例。Agent 绑定一个 Persona Core，并有自己独立的：

- 记忆策略
- System Prompt / Persona 文件
- Relationship State
- Chat Session
- Reflection Memory

### 3.5 Raw Evidence

原始导入资料与解析附件，包含：

- 聊天记录文件
- 图片
- 视频
- 音频
- OCR/ASR/VLM 文本
- 导入元数据

### 3.6 Memory

统一的长期记忆概念，但内部按类型分层：

- `episode`：事件性记忆
- `fact`：结构化事实
- `profile_trait`：人物画像特征
- `style_sample`：语言风格样本
- `reflection`：反思总结
- `relationship`：关系相关记忆
- `session_summary`：会话沉淀摘要

### 3.7 Relationship State

表示“某个用户与某个 Agent 当前是什么关系”的运行时状态。建议至少包含：

- trust
- intimacy
- mood
- energy
- attachment_summary
- sensitive_topics

### 3.8 Import Job

一次导入任务，负责把一个或多个原始来源转换成统一事件流，并触发后续记忆提取与画像刷新。

## 4. 总体架构

建议采用前后端分离的单仓架构：

```text
apps/
  web/                 # Next.js 管理台与聊天界面
backend/
  app/
    api/               # FastAPI 路由
    graphs/            # LangGraph 工作流
    domain/            # 领域模型
    repositories/      # 数据访问
    services/          # 确定性业务逻辑
    workers/           # 异步任务入口
    adapters/          # LLM / ASR / VLM / Embedding 适配
    prompts/           # 提示词模板
  tests/
infra/
  docker/
personas/
  templates/
docs/
  plans/
```

### 4.1 前端层

使用 `Next.js + React + TypeScript`，承担：

- 登录与用户空间
- Subject 管理
- Agent 创建与配置
- 文件导入
- 聊天界面
- 记忆查看器
- 画像查看器
- 关系状态与调试面板

### 4.2 API 层

使用 `FastAPI` 作为 HTTP 与 SSE/流式接口入口，承担：

- 用户、Subject、Agent、Session 管理
- 文件上传与导入任务创建
- 触发 LangGraph 工作流
- 对外统一模型接口
- 记忆查询与调试接口

### 4.3 Orchestration 层

使用 `LangGraph` 作为有状态工作流编排层，负责三类核心流程：

- `IngestionGraph`
- `ChatGraph`
- `ReflectionGraph`

### 4.4 Storage 层

- `PostgreSQL`：主业务数据、结构化记忆、时间事实、元数据
- `Qdrant`：向量检索与混合召回
- `对象文件存储`：图片、视频、音频、导入文件、抽帧结果
- `Redis`：短期缓存、队列、中间态

### 4.5 Model Adapter 层

通过统一接口适配：

- Chat LLM
- Embedding
- OCR
- ASR
- VLM
- Reranker

避免业务逻辑与单一厂商 API 绑定。

## 5. 记忆系统设计

### 5.1 记忆分层

#### A. Raw Evidence Store

保存所有原始输入与解析产物，是系统最底层事实来源。

#### B. Episode Store

把原始资料整理成“发生过什么”的事件单元。每条 Episode 至少带有：

- subject_id
- source_type
- participants
- happened_at
- content
- evidence_refs

#### C. Temporal Fact Store

保存原子事实与关系，并支持时间有效区间：

- valid_from
- valid_to
- confidence
- source_evidence_ids

新事实出现时关闭旧事实的有效窗口，而不是直接覆盖。

#### D. Profile Store

保存人物画像的高层结构，例如：

- 基本描述
- 性格标签
- 价值观
- 长期偏好
- 语言风格
- 关系模式
- 常见情绪表达

#### E. Session Memory

当前 Agent 与用户最近的短期上下文，不追求永久保存全部细节，但会作为长期记忆提取的输入。

#### F. Reflection Memory

后台反思后生成的高价值总结，例如：

- 最近关系变化
- 反复出现的主题
- 用户重要偏好
- Agent 对用户的长期观察

#### G. Relationship State

是一种“可计算态”，不是普通文本记忆。它直接影响后续回复的语气、亲密度和界限。

### 5.2 检索时的上下文拼装

每次对话前，建议统一从五路上下文中取数：

1. 当前 Session 的最近消息
2. Persona Core 的稳定人格摘要
3. 与当前 query 相关的 Episode / Reflection
4. 当前仍有效的 Temporal Facts
5. 当前用户与 Agent 的 Relationship State

最终由 `ChatGraph` 统一排序、裁剪、拼装，送入生成节点。

## 6. 导入与解析工作流

导入流程不应直接把原始资料塞进向量库，而应拆为明确阶段：

1. `上传与登记`
2. `格式标准化`
3. `多模态解析`
4. `事件分段`
5. `记忆抽取`
6. `去重与合并`
7. `画像刷新`

### 6.1 标准化目标

无论来源是聊天记录、图片、视频还是语音，最终都转为统一的事件流结构：

```json
{
  "source_type": "chat|image|video|audio",
  "participants": ["user", "subject"],
  "happened_at": "2025-01-01T10:00:00Z",
  "content_text": "...",
  "media_refs": [],
  "metadata": {}
}
```

### 6.2 解析策略

- 图片：OCR + VLM 标签 + 场景/人物/情绪描述
- 视频：抽帧 + ASR + VLM + 时间片摘要
- 音频：ASR + 说话人分离（后续）
- 聊天：消息标准化、参与人映射、时间矫正、引用关系解析

### 6.3 抽取产物

导入完成后至少生成四类产物：

- 事件 Episode
- 原子 Fact
- 风格 Style Sample
- 画像 Trait

第一版不强求所有类型都完美，但表结构要允许持续补抽。

## 7. 对话工作流

### 7.1 对话请求处理流程

1. 加载 Agent 配置
2. 读取 Relationship State
3. 检索相关长期记忆
4. 组装上下文
5. 生成回复
6. 持久化消息
7. 异步写入 Session Summary 和长期记忆候选

### 7.2 对话后写回

对话后的写回建议分为冷热两条路径：

- `热路径`：只做消息落库、关系轻量更新、短期记忆缓存
- `冷路径`：异步做事实抽取、反思总结、画像修正

这样可以保证主对话链路延迟可控。

### 7.3 多 Agent 策略

在“一个用户 N 个 Agent”的前提下，每个 Agent 都应拥有：

- 独立 Session 历史
- 独立 Relationship State
- 独立 Reflection Memory

但可以共享：

- Subject
- Persona Core
- Raw Evidence
- 部分高置信历史事实

### 7.4 Persona Core 与 Agent 分离的价值

这样做可以支持：

- 原貌版 Agent 与成长版 Agent 共存
- 不同模式的角色共用基础人格
- 修改某个 Agent 的表达策略时不污染底层资料

## 8. LangGraph 图划分

### 8.1 `IngestionGraph`

负责导入侧工作流，建议节点包括：

- `register_import`
- `normalize_source`
- `extract_multimodal_text`
- `segment_episodes`
- `extract_memories`
- `merge_conflicts`
- `persist_results`
- `refresh_persona_core`

### 8.2 `ChatGraph`

负责一次对话请求的完整编排，建议节点包括：

- `load_agent_runtime`
- `retrieve_relevant_memory`
- `assemble_prompt_context`
- `generate_response`
- `persist_session_turn`
- `enqueue_reflection`

### 8.3 `ReflectionGraph`

负责后台冷路径记忆沉淀，建议节点包括：

- `load_recent_turns`
- `extract_durable_memories`
- `update_relationship_state`
- `update_profile_snapshot`
- `store_reflection`

### 8.4 为什么主编排使用 LangGraph

它更适合本项目的原因不是“它能做 Agent”，而是：

- 可以表达有状态图流程
- 适合长任务与后台任务
- 适合把对话、导入、反思三类工作流统一在一个运行模型里
- 后续更容易接入人工审核、中断、重试和调试

## 9. 数据存储设计

### 9.1 PostgreSQL 主表建议

| 表名 | 作用 |
| --- | --- |
| `users` | 平台用户 |
| `subjects` | 被复刻对象 |
| `persona_cores` | 人格基座主表 |
| `persona_core_versions` | 人格基座版本快照 |
| `agents` | 具体 Agent 实例 |
| `agent_persona_bindings` | Agent 与 Persona Core 绑定关系 |
| `import_jobs` | 导入任务 |
| `raw_assets` | 原始文件与媒资 |
| `raw_events` | 标准化后的原始事件流 |
| `episodes` | 事件记忆 |
| `temporal_facts` | 带时间区间的原子事实 |
| `memory_items` | 统一长期记忆元表 |
| `memory_evidence_links` | 记忆与证据映射 |
| `style_samples` | 风格样本 |
| `profile_snapshots` | 人物画像快照 |
| `chat_sessions` | 对话 Session |
| `chat_messages` | 对话消息 |
| `relationship_states` | 用户与 Agent 的关系状态 |
| `reflection_records` | 反思记录 |
| `job_runs` | 图工作流运行记录 |

### 9.2 `memory_items` 统一模型建议

建议用统一表承载长期记忆元数据，再按类型扩展：

- `id`
- `user_id`
- `subject_id`
- `persona_core_id`
- `agent_id` nullable
- `memory_type`
- `summary`
- `importance`
- `confidence`
- `happened_at`
- `valid_from`
- `valid_to`
- `status`
- `embedding_ref`
- `metadata_json`

这样可以同时支持：

- 共享人格记忆
- 某个 Agent 私有记忆
- 后续新增新的 memory type

### 9.3 Qdrant 集合建议

至少准备三个 collection：

- `persona_memory`：历史人格与共享记忆
- `agent_memory`：Agent 私有成长记忆
- `style_samples`：风格检索与示例召回

每条向量都保留 payload：

- `memory_id`
- `user_id`
- `subject_id`
- `persona_core_id`
- `agent_id`
- `memory_type`
- `valid_from`
- `valid_to`
- `importance`

### 9.4 文件存储建议

第一阶段默认使用 `本地文件系统`，不额外引入独立对象存储服务。

建议目录结构：

```text
storage/
  imports/
    {user_id}/
      {job_id}/
  assets/
    {subject_id}/
      images/
      videos/
      audios/
  derived/
    {subject_id}/
      ocr/
      asr/
      frames/
      summaries/
  exports/
    {user_id}/
```

- `imports/` 原始导入包
- `assets/` 图片、视频、音频原件
- `derived/` OCR/ASR/抽帧结果
- `exports/` 导出文件

### 9.5 文件元数据建议

文件本身落本地磁盘，元数据落 PostgreSQL。建议单独维护 `raw_assets` 表，至少包含：

- `id`
- `user_id`
- `subject_id`
- `import_job_id`
- `storage_type`，第一阶段固定为 `local_fs`
- `relative_path`
- `original_filename`
- `mime_type`
- `size_bytes`
- `sha256`
- `width`
- `height`
- `duration_ms`
- `created_at`

### 9.6 文件存储抽象建议

即便第一阶段只用本地文件系统，也建议在代码层保留统一接口：

```python
class StorageProvider(Protocol):
    def save_file(self, *, relative_path: str, file_bytes: bytes, mime_type: str) -> StoredFile: ...
    def open_file(self, *, relative_path: str) -> BinaryIO: ...
    def delete_file(self, *, relative_path: str) -> None: ...
    def exists(self, *, relative_path: str) -> bool: ...
```

第一阶段实现 `LocalFileStorageProvider`，后续可平滑增加：

- `S3StorageProvider`
- `R2StorageProvider`
- `OSSStorageProvider`

### 9.7 为什么当前优先本地文件系统

原因不是“本地方案更高级”，而是它在当前阶段更合适：

- 减少一个基础设施依赖
- 降低本地开发复杂度
- Windows 开发与单机调试更直接
- 当前项目的真正难点在记忆系统与工作流，不在文件对象服务

只要元数据和存储接口抽象好，后续迁移到云对象存储并不困难。

## 10. API 边界

### 10.1 用户与 Subject

- `POST /api/subjects`
- `GET /api/subjects`
- `GET /api/subjects/{subject_id}`
- `PATCH /api/subjects/{subject_id}`

### 10.2 Persona Core

- `POST /api/persona-cores/build`
- `GET /api/persona-cores/{persona_core_id}`
- `GET /api/persona-cores/{persona_core_id}/versions`
- `POST /api/persona-cores/{persona_core_id}/refresh`

### 10.3 Agent

- `POST /api/agents`
- `GET /api/agents`
- `GET /api/agents/{agent_id}`
- `PATCH /api/agents/{agent_id}`
- `POST /api/agents/{agent_id}/clone`
- `POST /api/agents/{agent_id}/archive`

### 10.4 导入

- `POST /api/imports`
- `POST /api/imports/upload`
- `GET /api/imports/{job_id}`
- `POST /api/imports/{job_id}/run`
- `GET /api/imports/{job_id}/events`

### 10.5 对话

- `POST /api/chat/{agent_id}/sessions`
- `GET /api/chat/{agent_id}/sessions/{session_id}`
- `POST /api/chat/{agent_id}/sessions/{session_id}/messages`
- `POST /api/chat/{agent_id}/stream`

### 10.6 记忆与画像调试

- `GET /api/memory/{agent_id}/search`
- `GET /api/memory/{agent_id}/timeline`
- `GET /api/memory/{agent_id}/profile`
- `GET /api/memory/{agent_id}/relationship-state`
- `POST /api/memory/{agent_id}/relationship-state/recalculate`

### 10.7 为什么要做调试接口

这个产品天然是黑盒感极强的。没有调试接口，后续你无法回答：

- 为什么这次像她
- 为什么这次不像她
- 这句话用了哪些记忆
- 这条画像来自哪段证据
- 哪个 Agent 的关系状态发生了变化

## 11. 人格文件组织

建议采用接近 `skill / layered character` 的文件式组织：

```text
personas/
  about-her/
    persona.yaml
    soul.md
    style.md
    rules.md
    memories_policy.yaml
    examples.md
```

### 11.1 文件职责

- `persona.yaml`：Agent 元数据、模型选择、温度、检索开关、显示名
- `soul.md`：稳定人格核心、自我认知、长期价值观
- `style.md`：说话风格、语速感、句长、口头禅、措辞偏好
- `rules.md`：禁区、边界、身份声明、内容安全策略
- `memories_policy.yaml`：记忆写入与读取策略，例如不同 memory_type 的权重
- `examples.md`：典型表达样本与 few-shot 语料

### 11.2 为什么保留文件式人格

因为它具备数据库人格快照没有的优势：

- 可人工编辑
- 可版本管理
- 可审查
- 可快速复制出多个 Agent 变体

## 12. 技术栈选择

### 12.1 前端

- `Next.js`
- `React`
- `TypeScript`
- `Tailwind CSS`
- `shadcn/ui`

理由：适合做管理台、导入页、聊天页、记忆调试页、画像浏览页。

### 12.2 后端

- `FastAPI`
- `Pydantic`
- `SQLAlchemy 2.x`
- `Alembic`

理由：Python 在多模态解析、LLM 调用、结构化抽取与后台工作流方面更顺手。

### 12.3 Agent / Workflow

- `LangGraph` 作为主编排
- `LangChain` 只作为可选工具适配层
- `LlamaIndex` 仅在文档检索与多模态问答有明显收益时局部引入

### 12.4 数据与基础设施

- `PostgreSQL`
- `Qdrant`
- `Redis`
- `本地文件系统`

### 12.4.1 本地优先的基础设施组合

当前最推荐的第一阶段组合是：

- `PostgreSQL`：业务数据、时间事实、文件元数据
- `Qdrant`：长期记忆语义检索
- `Redis`：队列与缓存
- `Local FS`：原始导入文件与多模态解析产物

这套组合已经足够支撑：

- 文本聊天导入
- 图片、视频、音频原文件保存
- OCR/ASR/抽帧派生文件管理
- 单机或轻量部署

### 12.4.2 后续迁移路径

当进入云部署或多节点部署阶段时，再把 `Local FS` 替换为云对象存储即可。

迁移条件通常包括：

- 多实例部署需要共享文件
- 需要 CDN / 外链访问
- 视频与音频文件体积快速增长
- 需要更稳定的备份策略

### 12.5 模型层

建议统一抽象为 provider adapter，不在业务里写死单一厂商。

第一版推荐支持：

- Chat Model
- Embedding Model
- ASR Model
- VLM Model

### 12.6 为什么不推荐第一版就上 Neo4j

时间图谱的思想必须有，但图数据库不一定第一天就必须上。

第一版完全可以用：

- PostgreSQL 存 temporal facts 和 evidence links
- Qdrant 存语义召回

等图遍历需求明确以后，再把这部分演进到专门的图后端。

## 13. 实施阶段

### Phase 1: 文本导入与基础人格构建

- 支持文本聊天记录导入
- 建立 Subject / Persona Core / Agent 模型
- 实现基础 `ChatGraph`
- 支持基础长期记忆写回

### Phase 2: 多 Agent 与关系状态

- 一个用户创建多个 Agent
- 共享 Persona Core
- 各自维护 Relationship State
- 增加记忆查看器与画像调试

### Phase 3: 多模态导入

- 图片 OCR/VLM
- 视频抽帧 + ASR + VLM
- 语音 ASR
- 多模态证据链

### Phase 4: 风格强化与评测

- 话风拟合评测
- 可选微调
- Prompt / Example / Style Memory 联合优化

## 14. 风险与边界

### 14.1 伦理与身份标识

必须明确标识为 AI 数字人格，避免用户误以为是在与真实人物直接对话。

### 14.2 授权与隐私

导入聊天、照片、视频时必须考虑：

- 当事人授权
- 敏感信息脱敏
- 删除权与撤回权
- 媒资访问控制

### 14.3 “像她”并不等于“完全等于她”

系统输出是一种基于资料与后续互动生成的近似人格表现，不应被描述为真实本人。

### 14.4 技术风险

- 长期记忆污染
- 错误事实被高频强化
- 时间线冲突
- 多模态抽取误判
- Agent 风格漂移

需要通过证据追踪、人工审核入口和调试面板降低风险。

## 15. 参考项目

- `WeClone`：聊天记录复刻与微调入口
- `Mem0`：多层长期记忆
- `Graphiti`：时间上下文图谱
- `LangMem`：LangGraph 生态中的长期记忆层
- `Basic Memory` / `OpenClaw Basic Memory`：文件式、可编辑记忆
- `SimpleMem`：高压缩长期记忆
- `MemVerse`：多模态终身记忆
- `MemOS`：Memory OS 方向
- `Letta`：有状态、自改进 Agent
- `Cognee`：知识引擎与图向量混合检索
- `OpenMemory`：多记忆分区与时间图谱
- `MeuxCompanion`：layered character 与关系状态
- `a16z companion-app`：陪伴型产品壳

## 16. 推荐结论

最终建议是：

`关于她 = 一个单用户可创建多个数字人格 Agent 的长期记忆系统。`

其中：

- `Subject` 代表现实中的她
- `Persona Core` 代表从历史资料中抽出的稳定人格基座
- `Agent` 代表可对话、可成长、可分化的具体实例

系统主轴采用：

`FastAPI + LangGraph + PostgreSQL + Qdrant + Redis + 对象文件存储 + Next.js`

这是当前阶段兼顾：

- 可开发性
- 可调试性
- 可扩展性
- 多 Agent 支持
- 长期记忆能力

的一条最平衡路线。

## 17. 参考链接

- WeClone: https://github.com/xming521/WeClone
- Mem0: https://github.com/mem0ai/mem0
- Graphiti: https://github.com/getzep/graphiti
- LangMem: https://github.com/langchain-ai/langmem
- Basic Memory: https://github.com/basicmachines-co/basic-memory
- OpenClaw Basic Memory: https://github.com/basicmachines-co/openclaw-basic-memory
- SimpleMem: https://github.com/aiming-lab/SimpleMem
- MemVerse: https://github.com/KnowledgeXLab/MemVerse
- MemOS: https://github.com/MemTensor/MemOS
- Letta: https://github.com/letta-ai/letta
- Cognee: https://github.com/topoteretes/cognee
- OpenMemory: https://github.com/CaviraOSS/OpenMemory
- MeuxCompanion: https://github.com/meet447/MeuxCompanion
- companion-app: https://github.com/a16z-infra/companion-app
