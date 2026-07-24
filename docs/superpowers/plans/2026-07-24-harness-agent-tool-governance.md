# Harness、Agent 与 Tool 分层治理实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将项目规范体系从十二域升级为十四域，建立总领 `harness-spec`、执行角色 `agent-spec` 和工具能力 `tool-spec`，并把 LangchainAgent 迁移为十四个共享链接与九个稀疏项目覆盖。

**Architecture:** `agents-md-spec` 继续提供确定性扫描、链接、预算和事务能力，但完整结构只接受 14/14 共享链接与映射。Harness 负责跨域审查和评分，Agent 与 Tool 分别拥有独立事实源；项目 `AGENTS.md` 只做阶段化路由，不预加载全部规范。

**Tech Stack:** Python 3.11 standard library、`unittest`、Markdown、PowerShell 7、Git、`agents-md-spec`、uv。

## Global Constraints

- `SPEC_DOMAINS` 固定顺序为 `python`、`testing`、`external-services`、`security`、`documentation`、`git`、`pull-request`、`ci-cd`、`debug`、`observability`、`architecture`、`agent`、`tool`、`harness`。
- `structured` 唯一标准为 14/14 有效共享链接和 14/14 AGENTS 映射；12/12 必须报告 `partial`。
- project override 保持稀疏，只验证实际存在文件；LangchainAgent 最终跟踪九个 project 文件，不创建 `agent-spec.project.md`。
- `harness-spec` 负责能力模型、八维评分、治理闭环和跨域编排，不复制其他领域实施规则。
- `agent-spec` 负责 Agent/Subagent；`tool-spec` 负责 Skill、MCP、LSP、CLI、浏览器、Serena 和代码智能工具。
- 共享写入与项目写入使用独立事务；现有提交历史不改写。
- base Spec 软目标 4096 bytes、硬上限 8192 bytes；project Spec 软目标 2048 bytes、硬上限 4096 bytes。
- 普通任务首次最多两个领域；Spec 总量软上限 16 KiB、硬上限 24 KiB。
- `impact` 只报告其他十二域仓库，不自动修改。
- Commit 使用 `<中文动作>：<中文总结>`。

---

### Task 1：将治理引擎升级为十四域

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py:53-66`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py:321-470`

**Interfaces:**
- Preserves: `SPEC_DOMAINS: tuple[str, ...]`
- Preserves: `scan_specs(root: Path, specs_home: Path) -> dict[str, Any]`
- Produces: 14-domain `linked_base`、`mapping_coverage`、`pairs` and `governance_profile`

- [ ] **Step 1: Add exact-domain and migration tests**

Add the module-level constant immediately before
`SpecificationAuditAgentsTests`, then add both tests inside the class:

```python
EXPECTED_SPEC_DOMAINS = (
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


def test_spec_domains_have_fixed_fourteen_domain_order(self) -> None:
    self.assertEqual(audit_agents.SPEC_DOMAINS, EXPECTED_SPEC_DOMAINS)


def test_twelve_domain_repository_is_partial(self) -> None:
    for domain in ("agent", "tool"):
        base_path = self.repo / ".spec" / f"{domain}-spec.md"
        base_path.unlink()
        self.base_links.pop(base_path)
        (self.specs_home / f"{domain}-spec.md").unlink()
    legacy_domains = tuple(
        domain for domain in EXPECTED_SPEC_DOMAINS if domain not in {"agent", "tool"}
    )
    (self.repo / "AGENTS.md").write_text(
        "\n".join(f".spec/{domain}-spec.md" for domain in legacy_domains),
        encoding="utf-8",
    )

    report = self._scan()

    self.assertEqual(report["linked_base"], {"valid": 12, "expected": 14})
    self.assertEqual(report["mapping_coverage"], {"mapped": 12, "expected": 14})
    self.assertEqual(report["governance_profile"], "partial")
```

Update existing fixed assertions:

```python
self.assertEqual(report["linked_base"], {"valid": 14, "expected": 14})
self.assertEqual(report["mapping_coverage"], {"mapped": 14, "expected": 14})
self.assertEqual(
    legacy_report["linked_base"],
    {"valid": 0, "expected": 14},
)
self.assertEqual(
    legacy_report["mapping_coverage"],
    {"mapped": 0, "expected": 14},
)
```

Replace every hard-coded expected domain count in the specification scan tests;
keep `tracked_project == {"tracked": 0, "present": 0}` and the sparse project
expectation unchanged.

