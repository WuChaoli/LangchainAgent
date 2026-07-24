# Harness、Agent 与 Tool 分层治理设计

## 1. 背景与决策

现有项目规范体系把 Agent、Skill、MCP、LSP、CLI、代码智能工具和完整工作闭环都放在
`harness-spec` 中。该结构能够完成总体评分，但容易让总领规范同时承担领域细则，
并与 Python、测试、CI、安全等规范形成重复权威。

本设计将治理体系从十二个一等规范域扩展为十四个，并确立三层职责：

1. `harness-spec` 负责总体能力模型、八维评分、治理闭环和跨域编排。
2. `agent-spec` 负责永久 Agent 与临时 Subagent 的角色和执行边界。
3. `tool-spec` 负责 Skill、MCP、LSP、CLI 与代码智能工具的能力治理。

本设计是
`docs/superpowers/specs/2026-07-23-project-spec-governance-design.md`
的增量修订。两者冲突时，以本设计对规范域数量、Harness、Agent、Tool、任务路由和
迁移标准的定义为准。

## 2. 十四个一等规范域

治理引擎中的规范域顺序固定为：

```python
SPEC_DOMAINS = (
    "python",
    "testing",
    "external-services",
    "security",
    "documentation",
    "git",
    "pull-request",
    "ci-cd",
    "debug",
    "observability",
    "architecture",
    "agent",
    "tool",
    "harness",
)
```

`agent`、`tool` 与 `harness` 都是一等规范域，分别拥有：

- 用户级共享基线 `~/.agents/specs/<domain>-spec.md`；
- 项目共享链接 `.spec/<domain>-spec.md`；
- 可选的稀疏项目覆盖 `.spec/<domain>-spec.project.md`；
- 独立文件预算、链接检查、影响分析和修复能力；
- 由项目 `AGENTS.md` 集中维护的任务路由。

完整的 `structured` 标准立即改为 14/14 有效共享链接和 14/14 AGENTS 映射。
只有十二个领域的仓库报告为 `partial`，不设置兼容过渡状态。治理引擎使用
`impact` 找出受影响仓库，但不得自动修改其他仓库。

项目覆盖继续采用稀疏语义。缺少没有真实项目差异的 project 文件不扣分，也不影响
`structured`；空文件、占位文件、未跟踪但实际存在的文件仍属于治理问题。

## 3. 三层职责

### 3.1 harness-spec：总领治理

`harness-spec` 是低频元治理规范，负责：

- Agent Harness 的定义和完整任务闭环；
- `audit → approve → apply → validate` 四阶段门禁；
- `quick`、`targeted`、`full` 三种审查范围；
- 八维 100 分评分、L0–L5 成熟度和关键链路封顶；
- 典型任务闭环矩阵、证据等级、发现结构和独立复验；
- 按审查范围增量读取下层领域规范。

八维评分继续固定为：

| 维度 | 权重 |
|---|---:|
| 知识与导航 | 15 |
| 环境与隔离 | 15 |
| 代码智能 | 10 |
| 开发与测试 | 15 |
| 运行与观测 | 15 |
| Review 与交付 | 15 |
| Agent 能力治理 | 10 |
| 安全与维护 | 5 |

Harness 可以跨领域取证、审查和评分，但不是其他领域实施规则的第二事实来源。
例如，Harness 检查默认测试是否确定且可执行，具体测试分层仍以
`testing-spec` 为准。Harness 发现 Agent 或 Tool 子项问题时，必须读取对应下层
规范后再判断，不在自身正文复制细则。

### 3.2 agent-spec：执行角色治理

`agent-spec` 负责：

- 永久 Agent 与临时 Subagent 的适用边界；
- 角色职责、输入、输出、报告契约和停止条件；
- 模型选择、reasoning effort、上下文预算和成本边界；
- `sandbox_mode`、可写范围、外部副作用和权限最小化；
- 上下文隔离、任务 brief、artifact handoff 和状态回报；
- 实现、审查与复验的独立性；
- Agent 定义的创建、更新、验证、归档和清理；
- 并发 Agent 的文件所有权、冲突预防和失败升级。

