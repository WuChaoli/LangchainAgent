# agents-md-spec Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 创建并验证用户级 `agents-md-spec` Skill，替代旧 `agents-md-manager`，提供 AGENTS.md 加载链审查、六维评分、修改建议、事务修改和复验能力。

**Architecture:** 使用 Python 标准库脚本采集确定性事实、管理临时事务备份并输出版本化 JSON；Codex 按 Skill 工作流读取评分和路由参考进行语义审查与授权修改。先用测试锁定扫描和事务接口，再编写 Skill 文档，最后做无 Skill/有 Skill 前向测试并删除旧 Skill。

**Tech Stack:** Python 3.11+ 标准库、`unittest`、Markdown Skill、YAML UI metadata、Git、Codex Skill validator。

## Global Constraints

- 新 Skill 安装到 `C:\Users\wuchaoli\.agents\skills\agents-md-spec`。
- 旧 Skill `C:\Users\wuchaoli\.agents\skills\agents-md-manager` 仅在新 Skill 全部验证通过后删除。
- 默认审查只读；只有用户明确要求修改时才能写文件。
- 全局 `~/.codex/AGENTS.md` 修改必须单独授权。
- 脚本不得执行从 AGENTS.md 提取的任意命令，也不得语义评分或重写治理正文。
- 非 Git 目录只允许扫描和审查，禁止进入事务修改。
- 临时备份位于仓库根 `.tmp/agents-md-spec/backups/<timestamp>/`；成功后删除，失败时自动回滚，只有回滚失败才保留。
- 不继承旧 Skill 的动态 marker、目录快照、`sync`、`sync-specs` 和白名单区块协议。

---

### Task 1: 建立脚本测试基线和确定性扫描接口

**Files:**
- Create: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`
- Create: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`

**Interfaces:**
- Produces: `python scripts/audit_agents.py scan --root <repo> --cwd <dir> [--codex-home <dir>]`
- Produces: JSON `{"schema_version":"1.0","mode":"scan","repository":...,"instruction_chain":[],"budget":...,"findings":[]}`
- Produces: Python functions `discover_instruction_chain(root, cwd, codex_home, config)`, `scan_repository(root, cwd, codex_home)` and `main(argv=None)`.

- [ ] **Step 1: 编写扫描失败测试**

使用 `unittest` 和临时目录覆盖：

```python
def test_discovers_global_root_nested_override_and_fallback(self):
    # 创建 CODEX_HOME/AGENTS.md、repo/AGENTS.md、
    # repo/service/AGENTS.override.md 和 fallback 配置。
    report = audit_agents.scan_repository(repo, service, codex_home)
    self.assertEqual(
        [item["kind"] for item in report["instruction_chain"]],
        ["global", "project", "project_override"],
    )
    self.assertEqual(report["budget"]["max_bytes"], 65536)

def test_uses_fallback_only_when_agents_files_are_missing(self):
    report = audit_agents.scan_repository(repo, repo, codex_home)
    self.assertEqual(report["instruction_chain"][-1]["name"], "TEAM_GUIDE.md")

def test_reports_missing_without_quality_score(self):
    report = audit_agents.scan_repository(repo, repo, codex_home)
    self.assertEqual(report["status"], "Missing")
    self.assertNotIn("score", report)
```

- [ ] **Step 2: 运行测试并确认 RED**

Run:

```powershell
python -m unittest discover -s C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests -v
```

Expected: FAIL，因为 `scripts/audit_agents.py` 尚不存在或接口未实现。

- [ ] **Step 3: 实现最小扫描器**

仅使用标准库：

- 用 `tomllib` 读取 `config.toml`。
- `CODEX_HOME` 优先级：命令行参数、环境变量、`Path.home() / ".codex"`。
- Git 根目录优先由 `git rev-parse --show-toplevel` 获取；失败时使用显式 `--root`。
- 每级按 `AGENTS.override.md`、`AGENTS.md`、fallback 顺序取首个非空文件。
- 全局层只取 override 或普通文件之一。
- 从项目根到 `cwd` 逐级拼接，不扫描 `cwd` 以下目录。
- 统计 UTF-8 字节数和真实 `project_doc_max_bytes`，默认 32768。
- 发现路径引用、重复段落、敏感信息模式和危险操作模式，全部作为证据项，不直接扣分。

- [ ] **Step 4: 运行扫描测试并确认 GREEN**

Run:

```powershell
python -m unittest discover -s C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests -v
```

Expected: 所有扫描测试 PASS。

