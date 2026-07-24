# LangchainAgent Quality and Composition Migration Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** 将 LangchainAgent 从 mypy 迁移到固定版本 Pyright，并将真实模型与 RAGFlow 创建集中到独立 production composition root。

**Architecture:** 核心 `create_graph` 只接收显式依赖，测试使用相同接口注入 Fake；`create_production_graph(settings)` 是唯一真实装配入口。CI 使用 uv、Ruff、Pyright 和默认排除真实集成的 pytest。

**Tech Stack:** Python 3.11、uv、Ruff、Pyright 1.1.411、pytest、LangGraph。

## Global Constraints

- 使用 `npm install --save-dev --save-exact pyright@1.1.411`。
- CI 使用 `npm ci` 和 `npx --no-install pyright`。
- 不保留 mypy 作为第二主要类型门禁。
- 存量生产代码使用 standard；新增和实质修改模块进入 strict 清单。
- 默认测试不得访问 Qwen、RAGFlow 或 LangSmith。
- 真实测试统一使用 `@pytest.mark.real_integration`。

---

### Task 1：建立显式装配的失败测试

**Files:**
- Modify: `tests/integration_tests/test_graph.py`
- Inspect: `src/agent/agents/rag_assistant/graph.py`

- [ ] **Step 1: Add tests for required dependencies**

```python
def test_create_graph_requires_only_injected_dependencies() -> None:
    model = ToolCallingChatModel(responses=[AIMessage(content="完成")])
    client = FakeRAGFlowClient()
    graph = create_graph(model=model, client=client)
    assert graph is not None
```

- [ ] **Step 2: Run focused tests**

```powershell
uv run pytest -q tests/integration_tests/test_graph.py
```

Expected: at least one test FAIL because current `create_graph` accepts settings and constructs defaults internally.

- [ ] **Step 3: Confirm existing call sites**

Use LSP references when available, otherwise:

```powershell
rg -n "create_graph\(" src tests
```

Record every caller before changing the signature.

### Task 2：实现核心 Graph 与 production composition root

**Files:**
- Modify: `src/agent/agents/rag_assistant/graph.py`
- Modify: `src/agent/agents/rag_assistant/__init__.py`
- Modify: tests discovered in Task 1

**Interfaces:**
- Produces: `create_graph(*, model: BaseChatModel, client: RAGFlowProvider) -> CompiledStateGraph`
- Produces: `create_production_graph(settings: Settings) -> CompiledStateGraph`

- [ ] **Step 1: Change the core signature**

Core requirements:

```python
def create_graph(
    *,
    model: BaseChatModel,
    client: RAGFlowProvider,
) -> CompiledStateGraph:
    ...
```

Do not instantiate a model or RAGFlow client inside this function. Missing dependencies fail at the Python call boundary; no fallback to real services.

- [ ] **Step 2: Add production factory**

```python
def create_production_graph(settings: Settings) -> CompiledStateGraph:
    model = create_chat_model(settings)
    client = RAGFlowClient(
        base_url=settings.ragflow_base_url,
        api_key=settings.ragflow_api_key,
        timeout_seconds=settings.ragflow_timeout_seconds,
    )
    return create_graph(model=model, client=client)
```

Define `RAGFlowProvider` as the minimal structural combination needed by the catalog node and retrieval tool. Keep the existing consumer-specific `CatalogClient` and `RetrievalClient` Protocols; do not introduce a registry or ABC without shared implementation.

- [ ] **Step 3: Export stable APIs**

Update `src/agent/agents/rag_assistant/__init__.py` with explicit imports and `__all__`. Do not execute configuration or network activity in `__init__.py`. Keep the LangGraph discovery export in `graph.py` as:

```python
graph = create_production_graph(Settings.from_env())
```

- [ ] **Step 4: Update tests and callers**

Tests call core with Fake. Runtime entrypoints call `create_production_graph`.

- [ ] **Step 5: Run focused and default tests**

```powershell
uv run pytest -q tests/integration_tests/test_graph.py
uv run pytest -q -m "not real_integration"
```

Expected: PASS with no real network.

- [ ] **Step 6: Commit**