永久 Agent 只用于高频、职责稳定、输出契约明确且确需独立权限或上下文的角色。
一次性、低频或任务特定工作默认使用临时 Subagent。Agent 不因能够调用某个工具而
拥有该工具的配置权；工具权限和健康要求以 `tool-spec` 为准。

### 3.3 tool-spec：工具能力治理

`tool-spec` 负责：

- Skill、MCP、LSP、CLI、浏览器和代码智能工具的适用场景；
- 能力缺口分析、能力去重和最小载体选择；
- 安装来源、版本锁定、完整性与信任边界；
- 配置、凭据、权限、网络和工作目录边界；
- `status`、`doctor`、健康检查、身份校验和可观测状态；
- 启动、连接、复用、停止、清理和升级生命周期；
- 工具失败时的明确警告、有限重试和已验证降级路径；
- 项目与 worktree 身份隔离、端口和进程归属；
- 工具移除、替换和失效能力清理。

`tool-spec` 不规定业务代码、测试策略或 CI 实现，也不定义 Agent 角色。Serena 的
连接方式、项目端口段、worktree 租约和进程生命周期属于 Tool；是否需要由独立
Agent 执行审查属于 Agent；这些能力如何计入总体成熟度属于 Harness。

## 4. 任务路由与上下文预算

项目 `AGENTS.md` 是唯一任务路由入口。各 Spec 可以说明职责边界，但不得自行定义
关键词触发器。

新增和修订的能力映射为：

| 能力标签 | 触发条件 | 初始读取 |
|---|---|---|
| `harness` | 审查或建设完整 Agent 工作闭环 | `harness-spec` |
| `agent-design` | 新建、修改或审查 Agent/Subagent | `agent-spec` |
| `agent-interface` | 修改 Agent 报告、交接或公共契约 | `agent-spec`、`architecture-spec` |
| `tooling` | 新增、移除、配置或评估 Skill/MCP/LSP/CLI | `tool-spec` |
| `tool-security` | 工具访问凭据、网络或敏感资源 | `tool-spec`、`security-spec` |
| `environment` | 修改初始化、worktree、端口或本地服务生命周期 | `tool-spec`、对应语言规范 |
| `developer-experience` | 改进仓库命令或 Agent 开发入口 | `tool-spec` |
| `agent-observability` | 让 Agent 获取工具或运行时反馈 | `tool-spec`、`observability-spec` |

使用已配置的普通工具不自动加载 `tool-spec`；调用普通 Subagent 也不自动加载
`agent-spec`。只有正在新增、修改、配置、审查或治理相应能力时才读取。

Harness 审查首次只读取 `harness-spec`。进入 Agent 或 Tool 子项时分别增量读取
`agent-spec` 或 `tool-spec`，进入其他工程维度时读取对应领域规范。`full` 审查
也不得一次预加载全部十四个文件，而应按维度和任务阶段读取必要章节。

普通任务继续遵循：

- 首次最多两个领域；
- 已读取 Spec 正文软上限 16 KiB、硬上限 24 KiB；
- 新领域只在当前阶段产生新的决策需要时增量加载；
- 达到硬上限时改为读取相关章节，不继续整文件加载。

## 5. LangchainAgent 稀疏项目覆盖

LangchainAgent 迁移后建立十四个共享链接，并跟踪九个有真实差异的项目覆盖：

1. `python-spec.project.md`
2. `testing-spec.project.md`
3. `external-services-spec.project.md`
4. `git-spec.project.md`
5. `ci-cd-spec.project.md`
6. `observability-spec.project.md`
7. `architecture-spec.project.md`
8. `tool-spec.project.md`
9. `harness-spec.project.md`

`tool-spec.project.md` 保存：

- Serena 的项目端口段和主 checkout 端口；
- worktree 独立租约与实例身份；
- 项目级工具入口、健康检查和降级方式；
- 不得提交的 PID、日志和运行状态。

`harness-spec.project.md` 保存 LangchainAgent 的闭环入口、实际验证命令、能力
不适用项和项目成熟度证据，不再保存 Serena 生命周期细节。

