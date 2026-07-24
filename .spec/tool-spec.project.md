# Tool 项目覆盖

## 已确认分配

- LangchainAgent 的 Serena 端口段分配为 `9130–9139`，主 checkout 预留
  `9130`，worktree 将使用各自的稳定租约和绝对路径身份。

## 当前边界

- Serena runtime 属于 Phase 3，当前尚未实现；`status`、`doctor`、租约、
  start/stop 和 Codex MCP 连接均不得声称可用。
- Phase 3 完成前或 Serena 不可用时，使用 `rg`、Git 和仓库验证命令降级，
  并明确代码智能与符号分析证据缺口。
- PID、端口租约、日志和运行状态只能进入本机状态目录，不得提交 Git。
