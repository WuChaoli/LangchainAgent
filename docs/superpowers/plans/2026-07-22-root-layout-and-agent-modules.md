# Root Layout And Agent Modules Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 `test01` 完整提升到仓库根目录，统一 uv 环境，并把当前 RAG Agent 拆成职责单一的模块。

**Architecture:** 根目录成为唯一 Python/LangGraph 项目。`agents/rag_assistant` 负责 Graph，公共 Tool、Prompt、Integration、Middleware 和模型工厂分别独立；Prompt 静态文本从 YAML 安全加载。

**Tech Stack:** Python 3.11+、uv、LangChain、LangGraph、PyYAML、Pydantic、pytest

## Global Constraints

- 只保留根目录一份 `pyproject.toml`、`uv.lock`、`.venv` 和 `.env`。
- 保留现有行为与未提交修改，不输出密钥。
- 当前不创建前端、API、数据库、Memory 或插件系统。

---

### Task 1: 提升项目根目录

**Files:**
- Move: `test01/src` → `src`
- Move: `test01/tests` → `tests`
- Move: `test01/static` → `static`
- Move: `test01/langgraph.json` → `langgraph.json`
- Merge: `test01/pyproject.toml` → `pyproject.toml`
- Merge: `test01/README.md` → `README.md`

- [ ] 先确认根目标不存在冲突，再移动受控文件和本地 `.env`。
- [ ] 合并依赖与工具配置，增加 `pyyaml>=6.0.2`。
- [ ] 更新 `langgraph.json` 为根目录模块路径。
- [ ] 运行 `uv lock` 和 `uv sync --group dev`。

### Task 2: 按职责拆分 Agent

**Files:**
- Create: `src/agent/agents/rag_assistant/{graph,state,nodes}.py`
- Create: `src/agent/tools/ragflow_search.py`
- Create: `src/agent/prompts/loader.py`
- Create: `src/agent/prompts/rag_assistant.yaml`
- Move: `src/agent/ragflow.py` → `src/agent/integrations/ragflow.py`
- Create: `src/agent/middleware/tool_errors.py`
- Create: `src/agent/models/factory.py`
- Remove: `src/agent/graph.py`

- [ ] 先更新测试导入到目标模块并确认缺少模块而失败。
- [ ] 移动 State、节点、Tool、Middleware、模型工厂和 Graph 装配。
- [ ] 把静态 Prompt 文本迁入 YAML，并通过 Pydantic 校验加载结果。
- [ ] 更新测试导入并运行单元与集成测试。

### Task 3: 根环境验证与清理

- [ ] 从根目录运行 `uv run pytest -q`。
- [ ] 运行 `uv run ruff check src tests` 和 `uv run mypy src`。
- [ ] 验证 Graph 入口和 `langgraph-api>=0.11.0`。
- [ ] 验证根环境成功后删除 `test01/.venv`、缓存和空目录。
- [ ] 检查 `git diff --check` 和最终文件树。