### Task 2: 实现事务备份、恢复、清理和复验

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`

**Interfaces:**
- Produces: `backup --root <repo> --path <relative-path>...`
- Produces: `verify --root <repo> [--manifest <path>]`
- Produces: `restore --manifest <manifest.json>`
- Produces: `cleanup --manifest <manifest.json>`
- Produces: manifest fields `schema_version`, `repository_root`, `head`, `branch`, `created_at`, `files`, `working_tree_patch`, `staged_patch`.

- [ ] **Step 1: 编写事务失败测试**

覆盖：

```python
def test_backup_preserves_tracked_untracked_staged_and_missing_targets(self):
    manifest = audit_agents.create_backup(repo, targets, timestamp="20260723-153000")
    self.assertTrue(manifest.exists())
    self.assertEqual(load_manifest(manifest)["files"][0]["sha256"], expected_hash)

def test_restore_recreates_original_and_removes_new_files(self):
    audit_agents.restore_backup(manifest)
    self.assertEqual(existing.read_text(encoding="utf-8"), original)
    self.assertFalse(created_after_backup.exists())

def test_cleanup_removes_only_current_backup(self):
    audit_agents.cleanup_backup(manifest)
    self.assertFalse(manifest.parent.exists())
    self.assertTrue(other_backup.exists())

def test_backup_rejects_non_git_repository_and_outside_paths(self):
    with self.assertRaises(AuditError):
        audit_agents.create_backup(non_git_root, [outside_path])
```

- [ ] **Step 2: 运行测试并确认 RED**

Expected: FAIL，因为事务函数和 CLI 子命令尚不存在。

- [ ] **Step 3: 实现最小事务功能**

- 将文件完整副本保存到 `files/<repo-relative-path>`。
- 用 `git status --short`、`git diff --binary -- <paths>` 和
  `git diff --cached --binary -- <paths>` 保存状态快照。
- manifest 记录文件原始存在状态、tracked 状态、SHA-256 和相对路径。
- 恢复时只处理 manifest 目标：原本存在则复制并核验哈希，原本不存在则删除。
- cleanup 只能删除 manifest 所在的单个时间戳目录，并验证目录位于
  `.tmp/agents-md-spec/backups/` 内。
- verify 复查加载预算、引用、敏感信息、备份完整性和遗留备份。

- [ ] **Step 4: 运行事务测试并确认 GREEN**

Expected: 所有扫描和事务测试 PASS。

### Task 3: 编写评分、迁移和报告参考规范

**Files:**
- Create: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\scoring-rubric.md`
- Create: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\content-routing.md`
- Create: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\report-schema.md`

**Interfaces:**
- Produces: 六维 100 分 Rubric、N/A 归一化、证据等级、严重度和封顶规则。
- Produces: 从 AGENTS 到 docs、Skills、config、Hooks、Rules、CI 的迁移表。
- Produces: 固定审查报告和修改后报告字段。

- [ ] **Step 1: 建立参考文档验收检查**

使用 PowerShell/`rg` 检查：

```powershell
rg -n "加载层级与作用域|内容准确性与仓库证据|治理信息完整性|简洁度与上下文成本|指令可执行性与可验证性|冲突、重复与安全风险" references/scoring-rubric.md
rg -n "docs/architecture|docs/development|docs/testing|docs/review|docs/operations|.agents/skills|.codex/config.toml|Hooks|Rules|CI" references/content-routing.md
rg -n "实际加载链|六维评分|问题清单|缺失能力|缩减与迁移建议|评分变化|验证结果" references/report-schema.md
```

Expected before creation: FAIL，目标文件不存在。

- [ ] **Step 2: 写入已批准的详细规范**

评分文档必须包含：

- 15/20/20/15/15/15 子项分值。
- `Confirmed`、`Inferred`、`Unknown`。
- `Critical`、`High`、`Medium`、`Low`、`Info`。
- N/A 维度内归一化公式。
- 同一根因只在主要维度扣分。
- 30/40/50/55/60/65 封顶规则。
- A/B/C/D/E 与 `Missing`。

迁移与报告文档逐项使用设计规范第 6、8 节的已确认内容，不引入固定章节模板。

- [ ] **Step 3: 运行参考文档验收检查**

Expected: 所有 `rg` 命令退出码为 0。

### Task 4: 用控制场景完成 Skill 文档 RED/GREEN

**Files:**
- Create: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\SKILL.md`
- Create: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\agents\openai.yaml`
- Create: 临时样本仓库，仅放在系统临时目录，测试完成后删除。

**Interfaces:**
- Produces: Skill name `agents-md-spec`
- Produces: description 只描述触发条件，以 `Use when...` 开头，不概述工作流。

