# Python 项目覆盖

## 当前事实

- 项目最低 Python 版本为 3.11，CI 同时覆盖 3.11 与 3.12；生产包位于
  `src/agent/`。
- 依赖和 Python 环境由 `uv` 与 `uv.lock` 管理。
- 当前代码质量门禁包含 Ruff format、Ruff lint 和固定版本
  `pyright@1.1.411`；Pyright 以 standard 模式覆盖 `src/` 与 `tests/`。
- `src/agent/agents/rag_assistant/__init__.py`、`factory.py` 和 `graph.py`
  已进入 Pyright strict 清单；扩展 strict 范围时应逐模块修复并保持门禁通过。
- 项目不再使用 mypy；不得在命令、文档或 CI 中恢复并行类型门禁。
