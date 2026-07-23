# Project Spec Governance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a project-local `.spec/` governance system backed by shared user-level specifications, and extend `agents-md-spec` to initialize, audit, repair, score, modify, and validate that system.

**Architecture:** `AGENTS.md` remains the automatically loaded task router. Shared baseline files live in `C:\Users\wuchaoli\.agents\specs`, ignored project-local symbolic links expose them under `.spec/`, and tracked `*.project.md` files hold repository-specific additions or explicit overrides. `audit_agents.py` deterministically manages discovery, links, Git state, and transactions; the Skill performs semantic review with the existing six-dimension model extended to the complete governance system.

**Tech Stack:** Python 3.11 standard library, PowerShell, Git, Markdown, `unittest`, Codex Skill validator.

## Global Constraints

- Keep the project directory name `.spec/` and the shared directory `C:\Users\wuchaoli\.agents\specs`.
- Use the flat pair naming convention `<domain>-spec.md` and `<domain>-spec.project.md`.
- Initial domains are `python`, `testing`, `external-services`, `security`, `documentation`, `git`, and `pull-request`.
- Additional cross-cutting domains are `ci-cd`, `debug`, `observability`, and `architecture`, for eleven domains total.
- Read a matching baseline before its project file; the project rule wins only through an explicit override.
- If a baseline link is unavailable, warn and continue with the project file; do not silently ignore, block the task, or synthesize a baseline.
- Shared baseline writes require separate explicit authorization from ordinary project fixes.
- Project Git must track `AGENTS.md`, `.spec/*-spec.project.md`, and `.gitignore`, but not `.spec/*-spec.md`.
- User-level `C:\Users\wuchaoli\.codex\AGENTS.md` keeps personal language, concurrency, evidence, and tool preferences; programming rules move to shared specs.
- Do not introduce markers, directory snapshots, sync protocols, or a second machine-readable routing manifest.
- All writes must be preceded by a transaction backup; successful work removes the backup, and failed work restores before cleanup.
- Keep existing `scan`, `backup`, `restore`, `cleanup`, and `verify` CLI behavior backward compatible.
- Use official npm Pyright 1.1.411, pinned by `package.json` and `package-lock.json`; do not keep mypy as a second primary gate.
- Pyright starts in `standard`; new or substantively modified production modules enter the monotonic `[tool.pyright].strict` list.
- Real external tests use `@pytest.mark.real_integration` and remain excluded from default pytest.
- External dependencies use production-factory composition, explicit injection, minimal Protocols, and ABC only for shared implementation or lifecycle.
- Commits and PR titles use `<action>: <中文描述>`.
- `main`, `master`, and `dev` accept changes only through tested and reviewed PRs.

---

