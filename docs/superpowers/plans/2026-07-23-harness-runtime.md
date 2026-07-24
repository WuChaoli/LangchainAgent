# Harness Auditor and Serena Runtime Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** 建立只读 Harness 审查 Agent，并在 Windows 上让每个项目端口段和 worktree 独立 Serena 实例具有可验证生命周期。

**Architecture:** `harness-auditor` 是临时创建的只读角色，只输出证据与建议。Serena 由用户级 Python CLI 和 PowerShell 启动包装器显式管理；Codex 通过预注册的 URL 连接，不使用 stdio 启动 Serena。项目配置保存固定端口段，运行时 PID 状态保存在本机状态目录。

**Tech Stack:** Python 3.11 standard library、PowerShell 7、TOML、Serena Streamable HTTP、Codex custom agents。

## Global Constraints

- `harness-auditor` 使用 `sandbox_mode = "read-only"`。
- auditor 不修改文件、不安装工具、不启动长期服务。
- Serena 只监听 `127.0.0.1`。
- LangchainAgent 端口段固定为 `9130–9139`；主 checkout 使用 `9130`。
- 每个并行 worktree 从 `9131–9139` 获得稳定租约。
- Codex MCP 配置只使用 `url = "http://127.0.0.1:<port>/mcp"`。
- 不通过 Codex `command` 启动 Serena。
- PID、日志和临时状态不提交 Git。
- 修改 `.codex/config.toml` 与启动后台进程需要分别授权。

---

### Task 1：创建只读 harness-auditor

**Files:**
- Create: `C:\Users\wuchaoli\.codex\agents\harness-auditor.toml`

- [ ] **Step 1: Back up the target and inspect existing Agent conventions**

Use a user-level transaction and compare `reviewer.toml` and `tester.toml`.

- [ ] **Step 2: Create the role**

Required TOML:

```toml
name = "harness-auditor"
description = "Use when auditing a repository's agent harness, scoring closure, checking tools and environment health, or independently validating approved harness changes."
model = "gpt-5.4"
model_reasoning_effort = "high"
sandbox_mode = "read-only"
developer_instructions = """
你是严格只读的 Harness 审查 Agent。只收集仓库、环境、命令、测试、观测、Review、CI、Skill、Agent、MCP/LSP 和安全边界证据。

支持 quick、targeted、full 三种范围。使用 HAR-### 记录问题，区分 Confirmed、Inferred、Unknown。工具数量不加分；只有经过健康检查并补足真实能力缺口才计入有效能力。

不得修改文件、安装工具、启动长期后台服务、修改 Codex 配置、创建 Skill 或 Agent。用户批准后的修改必须交给主 Agent 或其他执行 Agent。修改后由新的 harness-auditor 实例独立复验。

返回审查范围、八维评分、L0-L5 成熟度、任务闭环矩阵、证据、建议、授权要求、验收标准和建议执行者。
"""
```

- [ ] **Step 3: Validate parse and read-only mode**

```powershell
python -c "import tomllib, pathlib; p=pathlib.Path(r'C:\Users\wuchaoli\.codex\agents\harness-auditor.toml'); d=tomllib.loads(p.read_text(encoding='utf-8')); assert d['sandbox_mode']=='read-only'; print('OK')"
```

Expected: `OK`.

- [ ] **Step 4: Commit in user repository**

```powershell
git -C C:\Users\wuchaoli add -- .codex/agents/harness-auditor.toml
git -C C:\Users\wuchaoli commit -m "feat: 增加只读Harness审查Agent"
```

### Task 2：实现 Serena 项目与 worktree 端口注册

**Files:**
- Create: `C:\Users\wuchaoli\.agents\harness\serena\serena_runtime.py`
- Create: `C:\Users\wuchaoli\.agents\harness\serena\projects.json`
- Create: `C:\Users\wuchaoli\.agents\harness\serena\tests\test_serena_runtime.py`

**Interfaces:**
- Produces CLI: `register`, `allocate`, `release`, `status`, `doctor`, `config`
- Persistent config: `projects.json`
- Runtime state: `%LOCALAPPDATA%\CodexHarness\serena\instances.json`

- [ ] **Step 1: Write failing allocation tests**

```python
def test_main_checkout_uses_base_port(self) -> None:
    runtime.register_project("langchainagent", self.repo, 9130, 9139)
    lease = runtime.allocate_checkout("langchainagent", self.repo)
    self.assertEqual(lease.port, 9130)


def test_worktrees_receive_distinct_stable_ports(self) -> None:
    runtime.register_project("langchainagent", self.repo, 9130, 9139)
    first = runtime.allocate_checkout("langchainagent", self.worktree_a)
    second = runtime.allocate_checkout("langchainagent", self.worktree_b)
    self.assertEqual(first.port, 9131)
    self.assertEqual(second.port, 9132)
    self.assertEqual(runtime.allocate_checkout("langchainagent", self.worktree_a), first)


def test_port_range_exhaustion_fails_without_reuse(self) -> None:
    runtime.register_project("small", self.repo, 9200, 9201)
    runtime.allocate_checkout("small", self.repo)
    runtime.allocate_checkout("small", self.worktree_a)
    with self.assertRaisesRegex(RuntimeError, "端口段已耗尽"):
        runtime.allocate_checkout("small", self.worktree_b)
```

- [ ] **Step 2: Run tests and confirm failure**

```powershell
python -m unittest discover -s C:\Users\wuchaoli\.agents\harness\serena\tests -v
```

Expected: FAIL because module is absent.

- [ ] **Step 3: Implement deterministic registry**

Requirements:

