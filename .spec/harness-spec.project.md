# Harness 项目覆盖

## 项目闭环入口

- 环境同步：`uv sync --locked`。
- 当前质量证据：`uv run pytest -q`、`uv run ruff check src tests`、
  `uv run mypy src`；每次闭环还需记录 `git diff --check`、Spec 链报告和实际
  命令输出。

## 当前能力边界

- 两条 CI workflow 可提供单元与 Fake/Mock 集成验证证据；CD、部署和数据库能力
  为 `N/A`。
- Harness auditor 与 Serena 生命周期属于 Phase 3，Pyright、
  `real_integration` marker 和 production composition root 属于 Phase 4；
  未完成前不得计为现有能力。
- 项目 L0–L5 成熟度必须由一次有证据的 Harness 审查得出，不在项目规范中预设。
