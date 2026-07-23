# Parallel RAGFlow Tool Calls Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 通过动态系统提示词让 Agent 在复杂问题上同轮生成 2 至 3 个并行 RAGFlow Tool Call，同时保留简单问题的单次检索行为。

**Architecture:** 不修改 LangGraph 拓扑或 Tool schema。只增强 `build_agent_prompt()` 的行为约束，并用 Fake ChatModel 与带同步屏障的 Fake RAGFlow 客户端验证 ToolNode 确实并发执行三个调用。

**Tech Stack:** Python、LangChain `create_agent`、LangGraph ToolNode、pytest、AnyIO

## Global Constraints

- 复杂问题拆分为 2 至 3 个互补且不重复的检索方向。
- 多个 Tool Call 必须在同一轮发出，最大数量为 3。
- 简单问题不得强制拆分。
- 不修改 Tool schema、RAGFlow HTTP 客户端或图拓扑。

---

### Task 1: 动态提示词并行规则

**Files:**
- Modify: `test01/src/agent/graph.py`
- Test: `test01/tests/unit_tests/test_dataset_catalog.py`

**Interfaces:**
- Consumes: `build_agent_prompt(state: RagAgentState) -> str`
- Produces: 包含复杂问题拆分、同轮并行、最多 3 次、简单问题单次调用的系统提示词。

- [ ] **Step 1: Write the failing test**

```python
def test_prompt_instructs_bounded_parallel_search() -> None:
    prompt = build_agent_prompt({"messages": [], "dataset_catalog": []})
    assert "2 至 3 个" in prompt
    assert "同一轮" in prompt
    assert "最多并行调用 3 次" in prompt
    assert "简单且单一的问题只调用一次" in prompt
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run --project test01 pytest test01/tests/unit_tests/test_dataset_catalog.py::test_prompt_instructs_bounded_parallel_search -q`
Expected: FAIL because the current prompt has no parallel-search instructions.

- [ ] **Step 3: Write minimal implementation**

Append explicit instructions in `build_agent_prompt()` requiring 2–3 complementary queries in the same model turn, at most three calls, aggregation after completion, and a single call for simple questions.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run --project test01 pytest test01/tests/unit_tests/test_dataset_catalog.py -q`
Expected: PASS.

### Task 2: LangGraph 并发执行回归测试

**Files:**
- Modify: `test01/tests/integration_tests/test_graph.py`

**Interfaces:**
- Consumes: `create_graph()` and three tool calls returned in one `AIMessage`.
- Produces: A regression test that fails if ToolNode executes the calls serially.

- [ ] **Step 1: Write the concurrency test**

Create a fake retrieval client whose first three calls wait on an `anyio.Event`. Each call increments an active-call counter before waiting. The event is set only when all three calls are active. Invoke a fake model that emits three `ragflow_search` calls in one response and assert `maximum_active_calls == 3` and three results reach the model loop.

- [ ] **Step 2: Run the integration test**

Run: `uv run --project test01 pytest test01/tests/integration_tests/test_graph.py -q`
Expected: PASS, proving the existing ToolNode executes same-turn calls concurrently.

- [ ] **Step 3: Run full verification**

Run: `uv run --project test01 pytest test01/tests -q`
Expected: all tests pass.

Run: `uv run --project test01 ruff check test01/src test01/tests`
Expected: no lint errors.

Run: `uv run --project test01 mypy test01/src`
Expected: no type errors.