当前不创建 `agent-spec.project.md`。`harness-auditor` 是用户级通用 Agent，
LangchainAgent 尚无专属 Agent 角色差异；出现真实差异时再显式初始化。

## 6. 迁移与事务

### 6.1 治理引擎

治理引擎先通过 TDD 完成：

- 14 域固定顺序；
- 14/14 shared links 和 14/14 AGENTS mapping；
- 12/12 仓库报告 `partial`；
- 稀疏 project 文件只验证实际存在项；
- `init-specs`、`link-specs`、`check-links`、`repair-links` 和 `impact` 的
  十四域行为；
- 文件预算和 selected task context budget 不变。

Skill 全量单测和 UTF-8 validator 通过后，才能迁移共享规范。

### 6.2 共享规范

共享写入使用一个新的独立事务，目标包括现有十二个文件以及新增的
`agent-spec.md`、`tool-spec.md`。事务中：

- 新增 Agent 和 Tool 规范；
- 按本设计收缩 Harness；
- 删除 Python、Architecture、External Services 之间重复的契约正文；
- 将 Git 和 Pull Request 中固定的 `dev`、release 分支及合并策略改为读取仓库
  真实配置；
- 测试、CI 和安全只保留各自权威规则，不重复默认网络隔离正文。

失败时恢复全部目标并验证；成功时验证后清理事务。现有提交历史不改写，通过新的
纠正提交记录本次架构升级。

### 6.3 项目规范

项目写入使用独立事务，一次备份 `AGENTS.md`、`.gitignore` 和 `.spec/`：

- 初始化九个项目覆盖；
- 建立十四个共享链接；
- 添加十四条精确 `.gitignore` 规则；
- 将项目 AGENTS 重写为十四域最小路由器；
- 完成典型任务上下文演练；
- 验证后清理事务并提交。

链接缺失、目标错误、普通文件冒充链接或 project 文件不符合稀疏语义时明确失败。
修复链接不得覆盖普通文件，不自动修改 `impact` 发现的其他仓库。

## 7. 验证与失败处理

治理引擎验收：

- 全量 `unittest` 通过；
- Skill validator 在 UTF-8 模式通过；
- legacy、12 域 partial、14 域 structured fixture 通过；
- shared links、mapping、project sparsity 和 budgets 报告准确。

共享与项目层验收：

- 14/14 共享文件存在且每个不超过 8 KiB，目标不超过 4 KiB；
- 14/14 项目链接指向匹配共享文件；
- 14/14 AGENTS 映射存在；
- 9/9 项目覆盖存在、受 Git 跟踪且每个不超过 4 KiB，目标不超过 2 KiB；
- `agent-spec.project.md` 不存在且不被视为缺失；
- 链接正文、凭据、PID、日志和事务文件不进入 Git diff。

上下文演练至少覆盖：

1. Python 编辑：初始只读 `python-spec`。
2. 外部服务调试：初始读取 `debug-spec`、`external-services-spec`。
3. Agent 设计：初始读取 `agent-spec`，接口变化时增量读取
   `architecture-spec`。
4. Tool 配置：初始读取 `tool-spec`，涉及敏感权限时增量读取
   `security-spec`。
5. Harness full：初始读取 `harness-spec`，按评分维度分段读取下层规范。

任何验证失败都返回所属阶段修复，不在收尾阶段跨域打补丁。未完成事务必须恢复并
验证；只有恢复失败时保留事务备份作为故障证据。

## 8. 完成标准

本设计完成时：

- 治理引擎只认 14/14 为 `structured`；
- Harness、Agent 和 Tool 各有唯一、稳定且不重叠的权威边界；
- LangchainAgent 使用十四个共享链接和九个稀疏项目覆盖；
- 普通任务不因使用工具或 Subagent 自动加载元治理规范；
- Harness 保留跨域审查和八维评分能力，但不复制领域实施规则；
- 其他十二域仓库由 `impact` 明确报告为待迁移，不被自动修改；
- 所有事务、预算、测试、独立审查和 Git 交付证据完整。