- [ ] **Step 2: Run RED and confirm the old twelve-domain behavior**

Run:

```powershell
python -m unittest discover `
  -s C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests `
  -p test_audit_agents.py -v
```

Expected: FAIL because `agent` and `tool` are absent and expected counts remain 12.

- [ ] **Step 3: Make the minimal production change**

Replace `SPEC_DOMAINS` with:

```python
SPEC_DOMAINS: tuple[str, ...] = (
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

Do not special-case 12-domain repositories. Existing dynamic loops in
`initialize_project_specs`、`create_spec_links`、`find_spec_impact` and
`scan_specs` must consume the fixed tuple.

- [ ] **Step 4: Run GREEN and the complete deterministic suite**

Run the Step 2 command.

Expected: 75 tests PASS, including legacy、12-domain partial、14-domain
structured、link maintenance、impact and transaction coverage.

- [ ] **Step 5: Validate the Skill in UTF-8 mode**

Run from the LangchainAgent worktree:

```powershell
$env:PYTHONUTF8 = "1"
uv run python `
  C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec
```

Expected: `Skill is valid!`

- [ ] **Step 6: Commit only the engine and tests**

```powershell
git -C C:\Users\wuchaoli add -- `
  .agents/skills/agents-md-spec/scripts/audit_agents.py `
  .agents/skills/agents-md-spec/tests/test_audit_agents.py
git -C C:\Users\wuchaoli diff --cached --check
git -C C:\Users\wuchaoli commit -m "开发：支持十四类项目规范"
```

### Task 2：更新 agents-md-spec 的语义契约

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\SKILL.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\content-routing.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\scoring-rubric.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\report-schema.md`

**Interfaces:**
- Consumes: 14-domain JSON from Task 1
- Preserves modes: `audit`、`fix`、`validate`
- Produces semantic ownership for `agent-spec`、`tool-spec`、`harness-spec`

- [ ] **Step 1: Record RED documentation checks**

Run:

```powershell
rg -n "十四|14/14|agent-spec|tool-spec|12/12.*partial" `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec\SKILL.md `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec\references
```

Expected: one or more required terms are missing from the current Skill package.

- [ ] **Step 2: Update the workflow boundary**

Add these exact semantic requirements to `SKILL.md`:

```markdown
- 固定十四个领域，只有 14/14 base 链接和 14/14 AGENTS 映射属于 structured；
  旧 12/12 结构属于 partial。
- `harness-spec` 只定义总体能力、评分、治理门禁和跨域编排；进入 Agent 或 Tool
  子项后分别读取 `agent-spec` 或 `tool-spec`。
- 使用普通工具不自动加载 `tool-spec`，调用普通 Subagent 不自动加载
  `agent-spec`；只有新增、修改、配置、审查或治理相应能力时才读取。
- `agent-spec` 管理 Agent/Subagent 的角色、模型、权限、上下文、交接和生命周期。
- `tool-spec` 管理 Skill、MCP、LSP、CLI、浏览器、Serena 和代码智能工具的来源、
  版本、权限、健康检查、降级和清理。
```

Keep the first-load maximum of two domains and shared/project/link transaction
separation unchanged.

- [ ] **Step 3: Update content routing**

Add the following destinations to `content-routing.md`:

| Content | Destination |
|---|---|
| Agent/Subagent role、model、reasoning、sandbox、handoff、lifecycle | `agent-spec` |
| Skill/MCP/LSP/CLI/Serena source、version、permission、health、fallback | `tool-spec` |
| Capability model、eight-dimension score、audit/approve/apply/validate | `harness-spec` |

State explicitly that Harness may score evidence from every domain but does not
replace the domain's implementation rules.

- [ ] **Step 4: Update scoring and report counts**

In `scoring-rubric.md`, define:

```text
structured = 14/14 linked_base and 14/14 mapping_coverage
partial = a present .spec layout that does not satisfy the complete fourteen-domain chain
```

In `report-schema.md`, require the expected count to be reported as `14`, require
12-domain repositories to be identified as migration candidates, and preserve
sparse project semantics.

- [ ] **Step 5: Run semantic checks, tests and validator**

Run:

```powershell
rg -n "十四|14/14|agent-spec|tool-spec|12/12.*partial" `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec\SKILL.md `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec\references
python -m unittest discover `
  -s C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests `
  -p test_audit_agents.py -v
$env:PYTHONUTF8 = "1"
uv run python `
  C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec
```