```powershell
git add -- src/agent tests
git commit -m "refactor: 分离Graph核心与生产依赖装配"
```

### Task 3：迁移到官方 Pyright

**Files:**
- Modify: `pyproject.toml`
- Create: `package.json`
- Create: `package-lock.json`
- Modify or Delete: mypy-specific configuration only when no longer consumed

- [ ] **Step 1: Install exact Pyright**

```powershell
npm install --save-dev --save-exact pyright@1.1.411
```

Expected: exact version in `package.json` and lockfile created.

- [ ] **Step 2: Add Pyright configuration**

Configure:

```toml
[tool.pyright]
include = ["src", "tests"]
pythonVersion = "3.11"
typeCheckingMode = "standard"
strict = [
  "src/agent/agents/rag_assistant/graph.py",
]
```

Add every production module substantively modified during implementation to `strict`. Do not remove strict entries to make checks pass.

- [ ] **Step 3: Run Pyright and fix real findings**

```powershell
npx --no-install pyright
```

Expected: PASS. Fix types rather than blanket-suppressing diagnostics.

- [ ] **Step 4: Remove mypy gate**

Remove mypy dependency/config/CI command only after Pyright passes. Search:

```powershell
rg -n "mypy" pyproject.toml uv.lock README.md .github src tests
```

Retain historical references only in archived design/plan documents.

- [ ] **Step 5: Re-lock and validate**

```powershell
uv lock
uv sync --locked
npm ci
npx --no-install pyright
```

Expected: all PASS.

- [ ] **Step 6: Commit**

```powershell
git add -- pyproject.toml uv.lock package.json package-lock.json src tests
git commit -m "build: 迁移到固定版本Pyright"
```

### Task 4：分层真实集成测试

**Files:**
- Modify: `pyproject.toml`
- Modify: `tests/integration_tests/*.py`

- [ ] **Step 1: Register marker**

```toml
[tool.pytest.ini_options]
markers = [
  "real_integration: 访问真实模型、RAGFlow、LangSmith或其他外部服务",
]
```

- [ ] **Step 2: Mark only real-network tests**

Mock/Fake integration tests remain unmarked. Tests requiring credentials or network receive:

```python
@pytest.mark.real_integration
```

- [ ] **Step 3: Verify default isolation**

```powershell
uv run pytest -q -m "not real_integration"
```

Expected: PASS without credentials or outbound service access.

- [ ] **Step 4: Verify real test collection without execution**

```powershell
uv run pytest --collect-only -q -m real_integration
```

Expected: intended real tests are collected. Do not execute them without explicit authorization.

- [ ] **Step 5: Commit**

```powershell
git add -- pyproject.toml tests
git commit -m "test: 分离真实外部服务测试"
```

### Task 5：更新 CI 门禁

**Files:**
- Modify: `.github/workflows/*.yml`

- [ ] **Step 1: Use locked setup**

CI must run:

```text
uv sync --locked
npm ci
```

- [ ] **Step 2: Add independent checks**

```text
uv run ruff format --check src tests
uv run ruff check src tests
npx --no-install pyright
uv run pytest -q -m "not real_integration"
```

Independent checks may run in parallel after setup. Do not expose secrets to untrusted PRs.

- [ ] **Step 3: Validate locally**

Run all four commands. Expected: PASS.

- [ ] **Step 4: Commit**

```powershell
git add -- .github/workflows
git commit -m "ci: 使用Ruff、Pyright和离线测试门禁"
```

### Task 6：最终验证

**Files:**
- Verify only.

- [ ] **Step 1: Format modified Python**

```powershell
uv run ruff format src tests
uv run ruff format --check src tests
```

- [ ] **Step 2: Run lint、types and tests**

```powershell
uv run ruff check src tests
npx --no-install pyright
uv run pytest -q -m "not real_integration"
```

Expected: all PASS.

- [ ] **Step 3: Check external isolation**

Confirm default tests pass with real-service credentials absent or unset.

- [ ] **Step 4: Review diff**

```powershell
git diff --check
git status --short
```

Expected: only authorized code、test、lockfile and CI changes; no credentials, logs or temporary files.
