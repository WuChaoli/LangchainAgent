# 项目规范治理总路线图

> **For agentic workers:** 本文件只负责阶段编排。执行任何阶段前，必须打开对应子计划，并使用 `superpowers:subagent-driven-development`（推荐）或 `superpowers:executing-plans` 逐任务实施。

**Goal:** 在不预加载全部规范的前提下，建立可初始化、审查、维护、验证和持续改进的 AGENTS、`.spec/` 与 Harness 治理体系。

**Architecture:** 项目 `AGENTS.md` 只作为自动加载的最小路由器；十四个共享基线位于 `~/.agents/specs/`，项目通过被忽略的软链接按需读取，只有真实项目差异才创建 Git 跟踪的 `*.project.md`。`harness-spec` 总领跨域治理，`agent-spec` 管理执行角色，`tool-spec` 管理工具能力。治理引擎、规范迁移、Harness/Serena 和 LangchainAgent 代码迁移分别执行和评审，避免单一计划与单次上下文过大。

**Tech Stack:** Python 3.11、PowerShell 7、Git、Markdown、`unittest`、uv、Ruff、Pyright 1.1.411、pytest、Serena Streamable HTTP。

## Global Constraints

- 项目 `AGENTS.md` 软目标 6 KiB、硬上限 8 KiB。
- 通用 Spec 软目标 4 KiB、硬上限 8 KiB。
- 项目 Spec 软目标 2 KiB、硬上限 4 KiB。
- 普通任务 Spec 总量软上限 16 KiB、硬上限 24 KiB。
- 普通任务首次最多读取两个领域，只按当前执行阶段增量加载。
- 共享基线固定十四个领域，顺序为 `python`、`testing`、`external-services`、`security`、`documentation`、`git`、`pull-request`、`ci-cd`、`debug`、`observability`、`architecture`、`agent`、`tool`、`harness`。
- 只有 14/14 有效共享链接和 14/14 `AGENTS.md` 映射属于 `structured`；不足十四域统一报告 `partial`。
- 项目覆盖采用稀疏结构，只为真实差异创建文件；LangchainAgent 固定跟踪九个 project override，不创建占位文件。
- `harness-spec` 负责总体能力模型、八维评分、治理闭环和跨域编排，不复制下层实施规则。
- `agent-spec` 负责 Agent/Subagent 的角色、模型、权限、上下文、交接、独立性和生命周期。
- `tool-spec` 负责 Skill、MCP、LSP、CLI、浏览器、Serena 与代码智能工具的来源、版本、权限、健康、降级和生命周期。
- 用户级文件、共享 Spec、Agent 定义和 Codex 配置分别使用独立授权与事务。
- 所有写入前创建 `.tmp/agents-md-spec/backups/<timestamp>` 事务备份；成功验证后删除，失败时恢复并验证。
- Commit 使用 `<动作>：<中文描述>`。

---

## 阶段与子计划

Phase 1/2 的领域数量和职责边界以
[Harness、Agent 与 Tool 分层治理设计](../specs/2026-07-24-harness-agent-tool-governance-design.md)
为准，纠正实施统一转到
[Harness、Agent 与 Tool 分层治理实施计划](./2026-07-24-harness-agent-tool-governance.md)。
两份 2026-07-23 子计划仅保留历史任务和验证证据，不再作为活跃执行入口。

### Phase 1：扩展 agents-md-spec 治理引擎

状态：已完成。十四域治理引擎、稀疏 project 语义、事务和预算验证均已通过。

历史计划：[agents-md-spec governance engine](./2026-07-23-agents-md-spec-governance-engine.md)

活跃纠正计划：[十四域分层治理实施计划](./2026-07-24-harness-agent-tool-governance.md) Task 1–2

交付：

- 十四领域发现、链接和治理形态扫描，顺序以 `agent`、`tool`、`harness` 收尾。
- 稀疏 project override 语义。
- 初始化、链接检查、修复、影响分析和共享事务。
- Spec 字节预算、阶段化加载规则，以及 Agent、Tool、Harness 的唯一职责边界。

进入条件：

- 用户已授权修改 `C:\Users\wuchaoli\.agents\skills\agents-md-spec`。

退出条件：

- Skill 单元测试和 validator 通过。
- legacy、partial、structured fixture 通过。
- 只有 14/14 通用链接和 14/14 映射属于 `structured`，但只验证实际存在的 project 文件。

### Phase 2：迁移共享与项目规范层

状态：已完成。十四个共享基线、十四个链接、九个 project override 和最小
`AGENTS.md` 已完成迁移并通过结构检查。

历史计划：[spec layer migration](./2026-07-23-spec-layer-migration.md)

活跃纠正计划：[十四域分层治理实施计划](./2026-07-24-harness-agent-tool-governance.md) Task 3–4

依赖：Phase 1 完成。

交付：

