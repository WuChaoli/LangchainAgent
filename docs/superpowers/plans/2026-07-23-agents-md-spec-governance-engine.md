# agents-md-spec Governance Engine Implementation Plan

> **Status:** 十二域相关步骤已由
> `docs/superpowers/plans/2026-07-24-harness-agent-tool-governance.md`
> 取代；历史任务和验证证据保留，不再按本文件的十二域常量执行。
>
> 下文全部十二域目标、计数和命令仅作为历史记录，不可继续执行。

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** 将 `agents-md-spec` 扩展为支持十二个共享领域、稀疏项目覆盖、上下文预算和安全事务的确定性治理引擎。

**Architecture:** `audit_agents.py` 只发现文件、验证链接、计算字节和管理事务；Skill 负责语义判断和报告。完整 base 链接与映射决定 structured 状态，project 文件是可选覆盖，只检查实际存在文件。

**Tech Stack:** Python 3.11 standard library、`unittest`、Git、PowerShell、Codex Skill validator。

## Global Constraints

- `SPEC_DOMAINS` 固定包含十二个领域，最后一个为 `harness`。
- structured 要求 12/12 base 链接和 12/12 AGENTS 映射。
- project 文件不计 expected，只报告 `<tracked>/<present>`。
- `init-specs` 无 `--domain` 时只创建 `.spec/`；指定领域时才创建 project 文件。
- 共享写入与项目写入使用独立事务。
- 脚本不执行从 Markdown 中读取的命令，不做语义评分。

---

### Task 1：扩展领域发现与稀疏 project 语义

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`

**Interfaces:**
- Produces: `SPEC_DOMAINS: tuple[str, ...]`
- Produces: `scan_specs(root: Path, specs_home: Path) -> dict[str, Any]`
- Produces JSON: `linked_base`, `tracked_project`, `mapping_coverage`, `pairs`

- [ ] **Step 1: Write failing sparse-override tests**

```python
def test_structured_profile_allows_missing_project_overrides(self) -> None:
    report = audit_agents.scan_specs(self.repo, self.specs_home)
    self.assertEqual(report["linked_base"], {"valid": 12, "expected": 12})
    self.assertEqual(report["tracked_project"], {"tracked": 0, "present": 0})
    self.assertEqual(report["mapping_coverage"], {"mapped": 12, "expected": 12})
    self.assertEqual(report["governance_profile"], "structured")


def test_present_untracked_project_override_is_partial(self) -> None:
    project = self.repo / ".spec" / "python-spec.project.md"
    project.write_text("# Python 项目规范\n", encoding="utf-8")
    report = audit_agents.scan_specs(self.repo, self.specs_home)
    self.assertEqual(report["tracked_project"], {"tracked": 0, "present": 1})
    self.assertEqual(report["governance_profile"], "partial")
```

- [ ] **Step 2: Run tests and confirm failure**

Run:

```powershell
python -m unittest C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py -v
```

Expected: FAIL because `harness` and sparse project semantics are absent.

- [ ] **Step 3: Implement the twelve-domain scan**

Use this exact domain order:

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
    "harness",
)
```

For each pair return base existence, symlink target, project existence, project Git state and literal AGENTS references. Do not follow an arbitrary symlink before confirming its resolved target equals `specs_home / f"{domain}-spec.md"`.

- [ ] **Step 4: Run focused and full tests**

Run the unittest command from Step 2.

Expected: all tests PASS.

- [ ] **Step 5: Commit**

```powershell
git -C C:\Users\wuchaoli add -- .agents/skills/agents-md-spec
git -C C:\Users\wuchaoli commit -m "feat: 支持稀疏项目规范扫描"
```

### Task 2：实现稀疏初始化与链接维护

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`

**Interfaces:**
- Produces: `initialize_project_specs(root: Path, domains: tuple[str, ...]) -> list[Path]`
- Produces: `create_spec_links(root: Path, specs_home: Path, domains: tuple[str, ...]) -> list[Path]`
- Produces CLI: `init-specs`, `link-specs`, `check-links`, `repair-links`, `impact`

- [ ] **Step 1: Add failing initialization tests**

```python
def test_init_without_domain_only_creates_directory(self) -> None:
    created = audit_agents.initialize_project_specs(self.repo, ())
    self.assertEqual(created, [self.repo / ".spec"])
    self.assertEqual(list((self.repo / ".spec").glob("*.project.md")), [])


def test_init_only_creates_requested_project_override(self) -> None:
    audit_agents.initialize_project_specs(self.repo, ("python",))
    self.assertTrue((self.repo / ".spec/python-spec.project.md").is_file())
    self.assertFalse((self.repo / ".spec/testing-spec.project.md").exists())
