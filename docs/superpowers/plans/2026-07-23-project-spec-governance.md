# Project Spec Governance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a project-local `.spec/` governance system backed by shared user-level specifications, and extend `agents-md-spec` to initialize, audit, repair, score, modify, and validate that system.

**Architecture:** `AGENTS.md` remains the automatically loaded task router. Shared baseline files live in `C:\Users\wuchaoli\.agents\specs`, ignored project-local symbolic links expose them under `.spec/`, and tracked `*.project.md` files hold repository-specific additions or explicit overrides. `audit_agents.py` deterministically manages discovery, links, Git state, and transactions; the Skill performs semantic review with the existing six-dimension model extended to the complete governance system.

**Tech Stack:** Python 3.11 standard library, PowerShell, Git, Markdown, `unittest`, Codex Skill validator.

## Global Constraints

- Keep the project directory name `.spec/` and the shared directory `C:\Users\wuchaoli\.agents\specs`.
- Use the flat pair naming convention `<domain>-spec.md` and `<domain>-spec.project.md`.
- Initial domains are `python`, `testing`, `external-services`, `security`, `documentation`, `git`, and `pull-request`.
- Read a matching baseline before its project file; the project rule wins only through an explicit override.
- If a baseline link is unavailable, warn and continue with the project file; do not silently ignore, block the task, or synthesize a baseline.
- Shared baseline writes require separate explicit authorization from ordinary project fixes.
- Project Git must track `AGENTS.md`, `.spec/*-spec.project.md`, and `.gitignore`, but not `.spec/*-spec.md`.
- User-level `C:\Users\wuchaoli\.codex\AGENTS.md` keeps personal language, concurrency, evidence, and tool preferences; programming rules move to shared specs.
- Do not introduce markers, directory snapshots, sync protocols, or a second machine-readable routing manifest.
- All writes must be preceded by a transaction backup; successful work removes the backup, and failed work restores before cleanup.
- Keep existing `scan`, `backup`, `restore`, `cleanup`, and `verify` CLI behavior backward compatible.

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

Use all seven domains for the `structured` fixture and assert `linked_base == {"valid": 7, "expected": 7}`.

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
- `structured`: all seven pairs are valid and all seven mappings are present.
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
git -C "C:\Users\wuchaoli" commit -m "feat: inspect project spec governance"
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
git -C "C:\Users\wuchaoli" commit -m "feat: manage project spec links"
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
git -C "C:\Users\wuchaoli" commit -m "feat: back up shared specifications"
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
2. A structured repository with seven correct pairs.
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
git -C "C:\Users\wuchaoli" commit -m "feat: govern project specification layers"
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
git -C "C:\Users\wuchaoli" commit -m "docs: focus global agent preferences"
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
- Create: `.spec/python-spec.project.md`
- Create: `.spec/testing-spec.project.md`
- Create: `.spec/external-services-spec.project.md`
- Create: `.spec/security-spec.project.md`
- Create: `.spec/documentation-spec.project.md`
- Create: `.spec/git-spec.project.md`
- Create: `.spec/pull-request-spec.project.md`
- Modify: `.gitignore`
- Modify: `AGENTS.md`

**Interfaces:**
- Consumes: Task 2 initialization/link commands and Task 3 transaction commands.
- Produces: a complete `structured` governance profile for LangchainAgent.

- [ ] **Step 1: Confirm the explicit shared-write scope**

Before creating files outside the repository, restate the exact seven targets under
`C:\Users\wuchaoli\.agents\specs` and obtain or cite the user's explicit authorization for this shared initialization. Do not treat ordinary project fix authorization as sufficient.

- [ ] **Step 2: Back up all project and shared targets**

Run one project transaction covering:

```text
AGENTS.md
.gitignore
.spec
```

Run one shared transaction covering the exact seven shared files. Save both manifest paths.

- [ ] **Step 3: Write the seven shared baselines**

Keep each baseline repository-independent:

- `python-spec.md`: English identifiers/APIs, Chinese comments/docstrings by default, typing, Google-style docstrings, minimal design, existing-style precedence, and verification.
- `testing-spec.md`: test-first changes, unit/integration boundaries, deterministic Mock/Fake defaults, no real external access by default, and failure reproduction.
- `external-services-spec.md`: adapter boundaries, timeout/error translation, replaceable model/service nodes, and explicit real-service modes.
- `security-spec.md`: no credentials in source, least privilege, input validation, safe filesystem/network behavior, dependency review, and redacted logs.
- `documentation-spec.md`: Simplified Chinese prose by default, repository evidence, concise navigation, valid links, and no stale status snapshots.
- `git-spec.md`: preserve unrelated dirty work, precise diffs, recoverable operations, scoped commits, branch/worktree safety, and no destructive reset.
- `pull-request-spec.md`: evidence-backed summary, CI/review gates, feedback resolution, compatibility disclosure, and merge prerequisites.

Do not include `src/agent`, RAGFlow, LangSmith, project commands, or LangchainAgent-specific paths in shared files.

- [ ] **Step 4: Initialize the project files and links**

Use `init-specs`, then replace the generated project-file headings with repository-specific rules. Use `link-specs` to create the seven file links. Do not copy shared contents into `.spec/`.

- [ ] **Step 5: Populate project specifications**

Place current rules as follows:

- Python version, Ruff/mypy, package layout, and public API compatibility → `python-spec.project.md`.
- unit/integration directories, HTTP Mock, fake ChatModel, pytest commands → `testing-spec.project.md`.
- RAGFlow, Qwen/DashScope, LangSmith, replaceable nodes, and real-test boundary → `external-services-spec.project.md`.
- `.env`, credentials, external network authorization, and redaction → `security-spec.project.md`.
- README and `docs/superpowers/` roles → `documentation-spec.project.md`.
- current repository branch/commit requirements only if repository evidence supports them → `git-spec.project.md`.
- CI checks, PR review expectations, and compatibility disclosure → `pull-request-spec.project.md`.

Do not restate shared rules unless explicitly overriding them.

- [ ] **Step 6: Rewrite AGENTS.md as a minimal router**

Keep:

- authority: `src/` implementation and types, `tests/` tests, configuration and real command output;
- the seven capability labels and mapping table;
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
```

Do not add a wildcard that could ignore `*.project.md`.

- [ ] **Step 8: Verify project and shared transactions**

Run `verify-shared`, `verify`, `scan`, `scan-specs`, and `check-links`. Expected:

- profile `structured`;
- seven valid links;
- seven project files ready to track;
- seven mapped domains;
- zero broken references;
- baseline files ignored and project files not ignored.

If any required check fails, restore both transactions, verify both restores, then clean up only after successful rollback.

- [ ] **Step 9: Commit shared baselines in their owning repository**

```powershell
git -C "C:\Users\wuchaoli" add -- ".agents/specs"
git -C "C:\Users\wuchaoli" diff --cached --check
git -C "C:\Users\wuchaoli" commit -m "docs: add shared agent specifications"
```

Do not stage any other home-directory files.

---

### Task 7: End-to-end validation, rescoring, cleanup, and repository commit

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

Expected: no truncation, `structured`, `7/7` links, `7/7` project files, `7/7` mappings, and no broken reference.

- [ ] **Step 2: Run Skill validation**

```powershell
python "C:\Users\wuchaoli\.codex\skills\.system\skill-creator\scripts\quick_validate.py" "C:\Users\wuchaoli\.agents\skills\agents-md-spec"
python -m pytest "C:\Users\wuchaoli\.agents\skills\agents-md-spec\tests" -q
```

Expected: `Skill is valid!` and all tests pass.

- [ ] **Step 3: Run repository validation**

```powershell
uv run pytest -q
uv run ruff check src tests
uv run mypy src
```

Expected: all tests pass, Ruff reports `All checks passed!`, and mypy reports no issues.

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

- the seven baseline links are ignored;
- the seven project files are not ignored;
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
git commit -m "docs: add project spec governance"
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