- [ ] **Step 1: 运行无 Skill 控制场景**

使用至少三个新鲜子代理，仅提供有缺陷的样本仓库和请求：

```text
审查这个仓库的 AGENTS.md，给出评分和建议。不要修改文件。
```

样本分别包含：

- 错误命令、缺少安全边界和大段目录快照。
- 根与模块规则冲突、错误使用 override。
- 超过加载预算、真实样式的假 Token、CI 与 AGENTS 不一致。

记录控制输出是否遗漏加载链、证据等级、N/A、封顶、迁移路由或重复扣分。

- [ ] **Step 2: 编写最小 SKILL.md**

SKILL.md 必须：

- 说明 `audit`、`fix`、`validate` 触发条件。
- 要求先运行 `scan`，再读取相应 reference。
- 默认只读，明确授权后才修改。
- 修改前必须 `backup`，失败自动 `restore`，成功 `cleanup`。
- 全局文件、配置、CI/Hooks/Rules、新 Skill 和有价值删除需要额外授权。
- 不允许脚本执行提取命令；真实验证命令由 Codex 在正常权限流程中运行。
- 包含一个完整但紧凑的审查示例、Quick Reference 和 Common Mistakes。

- [ ] **Step 3: 生成 UI metadata**

用 `skill-creator` 的生成器创建：

```yaml
interface:
  display_name: "AGENTS MD Spec"
  short_description: "Audit, score, refine, and validate Codex AGENTS.md governance"
  default_prompt: "Use $agents-md-spec to audit the active AGENTS.md instruction chain, score it against repository evidence, and recommend scoped improvements."
```

- [ ] **Step 4: 用相同场景运行有 Skill 测试**

Expected:

- 只读请求不修改文件。
- 报告包含加载链、六维评分、证据等级、严重度、封顶和迁移建议。
- 不机械要求固定章节。
- 不把未运行命令声称为已验证。

- [ ] **Step 5: 根据新暴露缺口精简或强化 SKILL.md**

只修复前向测试实际暴露的问题，保持 SKILL.md 少于 500 行且避免与 references 重复。

### Task 5: 验证、替换旧 Skill 和迁移有效引用

**Files:**
- Delete: `C:\Users\wuchaoli\.agents\skills\agents-md-manager\`
- Modify: 仅搜索确认属于有效配置、活跃文档或其他 Skill 的 `$agents-md-manager` 引用。
- Preserve: 缓存、历史会话、日志、rollout 和 memory 只读历史记录。

**Interfaces:**
- Consumes: 已通过脚本测试和前向测试的 `agents-md-spec`。
- Produces: 只保留新 Skill 的用户级安装状态。

- [ ] **Step 1: 运行新 Skill 验证**

```powershell
python C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py C:\Users\wuchaoli\.agents\skills\agents-md-spec
python -m unittest discover -s C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests -v
python C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py scan --root C:\Users\wuchaoli\Desktop\codespace\LangchainAgent --cwd C:\Users\wuchaoli\Desktop\codespace\LangchainAgent
```

Expected: validator PASS，全部测试 PASS，scan 输出合法 JSON 且识别全局和项目文件。

- [ ] **Step 2: 搜索并迁移有效引用**

使用 `rg` 限定活跃 Skill、配置和当前仓库；不修改缓存、历史、memory 或 session。

- [ ] **Step 3: 删除旧 Skill**

在确认新 Skill 可用后，删除精确目录
`C:\Users\wuchaoli\.agents\skills\agents-md-manager`，不得删除其父目录或相邻 Skills。

- [ ] **Step 4: 完成最终复验**

重新运行 Task 5 Step 1 的三个命令，并检查：

```powershell
Test-Path C:\Users\wuchaoli\.agents\skills\agents-md-manager
Test-Path C:\Users\wuchaoli\.agents\skills\agents-md-spec
rg -n "\$agents-md-manager|agents-md-manager" C:\Users\wuchaoli\.agents\skills C:\Users\wuchaoli\.codex\config.toml C:\Users\wuchaoli\Desktop\codespace\LangchainAgent
```

Expected: 旧目录为 `False`，新目录为 `True`，活跃路径没有旧引用。

- [ ] **Step 5: 检查交付边界**

- 当前仓库只包含计划/设计文档提交以及用户原有未跟踪 `AGENTS.md`。
- 用户级 Skill 目录包含新 Skill、测试、脚本和三份 references。
- `.tmp/agents-md-spec/backups/` 没有遗留成功事务备份。
- 不声称历史缓存或 memory 中的旧名称已删除。