- 十四个共享基线，其中 `agent-spec`、`tool-spec`、`harness-spec` 分别承载执行角色、工具能力和总领治理。
- LangchainAgent 的九个稀疏 project override：`python`、`testing`、`external-services`、`git`、`ci-cd`、`observability`、`architecture`、`tool`、`harness`。
- 十四个项目软链接与精确 `.gitignore`。
- 精简后的用户级和项目级 `AGENTS.md`。

进入条件：

- 用户分别授权共享目录和用户级 AGENTS 写入。

退出条件：

- `AGENTS.md` 不超过 8 KiB。
- 所有 base/project 文件符合各自预算。
- 14/14 共享链接、14/14 映射和 9/9 LangchainAgent project override 验证通过。
- 典型任务加载演练不超过 24 KiB。
- 没有空 project 文件或“沿用通用规范”占位。

### Phase 3：建设 Harness 审查与 Serena 运行时

计划：[harness runtime](./2026-07-23-harness-runtime.md)

依赖：Phase 2 完成，使 Harness 可以读取最终规范路由。

状态：Task 1–4 的用户级实现与配置已完成；Task 5 仍需在重启后的 Codex
Desktop 新会话中复验 Agent/MCP 发现、多窗口实例隔离和停止后的降级行为。

交付：

- 只读 `harness-auditor` Agent 定义。
- `quick`、`targeted`、`full` 审查入口和报告契约。
- Windows Serena 项目端口段与 worktree 独立实例管理。
- Codex 从 stdio 启动模式迁移到 URL 连接和健康检查。

进入条件：

- 用户分别授权创建 Agent、写入 Serena 工具目录、启动本地后台进程和修改 `.codex/config.toml`。

退出条件：

- Harness 审查 Agent 无写权限。
- 相同 worktree 重复启动不新增 Serena 实例。
- 不同 worktree 不共享错误实例。
- Codex 窗口只连接，不创建 Serena 子进程。

### Phase 4：迁移 LangchainAgent 质量门禁与外部依赖装配

计划：[LangchainAgent quality migration](./2026-07-23-langchainagent-quality-migration.md)

依赖：Phase 2 完成。可以与 Phase 3 并行，但不得共享相同目标文件。

状态：已完成。生产装配边界、Pyright 1.1.411、测试分层和两条 CI workflow
均已通过离线验证和独立复审。

交付：

- mypy 迁移到固定版本 Pyright 1.1.411。
- 核心 Graph 显式依赖注入。
- 独立 `create_production_graph(settings)`。
- 默认测试排除真实外部服务。
- CI 使用 Ruff、Pyright 和非真实 pytest。

退出条件：

- `uv run ruff format --check src tests` 通过。
- `uv run ruff check src tests` 通过。
- `npx --no-install pyright` 通过。
- `uv run pytest -q -m "not real_integration"` 通过。

### Phase 5：独立复验与收尾

状态：项目规范同步、`docs/CODEMAPS.md`、六维 AGENTS 治理审查、14/14 链接、
14/14 映射、9/9 project override 和预算验证已通过；新的
`harness-auditor full` 复验仍受 Codex Desktop 重启边界阻塞。

执行顺序：

1. 创建新的 `harness-auditor` 实例进行 `full` 复验。
2. 重新运行 `agents-md-spec audit`，使用六维 AGENTS 治理评分。
3. 验证十四个通用链接、九个稀疏 project 文件、十四域映射和预算。
4. 验证 Git diff 不包含共享链接正文、凭据、PID 或 Serena 日志。
5. 对失败项回到所属子计划修复，不在收尾阶段跨域补丁。
6. 全部通过后清理事务备份并提交最终文档状态。

## 总体验收矩阵

| 能力 | 验收 |
|---|---|
| 自动加载 | 用户级与项目级 AGENTS 总量未截断，项目 AGENTS ≤ 8 KiB |
| 共享规范 | 14/14 存在，单文件 ≤ 8 KiB |
| 项目规范 | LangchainAgent 仅跟踪九个有真实差异的文件，单文件 ≤ 4 KiB |
| 路由 | 首次最多两个领域，按阶段增量读取 |
| 上下文 | 典型普通任务 Spec 总量 ≤ 24 KiB |
| 治理引擎 | scan/init/link/check/repair/impact/transaction 测试通过 |
| Harness | auditor 只读，修改交给主 Agent 或其他 Agent |
| Serena | 项目端口段、worktree 独立、连接失败可降级 |
| Python | uv、Ruff、Pyright 1.1.411、pytest 通过 |
| 外部服务 | 默认 Fake/Mock，无隐式真实回退 |
| 交付 | CI、独立审查、PR 证据和未验证范围完整 |

## 执行门禁

- 不允许一次性执行四个子计划。
- 每个 Phase 独立备份、实施、验证、评审和提交。
- 每个 Phase 完成后向用户报告实际 diff、真实验证和剩余风险，再进入下一阶段。
- Phase 3 涉及的后台进程、端口和用户级 Codex 配置必须再次获得明确授权；未经再次授权不得启动、写入或宣称完成。
