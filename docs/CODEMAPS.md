# LangchainAgent 架构地图

本文为当前实现的跨模块导航。行为事实仍以 `src/`、`tests/`、配置和 CI 为准；
设计与计划文档只用于补充背景。

## 1. 系统结构

```mermaid
flowchart LR
    User["用户消息"] --> Graph["RAGFlow Assistant Graph"]
    Settings["Settings.from_env()"] --> Production["create_production_graph()"]
    Production --> Model["ChatOpenAI / DashScope"]
    Production --> Client["RAGFlowClient"]
    Model --> Core["create_graph(model, client)"]
    Client --> Core
    Core --> Graph
    Graph --> Catalog["load_dataset_catalog"]
    Catalog --> React["LangChain ReAct Agent"]
    React --> Search["ragflow_search Tool"]
    Search --> Client
    Prompt["YAML Prompt + dataset_prompt"] --> React
    Errors["handle_tool_errors"] --> React
```

核心边界：

- `src/agent/agents/rag_assistant/factory.py` 负责 Graph 装配。
- `create_graph()` 是可测试的核心工厂，只接收显式注入的模型和客户端。
- `create_production_graph()` 是生产 composition root，创建真实模型与
  `RAGFlowClient`。
- `src/agent/agents/rag_assistant/graph.py` 只为 LangGraph 配置中的发现入口创建
  模块级 `graph`；普通包导入不会读取环境。

## 2. 模块依赖

| 模块 | 责任 | 主要依赖 | 被谁使用 |
|---|---|---|---|
| `agent.configuration` | 读取并校验运行配置 | 环境变量 | 生产工厂、模型工厂 |
| `agent.models.factory` | 创建 OpenAI 兼容 ChatModel | `Settings`、`ChatOpenAI` | 生产工厂 |
| `agent.integrations.ragflow` | RAGFlow HTTP 与响应归一化 | `httpx` | 生产工厂、节点、Tool |
| `agent.agents.rag_assistant.nodes` | 加载知识库目录 | `CatalogClient` Protocol | Graph 工厂 |
| `agent.tools.ragflow_search` | 校验知识库范围并执行检索 | `RetrievalClient` Protocol | Graph 工厂 |
| `agent.prompts.loader` | 加载 YAML Prompt 并注入目录 | Prompt 文件、Graph State | 动态 Prompt |
| `agent.middleware.tool_errors` | 将可恢复 Tool 异常返回模型 | LangChain middleware | Graph 工厂 |
| `agent.agents.rag_assistant.factory` | 核心与生产 Graph 装配 | 上述模块 | 包 API、发现模块 |
| `agent.agents.rag_assistant.graph` | LangGraph 模块级发现入口 | 生产工厂、环境配置 | `langgraph.json` |

```mermaid
flowchart TD
    Discovery["rag_assistant.graph"] --> Factory["rag_assistant.factory"]
    Factory --> Nodes["rag_assistant.nodes"]
    Factory --> Tools["tools.ragflow_search"]
    Factory --> Models["models.factory"]
    Factory --> Integration["integrations.ragflow"]
    Factory --> Prompts["prompts.loader"]
    Factory --> Middleware["middleware.tool_errors"]
    Nodes -. "CatalogClient Protocol" .-> Integration
    Tools -. "RetrievalClient Protocol" .-> Integration
```

虚线表示协议兼容关系；节点与 Tool 不依赖具体 `RAGFlowClient`。

## 3. 关键数据流

### 生产发现与装配

```mermaid
sequenceDiagram
    participant L as LangGraph discovery
    participant G as rag_assistant.graph
    participant S as Settings
    participant F as create_production_graph
    participant M as ChatModel
    participant R as RAGFlowClient

    L->>G: import module-level graph
    G->>S: from_env()
    G->>F: create_production_graph(settings)
    F->>M: create_chat_model(settings)
    F->>R: construct client
    F->>F: create_graph(model, client)
    F-->>G: compiled graph
    G-->>L: graph
```

