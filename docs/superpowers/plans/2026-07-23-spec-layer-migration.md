# Spec Layer Migration Implementation Plan

> **Status:** 十二域相关步骤已由
> `docs/superpowers/plans/2026-07-24-harness-agent-tool-governance.md`
> 取代；历史任务和验证证据保留，不再按本文件的十二域常量执行。
>
> 下文全部十二域目标、计数和命令仅作为历史记录，不可继续执行。

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** 创建十二个共享规范基线、LangchainAgent 稀疏项目覆盖和最小 AGENTS 路由，并验证典型任务上下文预算。

**Architecture:** 共享基线是用户级事实源，项目 `.spec/*-spec.md` 是被 Git 忽略的软链接；项目只跟踪确有差异的 `*.project.md`。用户级 AGENTS 只保存个人偏好，项目 AGENTS 只保存安全内核、事实来源和阶段化路由。

**Tech Stack:** Markdown、PowerShell、Git、`agents-md-spec` CLI。

## Global Constraints

- 共享写入、用户级 AGENTS 写入和项目写入是三个独立事务。
- 十二个 base 每个 ≤ 8 KiB，目标 ≤ 4 KiB。
- project 每个 ≤ 4 KiB，目标 ≤ 2 KiB。
- 不创建空 project 文件。
- 项目 AGENTS ≤ 8 KiB，目标 ≤ 6 KiB。
- 普通任务首次最多两个领域。

---

### Task 1：精简用户级 AGENTS

**Files:**
- Modify: `C:\Users\wuchaoli\.codex\AGENTS.md`

- [ ] **Step 1: Scan and back up the user-level target**

Run `agents-md-spec scan` and a separate backup transaction owned by `C:\Users\wuchaoli`.

- [ ] **Step 2: Keep only durable personal preferences**

Keep:

- 与用户交流和文档默认使用简体中文；
- 代码标识符、变量、方法、类、API、协议字段和文件名使用 English；
- 无依赖与冲突时并行工具调用，环境允许时积极使用 Subagent；
- 修改前读取真实文件，完成前用真实证据验证；
- LSP 可用时优先结构定位，否则使用搜索和文件读取。

Remove language、测试、Git、PR、CI、架构和 Harness 手册正文。

- [ ] **Step 3: Validate byte usage and loading**

Run scan again. Expected: global file loads, contains no project-specific paths and byte usage decreases.

- [ ] **Step 4: Commit in owning repository**

```powershell
git -C C:\Users\wuchaoli add -- .codex/AGENTS.md
git -C C:\Users\wuchaoli commit -m "docs: 精简用户级Agent执行偏好"
```

### Task 2：创建十二个共享基线

**Files:**
- Create: `C:\Users\wuchaoli\.agents\specs\python-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\testing-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\external-services-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\security-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\documentation-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\git-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\pull-request-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\ci-cd-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\debug-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\observability-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\architecture-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\harness-spec.md`

- [ ] **Step 1: Obtain shared-write authorization and back up all twelve targets**

Report exact paths and affected local repositories before writing.

- [ ] **Step 2: Write concise normative baselines**

Each file must contain only decision-changing rules:

- `python`: uv、Ruff、Pyright 1.1.411、渐进 strict、类型、公共 API。
- `testing`: Unit/Fake integration/real integration/E2E、确定性、复现。
- `external-services`: composition root、显式注入、Protocol/ABC、超时和错误转换。
- `security`: 凭据、权限、输入、网络、依赖、敏感日志和危险操作。
- `documentation`: 中文说明、证据、链接、职责和历史文档边界。
- `git`: commit、保护分支、worktree、`.env`、精确 diff 和恢复。
- `pull-request`: 标题、正文、证据、评审、门禁和合并策略。
- `ci-cd`: 锁定环境、并行检查、权限、制品、部署和回滚。
- `debug`: 复现、证据、假设、实验、根因、临时日志和回归。
- `observability`: 日志、指标、Trace、数据流、数据库和 Profiling。
- `architecture`: 组件、依赖方向、契约、工厂、公共 API 和数据流。
- `harness`: audit/approve/apply/validate、能力模型、Agent/Skill/Tool 选择和评分。

Tutorial、长示例和项目路径不得进入共享文件。

- [ ] **Step 3: Measure every file**

Run `scan-specs`. Expected: all twelve base files are at or below 8192 UTF-8 bytes; soft-limit exceptions are explained and reduced where possible.

- [ ] **Step 4: Commit shared files**

```powershell
git -C C:\Users\wuchaoli add -- .agents/specs
git -C C:\Users\wuchaoli commit -m "docs: 增加共享Agent规范"
```

### Task 3：创建 LangchainAgent 稀疏项目覆盖

