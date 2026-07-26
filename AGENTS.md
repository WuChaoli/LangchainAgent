# 仓库指南

## 事实来源与安全内核

- 当前行为以 `src/`、`tests/`、`pyproject.toml`、锁文件和 CI 配置为准。
- 不读取或提交 `.env`、凭据、PID、日志和本机运行状态；外部副作用必须在授权范围内。
- 共享 Spec 缺失时明确警告“本次未应用通用基线”，再使用项目规则继续，不自动生成。

## 规范读取

- 先读取 `.spec/<domain>-spec.md`，再读取存在的
  `.spec/<domain>-spec.project.md`。
- 普通任务首次最多两个领域；Spec 正文软上限 16 KiB、硬上限 24 KiB。
- 使用普通工具不自动加载 `tool-spec`，调用普通 Subagent 不自动加载
  `agent-spec`；只在治理相应能力时读取。

## 领域路由

| 阶段或能力 | 读取规范 |
|---|---|
| Python 实现 | `python-spec` |
| 测试 | `testing-spec` |
| 外部服务 | `external-services-spec` |
| 安全边界 | `security-spec` |
| 文档 | `documentation-spec` |
| Git | `git-spec` |
| PR | `pull-request-spec`、`git-spec` |
| CI/CD | `ci-cd-spec` |
| 调试 | `debug-spec` |
| 日志、Trace、性能 | `observability-spec` |
| 架构、接口、数据流 | `architecture-spec` |
| Agent/Subagent 治理 | `agent-spec` |
| Skill/MCP/LSP/CLI/Serena 治理 | `tool-spec` |
| Harness 审查与评分 | `harness-spec` |

## 基线路径

- `.spec/python-spec.md`
- `.spec/testing-spec.md`
- `.spec/external-services-spec.md`
- `.spec/security-spec.md`
- `.spec/documentation-spec.md`
- `.spec/git-spec.md`
- `.spec/pull-request-spec.md`
- `.spec/ci-cd-spec.md`
- `.spec/debug-spec.md`
- `.spec/observability-spec.md`
- `.spec/architecture-spec.md`
- `.spec/agent-spec.md`
- `.spec/tool-spec.md`
- `.spec/harness-spec.md`

## 最小导航

- 安装、配置和运行入口见 `README.md`。
- 跨模块架构、数据流与常见任务入口见 `docs/CODEMAPS.md`。
- 设计与实施背景见 `docs/superpowers/specs/` 和 `docs/superpowers/plans/`；
  历史设计不能替代当前代码和测试。