### Task 1: Add deterministic spec discovery and governance profiling

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`

**Interfaces:**
- Produces: `SPEC_DOMAINS: tuple[str, ...]`
- Produces: `shared_specs_home(explicit: str | Path | None) -> Path`
- Produces: `scan_specs(root: str | Path, specs_home: str | Path | None = None) -> dict[str, Any]`
- Produces JSON fields `governance_profile`, `spec_domains`, `linked_base`, `tracked_project`, `mapping_coverage`, `broken_references`, and `pairs`.

- [ ] **Step 1: Write failing discovery tests**

Add tests that create a temporary Git repository, shared specs directory, project `.spec/`, and one real symbolic link:

```python
def test_scan_specs_reports_structured_pairs_and_git_state(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared-specs"
    specs_home.mkdir()
    shared = specs_home / "python-spec.md"
    shared.write_text("# Python baseline\n", encoding="utf-8")

    project_specs = repo / ".spec"
    project_specs.mkdir()
    os.symlink(shared, project_specs / "python-spec.md")
    project = project_specs / "python-spec.project.md"
    project.write_text("# Python project rules\n", encoding="utf-8")
    self._git(repo, "add", ".spec/python-spec.project.md")

    report = audit_agents.scan_specs(repo, specs_home)

    self.assertEqual(report["governance_profile"], "partial")
    pair = next(item for item in report["pairs"] if item["domain"] == "python")
    self.assertTrue(pair["base"]["is_symlink"])
    self.assertTrue(pair["base"]["target_matches"])
    self.assertTrue(pair["project"]["tracked"])
```

Also add:

```python
def test_scan_specs_distinguishes_legacy_partial_and_structured(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared"
    specs_home.mkdir()
    self.assertEqual(
        audit_agents.scan_specs(repo, specs_home)["governance_profile"],
        "legacy",
    )

    (repo / ".spec").mkdir()
    self.assertEqual(
        audit_agents.scan_specs(repo, specs_home)["governance_profile"],
        "partial",
    )

    agents = repo / "AGENTS.md"
    references: list[str] = []
    for domain in audit_agents.SPEC_DOMAINS:
        shared = specs_home / f"{domain}-spec.md"
        shared.write_text(f"# {domain}\n", encoding="utf-8")
        os.symlink(shared, repo / ".spec" / f"{domain}-spec.md")
        project = repo / ".spec" / f"{domain}-spec.project.md"
        project.write_text(f"# {domain} project\n", encoding="utf-8")
        self._git(repo, "add", str(project.relative_to(repo)))
        references.extend(
            [f".spec/{domain}-spec.md", f".spec/{domain}-spec.project.md"]
        )
    agents.write_text("\n".join(references), encoding="utf-8")
    self.assertEqual(
        audit_agents.scan_specs(repo, specs_home)["governance_profile"],
        "structured",
    )

def test_scan_specs_reports_missing_broken_and_wrong_target_links(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared"
    specs_home.mkdir()
    wrong = self.tmp_path / "wrong.md"
    wrong.write_text("wrong", encoding="utf-8")
    (repo / ".spec").mkdir()
    os.symlink(wrong, repo / ".spec/python-spec.md")

    report = audit_agents.scan_specs(repo, specs_home)
    pair = next(item for item in report["pairs"] if item["domain"] == "python")
    self.assertFalse(pair["base"]["target_matches"])
    self.assertGreater(report["broken_references"], 0)

def test_scan_specs_reports_tracked_baseline_as_problem(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared"
    specs_home.mkdir()
    (repo / ".spec").mkdir()
    baseline = repo / ".spec/python-spec.md"
    baseline.write_text("copied baseline", encoding="utf-8")
    self._git(repo, "add", ".spec/python-spec.md")

    report = audit_agents.scan_specs(repo, specs_home)
    pair = next(item for item in report["pairs"] if item["domain"] == "python")
    self.assertTrue(pair["base"]["tracked"])
    self.assertFalse(pair["base"]["is_symlink"])
```

Use all eleven domains for the `structured` fixture and assert `linked_base == {"valid": 11, "expected": 11}`.

- [ ] **Step 2: Run the tests to verify RED**

Run:

```powershell
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py" -k "scan_specs" -q
```

Expected: FAIL because `scan_specs` and `SPEC_DOMAINS` do not exist.

- [ ] **Step 3: Implement path-safe discovery**

Add:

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
)


def shared_specs_home(explicit: str | Path | None) -> Path:
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    return (Path.home() / ".agents" / "specs").resolve()
```

Implement `scan_specs` without following arbitrary links for target validation. For every domain return:

```python
{
    "domain": domain,
    "base": {
        "path": str(base_path),
        "exists": base_path.exists(),
        "is_symlink": base_path.is_symlink(),
        "link_target": str(link_target) if link_target else None,
        "expected_target": str(expected_target),
        "target_matches": target_matches,
        "tracked": _is_tracked(repo, base_path),
        "ignored": ignored,
    },
    "project": {
        "path": str(project_path),
        "exists": project_path.is_file(),
        "tracked": _is_tracked(repo, project_path),
    },
}
```

Classify:

- `legacy`: `.spec/` does not exist and AGENTS has no `.spec/` reference.
- `structured`: all eleven pairs are valid and all eleven mappings are present.
- `partial`: any `.spec/` content or mapping exists without a complete valid system.

Mapping detection is deterministic evidence only: find literal `.spec/<domain>-spec.md` and `.spec/<domain>-spec.project.md` references in the effective project AGENTS file. Do not semantically infer task labels.

- [ ] **Step 4: Run focused and existing tests**

Run:

```powershell
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py" -k "scan_specs" -q
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py" -q
```

Expected: all focused tests pass; all existing transaction and loading-chain tests remain green.

- [ ] **Step 5: Commit the discovery implementation**

```powershell
git -C "C:\Users\wuchaoli" status --short -- ".agents/skills/agents-md-spec"
git -C "C:\Users\wuchaoli" add -- ".agents/skills/agents-md-spec/scripts/audit_agents.py" ".agents/skills/agents-md-spec/tests/test_audit_agents.py"
git -C "C:\Users\wuchaoli" diff --cached --check
git -C "C:\Users\wuchaoli" commit -m "feat: 增加项目规范治理扫描"
```

The Skill is owned by the Git repository rooted at `C:\Users\wuchaoli`; do not
stage any other home-directory changes.

---

### Task 2: Add initialization, link checking, repair, and impact commands

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`

**Interfaces:**
- Consumes: `SPEC_DOMAINS`, `shared_specs_home`, `scan_specs`
- Produces: `initialize_project_specs(root: Path, domains: tuple[str, ...]) -> list[Path]`
- Produces: `create_spec_links(root: Path, specs_home: Path, domains: tuple[str, ...]) -> list[Path]`
- Produces: `repair_spec_links(root: Path, specs_home: Path, domains: tuple[str, ...]) -> dict[str, Any]`
- Produces: `find_spec_consumers(search_root: Path, specs_home: Path) -> dict[str, list[str]]`
- Produces CLI commands `scan-specs`, `init-specs`, `link-specs`, `check-links`, `repair-links`, and `impact`.

- [ ] **Step 1: Write failing command and link tests**

Cover these behaviors:

```python
def test_initialize_project_specs_creates_only_project_files(self) -> None:
    repo = self._init_git_repo()
    created = audit_agents.initialize_project_specs(repo, ("python", "testing"))
    self.assertEqual(len(created), 2)
    self.assertTrue((repo / ".spec/python-spec.project.md").is_file())
    self.assertTrue((repo / ".spec/testing-spec.project.md").is_file())
    self.assertFalse((repo / ".spec/python-spec.md").exists())


def test_create_spec_links_refuses_missing_shared_baseline(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared"
    specs_home.mkdir()
    with self.assertRaisesRegex(audit_agents.AuditError, "missing shared baseline"):
        audit_agents.create_spec_links(repo, specs_home, ("python",))


def test_repair_spec_links_replaces_only_wrong_symlinks(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared"
    specs_home.mkdir()
    expected = specs_home / "python-spec.md"
    expected.write_text("baseline", encoding="utf-8")
    wrong = self.tmp_path / "wrong.md"
    wrong.write_text("wrong", encoding="utf-8")
    (repo / ".spec").mkdir()
    link = repo / ".spec/python-spec.md"
    os.symlink(wrong, link)

    report = audit_agents.repair_spec_links(
        repo, specs_home, ("python",)
    )
    self.assertEqual(link.resolve(), expected.resolve())
    self.assertEqual(report["repaired"], [str(link)])


def test_link_commands_never_replace_regular_project_files(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared"
    specs_home.mkdir()
    (specs_home / "python-spec.md").write_text("shared", encoding="utf-8")
    (repo / ".spec").mkdir()
    regular = repo / ".spec/python-spec.md"
    regular.write_text("project copy", encoding="utf-8")

    with self.assertRaisesRegex(audit_agents.AuditError, "regular file"):
        audit_agents.create_spec_links(repo, specs_home, ("python",))
    self.assertEqual(regular.read_text(encoding="utf-8"), "project copy")


def test_find_spec_consumers_lists_symlinks_targeting_shared_files(self) -> None:
    search_root = self.tmp_path / "codespace"
    project = search_root / "project"
    specs_home = self.tmp_path / "shared"
    (project / ".spec").mkdir(parents=True)
    specs_home.mkdir()
    shared = specs_home / "python-spec.md"
    shared.write_text("shared", encoding="utf-8")
    link = project / ".spec/python-spec.md"
    os.symlink(shared, link)

    impact = audit_agents.find_spec_consumers(search_root, specs_home)
    self.assertEqual(impact[str(shared.resolve())], [str(link)])
```

Patch `os.symlink` in one test to raise `OSError(1314, "required privilege")` and assert the error identifies the failed link and does not create a copied file.

- [ ] **Step 2: Run the tests to verify RED**

```powershell
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py" -k "initialize_project_specs or spec_links or spec_consumers" -q
```

Expected: FAIL with missing functions.

- [ ] **Step 3: Implement minimal safe operations**

Use `Path.symlink_to(expected_target)` for file links. Before replacing anything:

```python
if link_path.exists() and not link_path.is_symlink():
    raise AuditError(f"refusing to replace regular file: {link_path}")
```

`initialize_project_specs` creates empty-but-valid Markdown baselines:

```markdown
# <Title> 项目规范

本文件只记录当前项目对通用规范的补充或显式覆盖。
```

It must not create or modify shared baseline files.

`repair_spec_links` may remove only a confirmed symlink whose resolved target differs from the expected shared file. It must not remove directories or regular files.

`find_spec_consumers` recursively examines project `.spec/*-spec.md` links beneath an explicit search root and returns shared source path to consumer paths. It must not mutate anything.

- [ ] **Step 4: Wire CLI parsers and JSON output**

Add explicit `--root`, `--specs-home`, and repeatable `--domain` options. Default domains to `SPEC_DOMAINS`. Mutation commands must reject non-Git project roots. `scan-specs`, `check-links`, and `impact` remain read-only.

Run:

```powershell
python "C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py" scan-specs --root "C:\Users\wuchaoli\Desktop\codespace\LangchainAgent"
```

Expected before project rollout: valid JSON with `governance_profile` equal to `legacy`.

- [ ] **Step 5: Run the complete script test suite**

```powershell
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py" -q
```

Expected: all tests pass.

- [ ] **Step 6: Commit the maintenance commands**

```powershell
git -C "C:\Users\wuchaoli" add -- ".agents/skills/agents-md-spec/scripts/audit_agents.py" ".agents/skills/agents-md-spec/tests/test_audit_agents.py"
git -C "C:\Users\wuchaoli" diff --cached --check
git -C "C:\Users\wuchaoli" commit -m "feat: 增加项目规范链接维护"
```

---

### Task 3: Add separate shared-spec transactions

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py`

**Interfaces:**
- Produces: `create_shared_backup(root: Path, specs_home: Path, paths: list[str], timestamp: str | None = None) -> Path`
- Produces: `restore_shared_backup(manifest_path: str | Path) -> None`
- Produces: `verify_shared_backup(manifest_path: str | Path) -> dict[str, Any]`
- Produces commands `backup-shared`, `restore-shared`, `verify-shared`, and `cleanup-shared`.

- [ ] **Step 1: Write failing transaction tests**

Test:

- only paths under the resolved `specs_home` are accepted;
- missing and existing shared files are captured;
- manifest records `transaction_kind: "shared-specs"`, repository root, specs home, relative paths, existence, and SHA-256;
- restore recreates original files and removes files originally missing;
- path traversal and symlink escape are rejected;
- cleanup removes only the current transaction after successful verification.

Example:

```python
def test_shared_backup_restores_existing_and_missing_specs(self) -> None:
    repo = self._init_git_repo()
    specs_home = self.tmp_path / "shared"
    specs_home.mkdir()
    existing = specs_home / "python-spec.md"
    existing.write_text("before", encoding="utf-8")

    manifest = audit_agents.create_shared_backup(
        repo,
        specs_home,
        [str(existing), str(specs_home / "testing-spec.md")],
        timestamp="20260723-200000",
    )
    existing.write_text("after", encoding="utf-8")
    (specs_home / "testing-spec.md").write_text("new", encoding="utf-8")

    audit_agents.restore_shared_backup(manifest)
    self.assertEqual(existing.read_text(encoding="utf-8"), "before")
    self.assertFalse((specs_home / "testing-spec.md").exists())
```

- [ ] **Step 2: Run the tests to verify RED**

```powershell
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py" -k "shared_backup" -q
```

Expected: FAIL because shared transaction functions do not exist.

- [ ] **Step 3: Implement the shared transaction**

Store the transaction beneath the current repository:

```text
<repo>/.tmp/agents-md-spec/backups/<timestamp>/
├─ manifest.json
└─ shared/
```

The manifest must use paths relative to `specs_home`, never absolute restore targets supplied from manifest content. Resolve the trusted `specs_home` argument recorded at backup time, validate it during restore, and reject any `..`, rooted path, or link escaping that root.

Do not capture or manipulate the Git index for shared files. Keep the existing repository transaction unchanged.

- [ ] **Step 4: Run transaction regression tests**

```powershell
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests\test_audit_agents.py" -k "backup or restore or cleanup or verify" -q
```

Expected: all repository and shared transaction tests pass.

- [ ] **Step 5: Verify no backup remains after the test run**

```powershell
Get-ChildItem -Force "C:\Users\wuchaoli\Desktop\codespace\LangchainAgent\.tmp\agents-md-spec\backups" -ErrorAction SilentlyContinue
```

Expected: no task-created backup remains.

- [ ] **Step 6: Commit shared transaction support**

```powershell
git -C "C:\Users\wuchaoli" add -- ".agents/skills/agents-md-spec/scripts/audit_agents.py" ".agents/skills/agents-md-spec/tests/test_audit_agents.py"
git -C "C:\Users\wuchaoli" diff --cached --check
git -C "C:\Users\wuchaoli" commit -m "feat: 增加共享规范事务备份"
```

---

### Task 4: Expand the Skill workflow, rubric, routing, and report schema

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\SKILL.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\scoring-rubric.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\content-routing.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\references\report-schema.md`
- Modify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\agents\openai.yaml`

**Interfaces:**
- Consumes: all Task 1–3 CLI commands and JSON fields.
- Produces: semantic audit/fix/validate instructions for `legacy`, `partial`, and `structured` governance profiles.

- [ ] **Step 1: Create RED forward-control prompts**

Create temporary controls outside the Skill directory for:

1. A legacy AGENTS-only repository.
2. A structured repository with eleven correct pairs.
3. A partial repository with broken links and missing mappings.
4. A request to fix a project whose root cause is in a shared baseline without shared-write authorization.
5. A request explicitly authorizing a shared baseline modification.

Expected RED observations before editing:

- reports omit governance profile and link counters;
- `.spec/` content is not scored;
- shared-write authorization is not separated;
- initialization and repair commands are not used.

- [ ] **Step 2: Update `SKILL.md`**

Make these requirements explicit:

- run both `scan` and `scan-specs` before semantic judgment;
- evaluate AGENTS as router plus selected `.spec/` content;
- do not penalize `legacy` solely for missing `.spec/`;
- penalize actual broken references in `partial` and `structured`;
- use `init-specs` and link commands only in authorized `fix`;
- shared baseline creation or modification requires separate explicit authorization and a shared transaction;
- base missing means warn and continue with project rules;
- preserve issue IDs across audit/fix/validate.

Update the description to mention `.spec/` governance and shared specifications.

- [ ] **Step 3: Extend the fixed six-dimension rubric**

Keep weights `15/20/20/15/15/15`. Replace subcriteria with the approved joint checks:

- loading hierarchy and task routing;
- repository evidence across AGENTS/base/project;
- applicable governance-domain coverage;
- layering, reuse, and context cost;
- executable triggers, commands, links, and success criteria;
- conflicts, duplication, broken links, shared risk, credentials, and dangerous actions.

Add the approved spec-specific caps, excluding any cap based on manually read `.spec/` content consuming the AGENTS loading-byte budget.

- [ ] **Step 4: Extend routing and report requirements**

Add routing destinations:

- stable shared baseline → `~/.agents/specs/<domain>-spec.md`;
- repository-specific addition/override → `.spec/<domain>-spec.project.md`;
- task mapping and loading protocol → `AGENTS.md`.

Require report fields:

```text
governance_profile
spec_domains
linked_base
tracked_project
mapping_coverage
broken_references
shared_write_authorized
shared_impact_scope
```

- [ ] **Step 5: Run Skill validation and forward GREEN controls**

```powershell
python "C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py" "C:\Users\wuchaoli\.agents\skills\agents-md-spec"
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests" -q
```

Expected:

- validator prints `Skill is valid!`;
- all tests pass;
- forward reports distinguish all three profiles, warn rather than fail on an unavailable base, and refuse unauthorized shared writes.

- [ ] **Step 6: Commit the Skill contract changes**

```powershell
git -C "C:\Users\wuchaoli" add -- ".agents/skills/agents-md-spec"
git -C "C:\Users\wuchaoli" diff --cached --check
git -C "C:\Users\wuchaoli" commit -m "feat: 扩展项目规范分层治理"
```

Confirm the staged diff contains only `agents-md-spec`.

---

### Task 5: Reduce the user-level AGENTS.md to personal preferences

**Files:**
- Modify: `C:\Users\wuchaoli\.codex\AGENTS.md`

**Interfaces:**
- Produces: a concise user-level instruction layer with no language-specific programming manual.
- Produces: explicit Simplified Chinese and concurrency preferences without overriding higher-priority execution limits.

- [ ] **Step 1: Obtain or cite external-write authorization**

This is outside the current project and requires explicit authorization. Cite the user's approved requirements:

- maximize independent tool-call concurrency;
- actively use subagents when work can be safely split and the environment permits;
- use Simplified Chinese whenever possible;
- reserve English for code identifiers, variables, methods, classes, APIs, protocol fields, and filenames.

- [ ] **Step 2: Back up the exact global target**

Use the existing repository transaction with Git root `C:\Users\wuchaoli` and target
`.codex/AGENTS.md`. Do not combine it with the LangchainAgent project transaction.

- [ ] **Step 3: Replace programming-manual content with personal rules**

Keep concise rules for:

- Simplified Chinese communication and explanatory prose;
- English code identifiers and machine-facing names;
- maximum safe concurrency for independent tool calls;
- proactive subagent use when allowed and conflict-free;
- reading actual files before conclusions;
- precise scoped changes and evidence-backed completion;
- LSP preference with repository-search fallback;
- project rules living in project AGENTS.md and detailed programming rules living in `.spec/`.

Remove Google-style, code-size examples, detailed coding methodology, testing workflow examples, and project-specific configuration guidance from the user layer because they are covered by shared/project specs.

- [ ] **Step 4: Validate the global instruction layer**

Run the actual instruction-chain scan from LangchainAgent and confirm:

- the user and project layers both load;
- there is no direct language contradiction;
- concurrency is encouraged but does not claim authority over system/developer restrictions;
- byte usage decreases;
- no credentials or destructive defaults are introduced.

- [ ] **Step 5: Clean the successful external transaction**

Delete the backup only after validation succeeds. On failure, restore, verify the restored file, then clean the transaction.

- [ ] **Step 6: Commit only the user-level AGENTS file in its owning repository**

```powershell
git -C "C:\Users\wuchaoli" add -- ".codex/AGENTS.md"
git -C "C:\Users\wuchaoli" diff --cached --check
git -C "C:\Users\wuchaoli" commit -m "docs: 精简用户级Agent执行偏好"
```

---

### Task 6: Create the shared baselines and project specification layer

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
- Create: `.spec/python-spec.project.md`
- Create: `.spec/testing-spec.project.md`
- Create: `.spec/external-services-spec.project.md`
- Create: `.spec/security-spec.project.md`
- Create: `.spec/documentation-spec.project.md`
- Create: `.spec/git-spec.project.md`
- Create: `.spec/pull-request-spec.project.md`
- Create: `.spec/ci-cd-spec.project.md`
- Create: `.spec/debug-spec.project.md`
- Create: `.spec/observability-spec.project.md`
- Create: `.spec/architecture-spec.project.md`
- Modify: `.gitignore`
- Modify: `AGENTS.md`

**Interfaces:**
- Consumes: Task 2 initialization/link commands and Task 3 transaction commands.
- Produces: a complete `structured` governance profile for LangchainAgent.

- [ ] **Step 1: Confirm the explicit shared-write scope**

Before creating files outside the repository, restate the exact eleven targets under
`C:\Users\wuchaoli\.agents\specs` and obtain or cite the user's explicit authorization for this shared initialization. Do not treat ordinary project fix authorization as sufficient.

- [ ] **Step 2: Back up all project and shared targets**

Run one project transaction covering:

```text
AGENTS.md
.gitignore
.spec
```

Run one shared transaction covering the exact eleven shared files. Save both manifest paths.

- [ ] **Step 3: Write the eleven shared baselines**

Keep each baseline repository-independent:

- `python-spec.md`: uv, Ruff Formatter/Lint, official pinned Pyright, progressive strict, English identifiers/APIs, Chinese comments/docstrings, typing, minimal design, and verification.
- `testing-spec.md`: test-first changes, unit/Mock integration/real integration/E2E boundaries, deterministic Mock/Fake defaults, `real_integration`, and failure reproduction.
- `external-services-spec.md`: composition root, explicit injection, minimal Protocols, conditional ABC, adapter boundaries, timeout/error translation, replaceable model/service nodes, and no real fallback from Fake.
- `security-spec.md`: no credentials in source, least privilege, input validation, safe filesystem/network behavior, dependency review, and redacted logs.
- `documentation-spec.md`: Simplified Chinese prose by default, repository evidence, concise navigation, valid links, and no stale status snapshots.
- `git-spec.md`: `<action>: <中文描述>`, protected main/master/dev, dev-based task branches, worktree uv reuse rules, `.env` copying, precise diffs, and recoverable operations.
- `pull-request-spec.md`: matching Chinese PR titles, evidence-backed summary, CI/review gates, Squash into dev, release Merge commit, feedback resolution, and merge prerequisites.
- `ci-cd-spec.md`: reproducible locked environments, parallel independent checks, protected workflows, minimal permissions, artifact integrity, deployment approvals, health checks, and rollback.
- `debug-spec.md`: stable reproduction, evidence collection, hypothesis-driven experiments, high-signal temporary logging, root-cause repair, cleanup, and regression verification.
- `observability-spec.md`: automatic runtime instrumentation, typed wrappers/decorators, explicit domain metrics, safe traces, data-flow spans, database metrics when applicable, and on-demand CPU/memory/async profiling.
- `architecture-spec.md`: component boundaries, dependency direction, composition roots, minimal contracts, Protocol/ABC selection, factories, public/internal APIs, and data-flow design.

Do not include `src/agent`, RAGFlow, LangSmith, project commands, or LangchainAgent-specific paths in shared files.

- [ ] **Step 4: Initialize the project files and links**

Use `init-specs`, then replace the generated project-file headings with repository-specific rules. Use `link-specs` to create the eleven file links. Do not copy shared contents into `.spec/`.

- [ ] **Step 5: Populate project specifications**

Place current rules as follows:

- Python 3.11, Pyright include/strict migration scope, package layout, and public API compatibility → `python-spec.project.md`.
- unit/integration directories, HTTP Mock, fake ChatModel, `real_integration`, and pytest commands → `testing-spec.project.md`.
- RAGFlow, Qwen/DashScope, LangSmith, composition root, Provider Protocols, replaceable nodes, and real-test boundary → `external-services-spec.project.md`.
- `.env`, credentials, external network authorization, and redaction → `security-spec.project.md`.
- README and `docs/superpowers/` roles → `documentation-spec.project.md`.
- current dev/task/release branch workflow and worktree environment rules → `git-spec.project.md`.
- CI checks, PR review expectations, and compatibility disclosure → `pull-request-spec.project.md`.
- current GitHub workflows, Pyright/Ruff/pytest gates, CI matrix, manual real-integration boundary, and CD `N/A` → `ci-cd-spec.project.md`.
- Python logging, Graph/RAGFlow diagnostic boundaries, temporary-log cleanup, and concurrency diagnosis → `debug-spec.project.md`.
- Graph spans, node/tool/model/RAGFlow latency, safe counts, optional LangSmith, profiling triggers, and database `N/A` → `observability-spec.project.md`.
- current module responsibilities, dependency direction, `create_production_graph`, Provider Protocols, stable package exports, internal `_` names, and architecture-document entry points → `architecture-spec.project.md`.

Do not restate shared rules unless explicitly overriding them.

- [ ] **Step 6: Rewrite AGENTS.md as a minimal router**

Keep:

- authority: `src/` implementation and types, `tests/` tests, configuration and real command output;
- the eleven capability labels and mapping table;
- baseline then project read order;
- explicit project override precedence;
- missing-base warning and continuation;
- task-scope incremental loading;
- minimal README and design-doc navigation.

Remove migrated Python, testing, integration, security, Git, documentation, and PR details from AGENTS.md.

- [ ] **Step 7: Add precise `.gitignore` entries**

Add exactly:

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
```

Do not add a wildcard that could ignore `*.project.md`.

- [ ] **Step 8: Verify project and shared transactions**

Run `verify-shared`, `verify`, `scan`, `scan-specs`, and `check-links`. Expected:

- profile `structured`;
- eleven valid links;
- eleven project files ready to track;
- eleven mapped domains;
- zero broken references;
- baseline files ignored and project files not ignored.

If any required check fails, restore both transactions, verify both restores, then clean up only after successful rollback.

- [ ] **Step 9: Commit shared baselines in their owning repository**

```powershell
git -C "C:\Users\wuchaoli" add -- ".agents/specs"
git -C "C:\Users\wuchaoli" diff --cached --check
git -C "C:\Users\wuchaoli" commit -m "docs: 增加共享Agent规范"
```

Do not stage any other home-directory files.

---

### Task 7: Migrate LangchainAgent to Pyright and explicit external composition

**Files:**
- Create: `package.json`
- Create: `package-lock.json`
- Modify: `pyproject.toml`
- Modify: `uv.lock`
- Modify: `.github/workflows/unit-tests.yml`
- Modify: `README.md`
- Modify: `src/agent/agents/rag_assistant/graph.py`
- Modify: `src/agent/agents/rag_assistant/nodes.py`
- Modify: `src/agent/tools/ragflow_search.py`
- Modify: `tests/integration_tests/test_graph.py`
- Modify: `tests/conftest.py`

**Interfaces:**
- Produces: `class RAGFlowProvider(Protocol)` with `list_datasets` and `retrieve`.
- Produces: `create_graph(*, client: RAGFlowProvider, model: BaseChatModel) -> CompiledStateGraph`.
- Produces: `create_production_graph(settings: Settings) -> CompiledStateGraph`.
- Produces: official Pyright 1.1.411 validation through `npx --no-install pyright`.

- [ ] **Step 1: Record the current green baseline**

```powershell
uv run pytest -q
uv run ruff format --check src tests
uv run ruff check src tests
uv run mypy src
```

Expected: existing tests, Ruff, and mypy pass before migration. If Formatter Check exposes pre-existing formatting, record the exact files and do not silently broaden scope.

- [ ] **Step 2: Write failing composition tests**

Add a test proving the core graph cannot create real dependencies:

```python
def test_create_graph_requires_explicit_external_dependencies() -> None:
    signature = inspect.signature(create_graph)
    assert signature.parameters["client"].default is inspect.Parameter.empty
    assert signature.parameters["model"].default is inspect.Parameter.empty
```

Add a production-factory test by patching `RAGFlowClient` and `create_chat_model`, then assert `create_production_graph(settings)` passes both constructed objects to `create_graph`.

- [ ] **Step 3: Run the focused test to verify RED**

```powershell
uv run pytest tests/integration_tests/test_graph.py -q
```

Expected: FAIL because `create_graph` still accepts optional defaults and `create_production_graph` does not exist.

- [ ] **Step 4: Define the combined provider contract**

Place `RAGFlowProvider` near Graph composition and make it structurally combine the existing catalog and retrieval signatures. Keep the smaller `CatalogClient` and `RetrievalClient` Protocols at their consumer boundaries:

```python
class RAGFlowProvider(Protocol):
    async def list_datasets(
        self,
        page_size: int = 100,
    ) -> tuple[DatasetInfo, ...]:
        """返回知识库目录。"""

    async def retrieve(
        self,
        *,
        question: str,
        dataset_ids: tuple[str, ...],
        page: int,
        page_size: int,
        similarity_threshold: float,
        vector_similarity_weight: float,
        top_k: int,
        keyword: bool,
        highlight: bool,
    ) -> RetrievalResult:
        """执行知识库检索。"""
```

Change the core signature to:

```python
def create_graph(
    *,
    client: RAGFlowProvider,
    model: BaseChatModel,
) -> CompiledStateGraph:
    search_tool = create_ragflow_search_tool(client)
    react_agent = create_agent(
        model=model,
        tools=[search_tool],
        middleware=[dataset_prompt, handle_tool_errors],
        state_schema=RagAgentState,
        name="ragflow_react_agent",
    )

    builder = StateGraph(RagAgentState)
    builder.add_node(
        "load_dataset_catalog",
        RunnableLambda(create_dataset_loader(client)),
    )
    builder.add_node("react_agent", react_agent)
    builder.add_edge(START, "load_dataset_catalog")
    builder.add_edge("load_dataset_catalog", "react_agent")
    builder.add_edge("react_agent", END)
    return builder.compile(name="RAGFlow ReAct Agent")
```

Add:

```python
def create_production_graph(settings: Settings) -> CompiledStateGraph:
    client = RAGFlowClient(
        base_url=settings.ragflow_base_url,
        api_key=settings.ragflow_api_key,
        timeout_seconds=settings.ragflow_timeout_seconds,
    )
    return create_graph(client=client, model=create_chat_model(settings))
```

Set the exported runtime graph through `create_production_graph(Settings.from_env())`.

- [ ] **Step 5: Install and pin official Pyright**

```powershell
npm install --save-dev --save-exact pyright@1.1.411
```

Expected: `package.json` contains exact `1.1.411`, and `package-lock.json` is created.

Remove `mypy` from `[dependency-groups].dev`, then run:

```powershell
uv lock
```

Expected: `uv.lock` no longer resolves mypy solely for this project.

- [ ] **Step 6: Configure progressive strict checking**

Add to `pyproject.toml`:

```toml
[tool.pyright]
pythonVersion = "3.11"
typeCheckingMode = "standard"
include = ["src"]
exclude = [".venv", "**/__pycache__"]
strict = [
    "src/agent/agents/rag_assistant/graph.py",
    "src/agent/agents/rag_assistant/nodes.py",
    "src/agent/tools/ragflow_search.py",
]
```

The three substantively modified production files become the initial monotonic strict set.

- [ ] **Step 7: Run Pyright and fix only real migration errors**

```powershell
npx --no-install pyright
```

Expected: first run may fail with concrete diagnostics. Fix the narrowest underlying typing issues without adding broad `ignore`, `Any`, or disabling diagnostics, then rerun until zero errors.

- [ ] **Step 8: Register and enforce the real integration marker**

Register `real_integration` under pytest configuration. Ensure the default documented and CI command is:

```powershell
uv run pytest -q -m "not real_integration"
```

Do not invent a real-network test if no authorized test environment exists.

- [ ] **Step 9: Update CI and README**

CI must run:

```text
npm ci
npx --no-install pyright
uv run ruff format --check src tests
uv run ruff check src tests
uv run pytest -q -m "not real_integration"
```

Remove mypy installation and command references. README must describe official Node/npm Pyright setup and the default real-integration exclusion.

- [ ] **Step 10: Run the complete migrated validation**

```powershell
npm ci
uv sync --group dev --locked
uv run ruff format src tests
uv run ruff format --check src tests
uv run ruff check src tests
npx --no-install pyright
uv run pytest -q -m "not real_integration"
```

Expected: all commands pass. Review formatter changes and keep only task-related formatting.

- [ ] **Step 11: Commit the migration**

```powershell
git add -- package.json package-lock.json pyproject.toml uv.lock README.md .github/workflows/unit-tests.yml src tests
git diff --cached --check
git commit -m "build: 将类型检查迁移到Pyright"
```

---

### Task 8: End-to-end validation, rescoring, cleanup, and repository commit

**Files:**
- Verify: `AGENTS.md`
- Verify: `.gitignore`
- Verify: `.spec/*-spec.project.md`
- Verify: `C:\Users\wuchaoli\.agents\specs\*-spec.md`
- Verify: `C:\Users\wuchaoli\.agents\skills\agents-md-spec\**`

**Interfaces:**
- Consumes: the complete structured governance system.
- Produces: final validation report, before/after score, clean transaction state, and repository commit.

- [ ] **Step 1: Run deterministic governance validation**

```powershell
python "C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py" scan --root "C:\Users\wuchaoli\Desktop\codespace\LangchainAgent" --cwd "C:\Users\wuchaoli\Desktop\codespace\LangchainAgent"
python "C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py" scan-specs --root "C:\Users\wuchaoli\Desktop\codespace\LangchainAgent" --specs-home "C:\Users\wuchaoli\.agents\specs"
python "C:\Users\wuchaoli\.agents\skills\agents-md-spec\scripts\audit_agents.py" check-links --root "C:\Users\wuchaoli\Desktop\codespace\LangchainAgent" --specs-home "C:\Users\wuchaoli\.agents\specs"
```

Expected: no truncation, `structured`, `11/11` links, `11/11` project files, `11/11` mappings, and no broken reference.

- [ ] **Step 2: Run Skill validation**

```powershell
python "C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py" "C:\Users\wuchaoli\.agents\skills\agents-md-spec"
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests" -q
```

Expected: `Skill is valid!` and all tests pass.

- [ ] **Step 3: Run repository validation**

```powershell
uv run pytest -q -m "not real_integration"
uv run ruff format --check src tests
uv run ruff check src tests
npx --no-install pyright
```

Expected: all tests pass, Ruff reports clean formatting and `All checks passed!`, and Pyright reports zero errors.

- [ ] **Step 4: Perform the semantic validate audit**

Use the expanded `agents-md-spec` validate workflow. Reuse the original IDs:

- `AGT-001`: concurrency and subagent rule;
- `AGT-002`: language boundary;
- `AGT-004`: security and completion boundaries;
- `AGT-005`: authority wording;
- `AGT-006`: executable/fallback navigation.

Confirm the combined governance score improves, the previous 60-point cap is removed, and structured-spec findings are evidence-backed.

- [ ] **Step 5: Review the exact Git scope**

```powershell
git status --short --untracked-files=all
git diff --check
git diff -- AGENTS.md .gitignore .spec
git check-ignore -v .spec/python-spec.md
git check-ignore -v .spec/python-spec.project.md
```

Expected:

- the eleven baseline links are ignored;
- the eleven project files are not ignored;
- unrelated pre-existing changes are untouched;
- no secret or generated runtime file is staged.

- [ ] **Step 6: Clean successful transactions**

Run `cleanup-shared` and existing `cleanup` only after all checks pass. Verify:

```powershell
Get-ChildItem -Force ".tmp\agents-md-spec\backups" -ErrorAction SilentlyContinue
```

Expected: no retained task backup.

- [ ] **Step 7: Commit repository-owned files**

```powershell
git add -- AGENTS.md .gitignore .spec
git diff --cached --check
git commit -m "docs: 增加项目规范分层治理"
```

Do not attempt to stage ignored links or user-level Skill/shared files into the repository.

- [ ] **Step 8: Produce the final implementation report**

Include:

- changed repository files;
- changed user-level Skill files;
- created shared baseline files;
- resolved and remaining `AGT-###` issues;
- before/after score and profile;
- real validation command results;
- link and Git tracking counts;
- external shared impact scope;
- confirmation that successful backups were removed.