```

- [ ] **Step 2: Run and confirm failure**

Run the full unittest file. Expected: FAIL on current all-domain initialization.

- [ ] **Step 3: Implement commands**

Requirements:

- `init-specs --root <root>` creates only `.spec/`.
- Repeatable `--domain` creates only requested `*.project.md`.
- Reject unknown domains.
- `link-specs` defaults to all twelve bases.
- `check-links` is read-only.
- `repair-links` replaces only missing, broken or wrong-target links.
- Never replace a regular file without explicit failure.
- `impact` reports repositories that link to a shared target and does not modify them.

- [ ] **Step 4: Verify command help and tests**

```powershell
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py --help
python -m unittest C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py -v
```

Expected: commands are listed and all tests PASS.

- [ ] **Step 5: Commit**

```powershell
git -C C:\Users\wuchaoli add -- .agents/skills/agents-md-spec
git -C C:\Users\wuchaoli commit -m "feat: 增加稀疏规范初始化与链接维护"
```

### Task 3：增加上下文预算证据

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`

**Interfaces:**
- Produces per file: `bytes`, `soft_limit`, `hard_limit`, `budget_state`
- Produces aggregate: `spec_context_budget`

- [ ] **Step 1: Add failing budget tests**

```python
def test_spec_budget_reports_soft_and_hard_limits(self) -> None:
    report = audit_agents.scan_specs(self.repo, self.specs_home)
    python_pair = next(item for item in report["pairs"] if item["domain"] == "python")
    self.assertEqual(python_pair["base_budget"]["soft_limit"], 4096)
    self.assertEqual(python_pair["base_budget"]["hard_limit"], 8192)
    self.assertEqual(python_pair["project_budget"]["soft_limit"], 2048)
    self.assertEqual(python_pair["project_budget"]["hard_limit"], 4096)
```

- [ ] **Step 2: Run and confirm failure**

Expected: FAIL because budget fields do not exist.

- [ ] **Step 3: Implement byte calculation**

Calculate UTF-8 byte length without parsing Markdown semantics. Report:

```python
def budget_state(size: int, soft: int, hard: int) -> str:
    if size > hard:
        return "hard_exceeded"
    if size > soft:
        return "soft_exceeded"
    return "ok"
```

Do not claim that task-level 16/24 KiB is consumed unless the caller explicitly supplies selected domains.

- [ ] **Step 4: Run tests**

Expected: all PASS.

- [ ] **Step 5: Commit**

```powershell
git -C C:\Users\wuchaoli add -- .agents/skills/agents-md-spec
git -C C:\Users\wuchaoli commit -m "feat: 增加规范上下文预算检查"
```

### Task 4：扩展 Skill 语义工作流与报告

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\SKILL.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\scoring-rubric.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\report-schema.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\content-routing.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\agents\openai.yaml`

**Interfaces:**
- Consumes Task 1–3 JSON.
- Preserves modes: `audit`, `fix`, `validate`.

- [ ] **Step 1: Update workflow**

Require:

- scan AGENTS and Specs before semantic judgment;
- distinguish legacy, partial and structured;
- allow sparse project overrides;
- enforce first-load maximum of two domains;
- load Git/PR/CI only when entering those phases;
- keep minimal security kernel in AGENTS;
- load detailed Security only for real trust-boundary work;
- treat Harness as low-frequency meta-governance;
- require separate authorization for shared writes.

- [ ] **Step 2: Update fixed six-dimension rubric**

Keep weights `15/20/20/15/15/15`. Extend context-cost checks to:

- AGENTS 6/8 KiB;
- base 4/8 KiB;
- project 2/4 KiB;
- selected task Specs 16/24 KiB;
- no penalty for an absent project override;
- penalty for empty or duplicated project files.

- [ ] **Step 3: Update report schema**

Require:

```text
spec_domains
linked_base
tracked_project
mapping_coverage
budget_state
selected_domains
selected_spec_bytes
```

- [ ] **Step 4: Validate Skill**

Run:

```powershell
python C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py C:\Users\wuchaoli\.agents\skills\agents-md-spec
python -m unittest C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py -v
```

Expected: validator succeeds and all tests PASS.

- [ ] **Step 5: Commit**

```powershell
git -C C:\Users\wuchaoli add -- .agents/skills/agents-md-spec
git -C C:\Users\wuchaoli commit -m "feat: 扩展规范体系审查与评分"
```

### Task 5：端到端治理引擎复验

**Files:**
- Verify only: `C:\Users\wuchaoli\.agents\skills\agents-md-spec`

- [ ] **Step 1: Run all deterministic tests**

Run Task 4 validation commands. Expected: PASS.

- [ ] **Step 2: Exercise fixtures**

Verify:

- legacy: no `.spec/`, no mechanical penalty;
- partial: broken base link, missing mapping or untracked present project;
- structured: 12/12 valid bases, 12/12 mappings, zero or more valid tracked project files.

- [ ] **Step 3: Check diff and secrets**

```powershell
git -C C:\Users\wuchaoli diff --check
git -C C:\Users\wuchaoli status --short
```

Expected: only authorized Skill files changed and no backup remains after success.
