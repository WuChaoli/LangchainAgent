# Tool 项目覆盖

## 已确认分配

- LangchainAgent 的 Serena 端口段分配为 `9130–9139`，主 checkout 预留
  `9130`，worktree 将使用各自的稳定租约和绝对路径身份。

## 当前边界

- Serena registry、生命周期脚本和 Codex URL 配置属于用户级环境，不在本仓库
  版本控制内；当前可用性必须从本机配置、进程和端口重新取证。
- Desktop 重启后的 MCP 发现、两个窗口共享主 checkout PID、worktree 独立
  端口/PID 和停止后的降级行为仍待独立复验。
- Serena 不可用时使用 LSP、`rg`、Git 和直接文件读取降级，并明确代码智能与
  符号分析证据缺口。
- PID、端口租约、日志和运行状态只能进入本机状态目录，不得提交 Git。