**Files:**
- Create: `.spec/python-spec.project.md`
- Create: `.spec/testing-spec.project.md`
- Create: `.spec/external-services-spec.project.md`
- Create: `.spec/git-spec.project.md`
- Create: `.spec/ci-cd-spec.project.md`
- Create: `.spec/observability-spec.project.md`
- Create: `.spec/architecture-spec.project.md`
- Create: `.spec/harness-spec.project.md`

- [ ] **Step 1: Back up project targets**

Back up `AGENTS.md`, `.gitignore` and `.spec/` in one project transaction.

- [ ] **Step 2: Initialize only eight approved overrides**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py init-specs --root . --domain python --domain testing --domain external-services --domain git --domain ci-cd --domain observability --domain architecture --domain harness
```

Expected: exactly eight `*.project.md` files; no security、documentation、pull-request or debug project file.

- [ ] **Step 3: Populate only repository differences**

- `python`: Python 3.11、`src/agent`、Pyright include/strict 迁移范围。
- `testing`: `tests/unit_tests`、`tests/integration_tests`、marker 和项目命令。
- `external-services`: RAGFlow、Qwen/DashScope、LangSmith、Provider 与 composition root。
- `git`: 当前 dev/task/release 分支事实及 worktree 环境规则。
- `ci-cd`: 当前 Workflow、Ruff/Pyright/pytest 门禁和 CD `N/A`。
- `observability`: Graph/node/tool/model/RAGFlow 信号、LangSmith 可选、数据库 `N/A`。
- `architecture`: 当前模块、依赖方向、稳定导出和内部命名。
- `harness`: LangchainAgent 命令入口、Serena 项目端口段和不适用能力。

Do not repeat baseline prose.

- [ ] **Step 4: Verify sparse state and budgets**

Expected: 8/8 present project files tracked after staging, each ≤ 4096 bytes.

### Task 4：建立十二个项目链接与精确忽略

**Files:**
- Modify: `.gitignore`
- Create locally: `.spec/*-spec.md` symbolic links

- [ ] **Step 1: Create all base links**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py link-specs --root . --specs-home C:\Users\wuchaoli\.agents\specs
```

- [ ] **Step 2: Add exactly twelve ignore entries**

```gitignore
.spec/python-spec.md
.spec/testing-spec.md
.spec/external-services-spec.md
.spec/security-spec.md
.spec/documentation-spec.md
.spec/git-spec.md
.spec/pull-request-spec.md
.spec/ci-cd-spec.md
.spec/debug-spec.md
.spec/observability-spec.md
.spec/architecture-spec.md
.spec/harness-spec.md
```

- [ ] **Step 3: Verify**

Expected:

- 12/12 links point to matching shared files;
- links are ignored;
- `*.project.md` are not ignored;
- no regular-file copy masquerades as a link.

### Task 5：重写项目 AGENTS 为最小路由

**Files:**
- Modify: `AGENTS.md`

- [ ] **Step 1: Write the startup kernel**

Keep:

- `src/`、tests、配置和真实命令是事实来源；
- 最小安全内核；
- base then optional project read order；
- missing-base warning and continuation；
- first load maximum two domains；
- phase-based incremental routing；
- 6/8 KiB AGENTS and 16/24 KiB task Spec budgets；
- README and design-plan navigation.

- [ ] **Step 2: Add phase-based mapping**

Do not load Git/PR/CI during coding. Do not load Harness for ordinary code、test、debug、CI、PR or worktree usage. Security is loaded only for actual trust-boundary work.

- [ ] **Step 3: Remove migrated manuals**

Remove detailed Python、testing、integration、Git、PR and general style rules already represented in Specs.

- [ ] **Step 4: Validate**

Run scan. Expected: project AGENTS ≤ 8192 bytes, no truncation, all twelve literal base paths mapped.

### Task 6：演练典型任务上下文

**Files:**
- Verify only: `AGENTS.md`, `.spec/`

- [ ] **Step 1: Simple Python edit**

Selected domains: `python`. Expected: base + optional project ≤ 12 KiB and first load count 1.

- [ ] **Step 2: External-service bug reproduction**

Initial domains: `debug`, `external-services`. Add `python` and `testing` only when entering implementation/test stages. Expected: no stage exceeds first-load rule; aggregate ≤ 24 KiB or section-level reads are used.

- [ ] **Step 3: PR delivery**

Load `git` only at commit stage and `pull-request` only at PR stage. Expected: neither is read during initial coding.

- [ ] **Step 4: Harness audit**

Load `harness` only. Add `security` only if the audit actually evaluates sensitive permissions or MCP trust boundaries.

- [ ] **Step 5: Commit project layer**

```powershell
git add -- AGENTS.md .gitignore .spec docs/superpowers
git diff --cached --check
git commit -m "docs: 增加项目规范分层治理"
```
