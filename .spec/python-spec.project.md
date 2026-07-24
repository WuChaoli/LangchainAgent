# Python 项目覆盖

## 当前事实

- 项目最低 Python 版本为 3.11，CI 同时覆盖 3.11 与 3.12；生产包位于
  `src/agent/`。
- 依赖和 Python 环境由 `uv` 与 `uv.lock` 管理。
- 当前代码质量门禁是 `uv run ruff check src tests` 和
  `uv run mypy src`。

## 后续计划

- Phase 4 才会把 mypy 替换为固定版本 Pyright，并让新增或实质修改模块进入
  strict 清单；完成迁移前不得把 Pyright strict 写成当前门禁。
