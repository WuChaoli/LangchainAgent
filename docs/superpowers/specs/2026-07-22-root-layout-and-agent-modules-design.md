# 根目录合并与 Agent 模块拆分设计

## 目标

移除临时目录 `test01`，将其应用代码、测试、LangGraph 配置和本地环境配置提升到 `LangchainAgent` 根目录。仓库只保留一份 `pyproject.toml`、`uv.lock`、`.venv` 和 `.env`。在不改变现有行为的前提下，将当前单体 `graph.py` 拆分为可支持多个 Agent Graph、Tool 和 YAML Prompt 的最小模块结构。

## 目标结构

```text
LangchainAgent/
├─ src/agent/
│  ├─ agents/rag_assistant/
│  │  ├─ graph.py
│  │  ├─ state.py
│  │  └─ nodes.py
│  ├─ tools/ragflow_search.py
│  ├─ prompts/
│  │  ├─ loader.py
│  │  └─ rag_assistant.yaml
│  ├─ integrations/ragflow.py
│  ├─ middleware/tool_errors.py
│  ├─ models/factory.py
│  └─ configuration.py
├─ tests/
├─ static/
├─ docs/
├─ langgraph.json
├─ pyproject.toml
├─ uv.lock
├─ .env
├─ .env.example
├─ README.md
└─ LICENSE
```

## 边界

- `agents/rag_assistant` 只保存该 Agent 的 State、专属节点和 Graph 装配。
- `tools` 保存可被多个 Agent 复用的 LangChain Tool。
- `prompts` 使用 `yaml.safe_load()` 加载静态提示词，服务重启后生效。
- `integrations` 封装 RAGFlow 等外部服务协议。
- `middleware` 保存跨 Agent 的运行时中间件。
- `models` 负责模型实例创建。
- YAML 不包含密钥、Python import 路径或 Graph 控制流。
- 当前不创建前端、Business API、数据库、Memory、Registry 或插件框架。

## 迁移与安全

- `test01/.env` 移动到根目录 `.env`，不得输出或提交内容。
- 合并根目录项目元数据后重新生成唯一的 `uv.lock`。
- 先使用根 `.venv` 验证，再删除 `test01/.venv` 和空目录。
- 保留所有已有未提交源代码修改。
- LangGraph 入口改为 `./src/agent/agents/rag_assistant/graph.py:graph`。

## 验证

- 迁移前后的现有测试行为一致。
- 根目录执行 `uv run pytest -q`、Ruff 和 mypy 全部通过。
- 根环境可导入所有拆分模块并加载编译后的 Graph。
- 根环境的 `langgraph-api` 不低于 `0.11.0`。