Expected: every `rg` category matches, 75 tests PASS, validator succeeds.

- [ ] **Step 6: Commit the semantic contract**

```powershell
git -C C:\Users\wuchaoli add -- .agents/skills/agents-md-spec
git -C C:\Users\wuchaoli diff --cached --check
git -C C:\Users\wuchaoli commit -m "规范：扩展十四域审查与路由"
```

### Task 3：迁移十四个共享规范

**Files:**
- Create: `C:\Users\wuchaoli\.agents\specs\agent-spec.md`
- Create: `C:\Users\wuchaoli\.agents\specs\tool-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\harness-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\python-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\testing-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\external-services-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\security-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\git-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\pull-request-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\ci-cd-spec.md`
- Modify: `C:\Users\wuchaoli\.agents\specs\architecture-spec.md`

**Interfaces:**
- Consumes: Task 2 semantic ownership
- Produces: canonical 14 shared bases under `C:\Users\wuchaoli\.agents\specs`

- [ ] **Step 1: Start one shared-write transaction**

Run:

```powershell
$sharedDomains = @(
  "python", "testing", "external-services", "security", "documentation",
  "git", "pull-request", "ci-cd", "debug", "observability", "architecture",
  "agent", "tool", "harness"
)
$sharedBackupArgs = @(
  "C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py",
  "backup", "--root", "C:\Users\wuchaoli"
)
foreach ($domainName in $sharedDomains) {
  $sharedBackupArgs += @("--path", ".agents/specs/$domainName-spec.md")
}
$sharedManifest = (& python @sharedBackupArgs).Trim()
Test-Path -LiteralPath $sharedManifest
```

Expected: one manifest exists and contains exactly fourteen shared targets.

- [ ] **Step 2: Create the Agent baseline**

Write `agent-spec.md` with these exact sections and rules:

```markdown
# Agent 规范

## 角色与载体

- 永久 Agent 只用于高频、职责稳定、输出契约明确且确需独立上下文或权限的角色；
  一次性、低频或任务特定工作使用临时 Subagent。
- 每个角色必须明确职责、输入、输出、停止条件、失败升级和不负责范围。
- Agent 不因能调用工具而拥有工具配置权；工具规则以 `tool-spec` 为准。

## 模型、上下文与交接

- 模型和 reasoning effort 按任务判断复杂度选择；机械任务使用满足要求的最小模型，
  架构和最终审查使用具备足够判断能力的模型。
- Subagent 使用最小必要上下文；完整需求通过 task brief，长报告和 diff 通过文件交接，
  不在消息中累积粘贴历史。
- 报告至少包含状态、实际变更、验证证据、提交、关注点和 artifact 路径。

## 权限与独立性

- sandbox、可写路径、外部副作用和秘密访问遵循最小权限；超出授权立即停止。
- 实现者不得充当最终独立审查者；修复完成后由新实例复验。
- 并发 Agent 必须声明文件所有权，不回退其他执行者的修改，不共享冲突目标。

## 生命周期

- Agent 定义变更必须验证语法、权限、触发条件和真实调用结果。
- 失效、重复、权限过大或职责漂移的永久 Agent 应修复、合并或归档。
- 任务完成后停止临时实例并清理只属于该任务的临时 artifact。
```

- [ ] **Step 3: Create the Tool baseline**

Write `tool-spec.md` with:

```markdown
# Tool 规范

## 选择与来源

- 只有已确认能力缺口才引入 Skill、MCP、LSP、CLI、浏览器、Serena 或代码智能工具；
  工具数量不代表成熟度。
- 优先使用已安装、受信、可验证且权限最小的能力；重复能力选择维护成本最低的载体。
- 安装来源、版本和完整性必须可追溯；生产工作流不得解析浮动版本或每次启动下载。

## 配置与权限

- 配置明确区分用户、项目和 worktree 作用域；凭据不得进入参数、日志、报告或 Git。
- 文件、网络、进程和外部系统权限遵循最小授权；敏感资源同时加载
  `security-spec`。
- 项目和 worktree 工具实例必须验证绝对路径、身份、端口和状态，禁止连接错误副本。

## 健康与降级

- 可长期运行或远程连接的工具至少提供 `status` 或等价状态、健康检查和身份信息；
  有生命周期的本地服务还应提供有限的 start、stop 和 doctor 入口。
- 失败必须明确报告；只在有界、可重试条件下重试，并降级到已验证的替代能力。
- 降级结果必须标记证据缺口，不得把部分结果声称为完整验证。

## 生命周期与维护

- 启动、复用、停止和清理只作用于身份完全匹配的实例；不得按进程名批量终止。
- PID、端口租约、临时状态和运行日志保存在本机状态目录，不提交 Git。
- 工具升级后重新验证版本、配置、健康、权限和降级；失效或重复能力应安全移除。
```