- resolve and store absolute checkout paths;
- reject overlapping project port ranges;
- reserve base port for the registered main checkout;
- lease remaining ports in ascending order;
- reuse an existing checkout lease;
- refuse release while a matching live instance exists;
- write JSON atomically through a temporary sibling and `os.replace`;
- never store credentials.

- [ ] **Step 4: Add LangchainAgent configuration**

```json
{
  "projects": {
    "langchainagent": {
      "root": "C:\\Users\\wuchaoli\\Desktop\\codespace\\LangchainAgent",
      "port_start": 9130,
      "port_end": 9139
    }
  }
}
```

- [ ] **Step 5: Run tests**

Expected: all PASS.

- [ ] **Step 6: Commit**

```powershell
git -C C:\Users\wuchaoli add -- .agents/harness/serena
git -C C:\Users\wuchaoli commit -m "feat: 增加Serena工作副本端口注册"
```

### Task 3：实现 Serena 生命周期和身份验证

**Files:**
- Modify: `C:\Users\wuchaoli\.agents\harness\serena\serena_runtime.py`
- Create: `C:\Users\wuchaoli\.agents\harness\serena\serena.ps1`
- Modify: `C:\Users\wuchaoli\.agents\harness\serena\tests\test_serena_runtime.py`

**Interfaces:**
- `start(project: str, checkout: Path) -> Instance`
- `stop(project: str, checkout: Path) -> None`
- `doctor(project: str, checkout: Path) -> DoctorReport`

- [ ] **Step 1: Add failing identity tests**

Test that:

- an occupied non-Serena port is rejected;
- a live matching PID and checkout is reused;
- stale PID state is removed;
- stop rejects PID/check-out mismatch;
- doctor checks `http://127.0.0.1:<port>/mcp` without modifying state.

- [ ] **Step 2: Implement hidden start wrapper**

`serena.ps1 start` must invoke:

```powershell
Start-Process -FilePath "serena" `
  -ArgumentList @(
    "start-mcp-server",
    "--transport", "streamable-http",
    "--port", $Port,
    "--context", "codex",
    "--project", $Checkout,
    "--enable-web-dashboard", "false"
  ) `
  -WorkingDirectory $Checkout `
  -WindowStyle Hidden `
  -PassThru
```

The Python CLI must record PID only after the endpoint becomes healthy within a bounded timeout. Failure terminates only the just-created PID and removes partial state.

- [ ] **Step 3: Implement precise stop**

Resolve expected PID, executable command line, port and checkout. Stop only when all identities match. Never kill by process name alone.

- [ ] **Step 4: Run unit tests and a non-starting dry run**

```powershell
python -m unittest discover -s C:\Users\wuchaoli\.agents\harness\serena\tests -v
pwsh -NoProfile -File C:\Users\wuchaoli\.agents\harness\serena\serena.ps1 status -Project langchainagent -Checkout C:\Users\wuchaoli\Desktop\codespace\LangchainAgent
```

Expected: tests PASS; status reports stopped or running without starting a process.

- [ ] **Step 5: With explicit approval, run real lifecycle smoke**

Run `start`, `doctor`, repeated `start`, then `stop`.

Expected:

- second start returns the same PID;
- doctor reports matching project and port 9130;
- stop removes only that instance.

- [ ] **Step 6: Commit**

```powershell
git -C C:\Users\wuchaoli add -- .agents/harness/serena
git -C C:\Users\wuchaoli commit -m "feat: 增加Serena实例生命周期管理"
```

### Task 4：迁移 Codex Serena MCP 配置

**Files:**
- Modify: `C:\Users\wuchaoli\.codex\config.toml`

- [ ] **Step 1: Back up and obtain config authorization**

Report current disabled stdio entry before modification.

- [ ] **Step 2: Replace stdio start entry with named URL entry**

```toml
[mcp_servers.serena_langchainagent]
url = "http://127.0.0.1:9130/mcp"
enabled = true
startup_timeout_sec = 15
```

Remove or keep disabled the old command entry; do not leave an enabled `serena start-mcp-server` command.

For a worktree lease, `serena_runtime.py config` emits a distinct name such as
`serena_langchainagent_<checkout-id>` and its leased URL. Adding that entry is a separate authorized config change before opening the corresponding Codex window.

- [ ] **Step 3: Parse TOML and inspect MCP list**

```powershell
python -c "import tomllib, pathlib; tomllib.loads(pathlib.Path(r'C:\Users\wuchaoli\.codex\config.toml').read_text(encoding='utf-8')); print('OK')"
codex mcp list
```

Expected: TOML parses; Serena entry is URL-based and no enabled Serena stdio command exists.

- [ ] **Step 4: Restart Codex and verify connection**

After user-controlled restart, open `/mcp`.

Expected: connection succeeds only when the prestarted instance is healthy; opening a second Codex window does not create a new Serena process.

- [ ] **Step 5: Commit user config**

```powershell
git -C C:\Users\wuchaoli add -- .codex/config.toml
git -C C:\Users\wuchaoli commit -m "fix: 避免Codex重复启动Serena进程"
```

### Task 5：独立 Harness 复验

**Files:**
- Verify only.

- [ ] **Step 1: Create a fresh harness-auditor instance**

Run `targeted` for Serena and Agent governance.

- [ ] **Step 2: Verify process bounds**

With user approval, confirm two Codex windows use the same prestarted main-checkout PID and a worktree uses a different leased port/PID.

- [ ] **Step 3: Verify failure degradation**

Stop Serena, open a task and confirm the Agent explicitly reports unavailability and can fall back to LSP、`rg`、Git and direct reads.

- [ ] **Step 4: Report**

Return HAR findings, score changes, real checks, unverified Windows restart behavior and cleanup state. Do not self-fix findings.
