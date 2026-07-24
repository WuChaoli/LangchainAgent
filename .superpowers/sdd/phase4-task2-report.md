# Phase 4 Task 2 Report — Graph 核心与生产装配分离

## 范围与架构结果

- 新增 `src/agent/agents/rag_assistant/factory.py`，作为无副作用的公开
  factory：`RAGFlowProvider` 以 `CatalogClient` 和 `RetrievalClient` 的最小
  structural Protocol 组合表达所需能力；核心 `create_graph` 只接受显式
  `model` 与 `client`，不读取 Settings，也不构造真实模型或客户端。
- `create_production_graph(settings)` 成为唯一的真实装配点：它创建聊天模型和
  `RAGFlowClient` 后调用核心 factory。
- `rag_assistant.__init__` 只从 factory 显式导出稳定 API 和 `__all__`，因此
  `import agent.agents.rag_assistant` 不会读取环境或装配真实依赖。
- `graph.py` 保留 LangGraph discovery 所需的
  `graph = create_production_graph(Settings.from_env())`，并为了既有
  `graph` 模块调用方兼容性重新导出 factory 符号。

## 架构裁决与偏差理由

任务简报同时要求 `graph.py` 保留 discovery 装配、包导入无副作用。若将核心
factory 放在 `graph.py`，包级导出会加载 discovery 并触发 `Settings.from_env()`；
因此按已裁决方案新增 `factory.py`。这是为满足两个约束所需的最小模块拆分，未
引入 ABC、registry 或额外服务抽象，且保留现有消费者专用 Protocol。

## RED 到 GREEN

先保留并补全 Task 1 的 RED 契约，原始受控命令：

```powershell
uv run pytest -q tests/integration_tests/test_graph.py
```

RED 结果：`3 failed, 3 passed in 5.29s`。

- `create_graph(model=model, client=client)` 仍错误要求 positional
  `settings`。
- 空调用的异常消息不含缺失的 `model` 与 `client`。
- 包级尚未导出 factory API。

完成最小实现与调用点迁移后，复跑同一 focused 命令：

```text
6 passed in 1.49s
```

新增/保留测试证明：核心可由 Fake model/client 显式创建；省略依赖会在 Python
调用边界产生 `TypeError`；重新加载包级 API 时会拦截 `Settings.from_env` 且不加载
discovery `graph` 模块。原有三项 Graph 集成测试也都改为显式 Fake 依赖。

## 验证命令

所有命令在项目受控提升环境运行，未改变项目解释器、venv、依赖或缓存配置。

```text
uv run pytest -q tests/integration_tests/test_graph.py
6 passed in 1.49s

uv run pytest -q -m "not real_integration"
22 passed in 1.57s

uv run ruff format --check src tests
26 files already formatted

uv run ruff check src tests
All checks passed!

uv run mypy src
Success: no issues found in 18 source files
```

## Diff 与提交

- 修改：`graph.py`、`__init__.py`、`tests/integration_tests/test_graph.py`。
- 新增：`factory.py`。
- 提交前基线：`4595985`（`dev`）。
- 本报告与 Task 2 代码一同提交，提交信息：`重构：分离Graph核心与生产依赖装配`。