- [ ] **Step 4: Rewrite Harness as the umbrella**

Keep these sections in `harness-spec.md`:

```text
定义与闭环
审查范围
八维评分与 L0-L5 成熟度
证据、发现和封顶
跨域增量路由
```

Remove Agent model/sandbox/handoff details and Tool source/version/health/lifecycle
details. Add:

```markdown
- Harness 可以跨领域取证、审查和评分，但具体实施规则以下层领域规范为唯一事实源。
- Agent 子项读取 `agent-spec`，Tool 子项读取 `tool-spec`；`full` 也按维度增量读取，
  不预加载全部十四个规范。
```

Preserve the existing eight weights `15/15/10/15/15/15/10/5` and L0–L5
thresholds exactly.

- [ ] **Step 5: Remove duplicated domain authority**

Apply this ownership table:

| Rule | Keep in | Remove detailed duplicates from |
|---|---|---|
| Composition Root、dependency direction、cross-component contract | `architecture-spec` | `external-services-spec` |
| Python Protocol/ABC、`__init__`、`__all__`、docstring | `python-spec` | `architecture-spec` |
| timeout、retry、SDK error conversion、client lifecycle | `external-services-spec` | other domains |
| default network-free tests and real-test marker | `testing-spec` | `ci-cd-spec`、`security-spec` |
| repository branch and merge policy | actual repository config/project spec | shared `git-spec`、`pull-request-spec` |

Replace fixed `dev`、release and merge-strategy rules with:

```markdown
- 分支来源、目标、保护规则和合并策略以当前仓库配置及项目规范为准；共享规范不假设
  存在 `dev`、`main`、release 分支，也不固定 Squash 或 Merge commit。
```

- [ ] **Step 6: Measure and validate the shared transaction**

Run:

```powershell
Get-ChildItem C:\Users\wuchaoli\.agents\specs\*-spec.md |
  Sort-Object Name |
  ForEach-Object {
    $content = Get-Content -LiteralPath $_.FullName -Raw
    [pscustomobject]@{
      Name = $_.Name
      Utf8Bytes = [Text.Encoding]::UTF8.GetByteCount($content)
    }
  }
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  verify --root C:\Users\wuchaoli --manifest $sharedManifest
rg -n "C:\\Users\\|LangchainAgent|sk-[A-Za-z0-9]" `
  C:\Users\wuchaoli\.agents\specs
```

Expected: fourteen files, every file ≤4096 target, manifest `ok: true`; the
final `rg` returns no match, proving no project path or token-shaped credential
entered shared text.

- [ ] **Step 7: Clean up and commit the shared layer**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  cleanup --manifest $sharedManifest
git -C C:\Users\wuchaoli add -- .agents/specs
git -C C:\Users\wuchaoli diff --cached --check
git -C C:\Users\wuchaoli commit -m "规范：拆分 Harness Agent 与 Tool 共享规则"
```

### Task 4：迁移 LangchainAgent 项目规范层

**Files:**
- Modify: `AGENTS.md`
- Modify: `.gitignore`
- Create: `.spec/python-spec.project.md`
- Create: `.spec/testing-spec.project.md`
- Create: `.spec/external-services-spec.project.md`
- Create: `.spec/git-spec.project.md`
- Create: `.spec/ci-cd-spec.project.md`
- Create: `.spec/observability-spec.project.md`
- Create: `.spec/architecture-spec.project.md`
- Create: `.spec/tool-spec.project.md`
- Create: `.spec/harness-spec.project.md`
- Create locally and ignore: `.spec/*-spec.md` fourteen symbolic links

**Interfaces:**
- Consumes: fourteen shared bases from Task 3
- Produces: 14/14 linked bases、14/14 mappings、9/9 tracked project overrides

- [ ] **Step 1: Start one project transaction**

```powershell
$projectManifest = (& python `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  backup --root . --path AGENTS.md --path .gitignore --path .spec).Trim()
Test-Path -LiteralPath $projectManifest
```

Expected: one manifest covers the existing AGENTS、gitignore and missing/current
`.spec` tree.

- [ ] **Step 2: Initialize exactly nine project overrides**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  init-specs --root . `
  --domain python `
  --domain testing `
  --domain external-services `
  --domain git `
  --domain ci-cd `
  --domain observability `
  --domain architecture `
  --domain tool `
  --domain harness
