# Harness 项目覆盖

## 项目闭环入口

- 环境同步：`uv sync --locked` 与 `npm ci`。
- 当前质量证据：Ruff format、Ruff lint、Pyright 1.1.411 和
  `pytest -m "not real_integration"`；每次闭环还需记录
  `git diff --check`、Spec 链报告和实际命令输出。

## 当前能力边界

- 两条 CI workflow 可提供单元与 Fake/Mock 集成验证证据；CD、部署和数据库能力为
  `N/A`。
- Pyright、`real_integration` marker 和 production composition root 有仓库内
  版本化证据；`harness-auditor` 与 Serena runtime 位于用户级环境，不由本仓库
  代码或 CI 证明可用。
- Desktop 重启后的 Agent/MCP 发现、多窗口 PID/租约和故障降级仍待独立复验；
  完成前不得计为闭环能力。
- 项目 L0–L5 成熟度必须由一次有证据的 Harness 审查得出，不在项目规范中预设。