只有发现模块导入会触发真实依赖装配。测试和复用代码应从
`agent.agents.rag_assistant` 导入工厂，再注入 Fake/Mock 依赖。

### 一次用户请求

```mermaid
sequenceDiagram
    participant U as User
    participant G as Compiled Graph
    participant C as Catalog node
    participant A as ReAct Agent
    participant T as ragflow_search
    participant R as RAGFlow

    U->>G: messages
    G->>C: current state
    alt catalog absent
        C->>R: GET /api/v1/datasets
        R-->>C: normalized dataset catalog
        C-->>G: dataset_catalog
    else catalog present
        C-->>G: no change
    end
    G->>A: messages + dataset_catalog
    A->>T: query + selected dataset_ids
    T->>T: validate IDs against state catalog
    T->>R: POST /api/v1/retrieval
    R-->>T: normalized chunks
    T-->>A: structured result
    A-->>U: final answer
```

## 4. 不变量与边界

- 凭据只通过 `Settings` 进入生产 composition root，不写入日志、测试 fixture 或
  Git。
- 默认测试和 CI 必须使用 Fake ChatModel、Fake client 或
  `httpx.MockTransport`，并以 `-m "not real_integration"` 排除真实服务。
- `dataset_catalog` 是会话内允许访问的知识库集合；Tool 必须拒绝目录外 ID 和空
  选择。
- `RAGFlowClient` 负责 HTTP、认证头、超时和响应解析；Graph、节点与 Tool 不直接
  拼接 RAGFlow 请求。
- 核心工厂不得读取环境。只有 `graph.py` 的 LangGraph 发现入口允许装配生产依赖。
- `real_integration` 当前没有测试用例，因此真实服务验证为 `N/A`，不能由离线
  测试推断。

## 5. 术语

| 术语 | 含义 |
|---|---|
| composition root | 创建真实模型、客户端并把依赖连接到核心 Graph 的唯一入口 |
| discovery module | 为 LangGraph 暴露模块级 `graph` 的 `rag_assistant/graph.py` |
| core factory | 不读取环境、只使用显式依赖的 `create_graph()` |
| dataset catalog | 当前会话从 RAGFlow 加载的允许知识库列表 |
| Fake/Mock integration | 跨多个模块但不访问真实外部服务的集成测试 |
| real integration | 带 `real_integration` marker、需要真实服务与凭据的测试 |

## 6. 常见任务入口

| 任务 | 首要文件 | 配套验证 |
|---|---|---|
| 修改环境配置 | `src/agent/configuration.py` | `tests/unit_tests/test_configuration.py` |
| 修改模型创建 | `src/agent/models/factory.py` | `tests/integration_tests/test_graph.py` |
| 修改 RAGFlow 协议 | `src/agent/integrations/ragflow.py` | `tests/unit_tests/test_ragflow.py` |
| 修改目录加载 | `src/agent/agents/rag_assistant/nodes.py` | `tests/unit_tests/test_dataset_catalog.py` |
| 修改检索 Tool | `src/agent/tools/ragflow_search.py` | `tests/unit_tests/test_ragflow_tool.py` |
| 修改 Graph 装配 | `src/agent/agents/rag_assistant/factory.py` | `tests/integration_tests/test_graph.py` |
| 修改发现入口 | `src/agent/agents/rag_assistant/graph.py`、`langgraph.json` | `tests/integration_tests/test_graph.py` |
| 修改 Prompt | `src/agent/prompts/loader.py`、`src/agent/prompts/rag_assistant.yaml` | Graph 集成测试 |
| 修改质量门禁 | `pyproject.toml`、`package.json`、两条 workflow | Ruff、Pyright、pytest |

提交前至少运行：

```powershell
uv sync --locked
npm ci
uv run ruff format --check src tests
uv run ruff check src tests
npx --no-install pyright
uv run pytest -q -m "not real_integration"
```