```

Expected: exactly nine `*.project.md` regular files; no
`agent-spec.project.md`、security、documentation、pull-request or debug override.

- [ ] **Step 3: Populate only LangchainAgent differences**

Use these exact ownership boundaries:

| Project file | Required project facts |
|---|---|
| `python` | Python 3.11、`src/agent`、uv、Ruff、current type gate and planned Pyright strict |
| `testing` | `tests/unit_tests`、`tests/integration_tests`、Fake/HTTP Mock、`real_integration` migration |
| `external-services` | Qwen/DashScope、RAGFlow、LangSmith optional、production composition root |
| `git` | `dev` target、feature worktree、current release facts only |
| `ci-cd` | two current workflows、current gates、CD `N/A` |
| `observability` | Graph/node/tool/model/RAGFlow signals、LangSmith optional、database `N/A` |
| `architecture` | `src/agent` modules、dependency direction、stable exports |
| `tool` | Serena `9130–9139`、main `9130`、worktree lease、status/doctor/fallback |
| `harness` | repository commands、closure evidence、current N/A capabilities and maturity evidence |

Every file must contain real differences only, no copied shared paragraphs, and
must remain ≤2048 target bytes.

- [ ] **Step 4: Create all fourteen shared links**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  link-specs --root . --specs-home C:\Users\wuchaoli\.agents\specs
```

Expected: fourteen symbolic links, each resolving to the matching canonical
shared file.

- [ ] **Step 5: Add fourteen exact ignore entries**

Add only:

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
.spec/agent-spec.md
.spec/tool-spec.md
.spec/harness-spec.md
```

Do not ignore `*.project.md`.

- [ ] **Step 6: Rewrite AGENTS as the fourteen-domain router**

The project AGENTS must contain:

```markdown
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
- 设计与实施背景见 `docs/superpowers/specs/` 和 `docs/superpowers/plans/`；
  历史设计不能替代当前代码和测试。
```

- [ ] **Step 7: Stage project files and validate the structure**

```powershell
git add -- AGENTS.md .gitignore .spec/*.project.md
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  check-links --root . --specs-home C:\Users\wuchaoli\.agents\specs
Test-Path .spec\agent-spec.project.md
git check-ignore -v .spec\agent-spec.md
git check-ignore .spec\tool-spec.project.md
```

Expected:

- `linked_base = 14/14`
- `mapping_coverage = 14/14`
- `tracked_project = 9/9`
- `governance_profile = structured`
- `agent-spec.project.md = False`
- base link is ignored
- project file is not ignored

- [ ] **Step 8: Verify、clean up and commit the project transaction**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  verify --root . --manifest $projectManifest
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  cleanup --manifest $projectManifest
git diff --cached --check
git commit -m "规范：迁移十四域项目路由"
```

### Task 5：同步活跃路线图

**Files:**
- Modify: `docs/superpowers/plans/2026-07-23-project-spec-governance.md`
- Modify: `docs/superpowers/plans/2026-07-23-spec-layer-migration.md`
- Modify: `docs/superpowers/plans/2026-07-23-agents-md-spec-governance-engine.md`

**Interfaces:**
- Consumes: completed 14-domain migration
- Produces: active documentation that routes future execution to the new design and plan

- [ ] **Step 1: Add supersession notices**

At the top of the two old subplans, after the title, add:

```markdown
> **Status:** 十二域相关步骤已由
> `docs/superpowers/plans/2026-07-24-harness-agent-tool-governance.md`
> 取代；历史任务和验证证据保留，不再按本文件的十二域常量执行。
```

- [ ] **Step 2: Update the active roadmap**

In `2026-07-23-project-spec-governance.md`:

- replace fixed twelve-domain acceptance with fourteen-domain acceptance;
- list `agent-spec`、`tool-spec`、`harness-spec` boundaries;
- change shared links from 12/12 to 14/14;
- change LangchainAgent project overrides to nine sparse files;
- link the confirmed design
  `../specs/2026-07-24-harness-agent-tool-governance-design.md`;
- link this implementation plan as the Phase 1/2 correction plan;
- preserve Phase 3 Harness/Serena and Phase 4 quality-migration dependencies.

- [ ] **Step 3: Check for active contradictory counts**

Run:

```powershell
rg -n "固定十二|十二个共享|12/12|最后一个为.*harness" `
  docs/superpowers/plans/2026-07-23-project-spec-governance.md `
  docs/superpowers/plans/2026-07-23-spec-layer-migration.md `
  docs/superpowers/plans/2026-07-23-agents-md-spec-governance-engine.md
```

Expected: old subplans contain only the supersession notice or clearly labeled
historical text; active roadmap requirements use fourteen domains.

- [ ] **Step 4: Commit route documentation**

```powershell
git add -- docs/superpowers/plans
git diff --cached --check
git commit -m "文档：同步十四域治理路线图"
```

### Task 6：端到端复验与影响报告

**Files:**
- Verify only: user-level Skill、shared Specs、LangchainAgent `AGENTS.md` and `.spec/`

**Interfaces:**
- Consumes: Tasks 1–5
- Produces: final deterministic evidence and migration impact list

- [ ] **Step 1: Run the Skill suite and validator**

```powershell
python -m unittest discover `
  -s C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests `
  -p test_audit_agents.py -v
$env:PYTHONUTF8 = "1"
uv run python `
  C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py `
  C:\Users\wuchaoli\.agents\skills\agents-md-spec
```

Expected: 75 tests PASS and `Skill is valid!`.

- [ ] **Step 2: Verify fourteen-domain structure and budgets**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
  check-links --root . --specs-home C:\Users\wuchaoli\.agents\specs
```

Expected: 14/14 valid bases、14/14 mappings、9/9 tracked project files、structured;
all base and project budgets `ok`.

- [ ] **Step 3: Exercise five loading scenarios**

Record selected domains and UTF-8 bytes for:

```text
Python edit: python
External-service debugging initial: debug + external-services
Agent design initial: agent; add architecture only for interface work
Tool configuration initial: tool; add security only for sensitive permissions
Harness full initial: harness; add one scored domain at a time
```

Expected: each ordinary initial load uses at most two domains and stays below
24 KiB; Harness full does not preload all fourteen files.

- [ ] **Step 4: Report migration impact without modifying repositories**

Run:

```powershell
$impactRoots = Get-ChildItem C:\Users\wuchaoli\Desktop\codespace -Directory |
  Where-Object {
    Test-Path -LiteralPath (Join-Path $_.FullName ".git")
  } |
  Select-Object -ExpandProperty FullName
$impactCommand = @(
  "C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py",
  "impact", "--domain", "python"
)
foreach ($repositoryRoot in $impactRoots) {
  $impactCommand += @("--root", $repositoryRoot)
}
$linkedRepositories = (
  python @impactCommand | ConvertFrom-Json
).repositories
$migrationCandidates = foreach ($repositoryRoot in $linkedRepositories) {
  $report = python `
    C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py `
    check-links --root $repositoryRoot `
    --specs-home C:\Users\wuchaoli\.agents\specs |
    ConvertFrom-Json
  if (
    $report.linked_base.expected -eq 14 -and
    (
      $report.linked_base.valid -lt 14 -or
      $report.mapping_coverage.mapped -lt 14
    )
  ) {
    [pscustomobject]@{
      Repository = $repositoryRoot
      Profile = $report.governance_profile
      Linked = "$($report.linked_base.valid)/14"
      Mapped = "$($report.mapping_coverage.mapped)/14"
    }
  }
}
$migrationCandidates | Format-Table -AutoSize
```

Expected: `impact --domain python` first finds repositories already consuming the
shared system; per-repository `check-links` then reports old twelve-domain
repositories as `partial` migration candidates. No file is modified.

- [ ] **Step 5: Re-run the current project quality baseline**

```powershell
uv run pytest -q
uv run ruff check src tests
uv run mypy src
```

Expected: 19 tests PASS, Ruff passes, mypy reports no issues until the later
Pyright migration plan replaces it.

- [ ] **Step 6: Check delivery boundaries**

```powershell
git diff --check
git status --short
git -C C:\Users\wuchaoli status --short -- `
  .agents/skills/agents-md-spec `
  .agents/specs `
  .codex/AGENTS.md
```

Expected:

- no uncommitted authorized change;
- no successful transaction backup remains;
- the preserved failed backup `20260724-124819` is explicitly reported;
- no credential、PID、runtime log or shared-link body is committed;
- Phase 3 Harness/Serena remains the next dependency, followed by Phase 4
  LangchainAgent quality migration.
