# 项目规范分层治理设计

## 1. 目标

建立以项目根目录 `AGENTS.md` 为任务路由器、以 `.spec/` 为规范库的两层规范体系，
并扩展用户级 Skill `agents-md-spec`，使其能够初始化、维护、审查、评分、修改和
校验整个规范体系。

设计目标：

- `AGENTS.md` 只保留长期项目边界、最小导航和任务到规范的映射。
- 通用规范统一存放在 `~/.agents/specs/`，作为本机唯一事实源。
- 项目通过 `.spec/` 中被 Git 忽略的软链接读取通用规范。
- 项目特殊规则存放在 Git 跟踪的 `*.project.md` 中。
- Agent 只在任务命中对应能力标签时读取相关规范，避免一次加载全部内容。
- `agents-md-spec` 从只治理 AGENTS.md 扩展为治理 AGENTS.md、`.spec/`、共享基线、
  软链接和任务映射的完整工具。

## 2. 目录与命名

用户级通用规范采用平铺结构：

```text
~/.agents/specs/
├─ python-spec.md
├─ testing-spec.md
├─ external-services-spec.md
├─ security-spec.md
├─ documentation-spec.md
├─ git-spec.md
├─ pull-request-spec.md
├─ ci-cd-spec.md
├─ debug-spec.md
├─ observability-spec.md
├─ architecture-spec.md
└─ harness-spec.md
```

项目规范目录同样采用平铺结构。十二个通用基线链接完整存在；项目覆盖文件采用
稀疏结构，只在当前仓库确实存在补充或覆盖时创建：

```text
.spec/
├─ python-spec.md                  -> ~/.agents/specs/python-spec.md
├─ python-spec.project.md          # 有项目差异时存在
├─ testing-spec.md                 -> ~/.agents/specs/testing-spec.md
├─ testing-spec.project.md         # 有项目差异时存在
├─ external-services-spec.md       -> ~/.agents/specs/external-services-spec.md
├─ security-spec.md                -> ~/.agents/specs/security-spec.md
├─ documentation-spec.md           -> ~/.agents/specs/documentation-spec.md
├─ git-spec.md                     -> ~/.agents/specs/git-spec.md
├─ pull-request-spec.md            -> ~/.agents/specs/pull-request-spec.md
├─ ci-cd-spec.md                   -> ~/.agents/specs/ci-cd-spec.md
├─ debug-spec.md                   -> ~/.agents/specs/debug-spec.md
├─ observability-spec.md           -> ~/.agents/specs/observability-spec.md
├─ architecture-spec.md            -> ~/.agents/specs/architecture-spec.md
├─ harness-spec.md                 -> ~/.agents/specs/harness-spec.md
└─ harness-spec.project.md         # 有项目差异时存在
```

固定命名约定：

```text
<domain>-spec.md
<domain>-spec.project.md
```

无 `.project` 后缀的文件是通用基线；带 `.project` 后缀的文件是当前项目的可选
补充或显式覆盖。缺少某个 `*.project.md` 表示本项目对该领域没有补充，不是结构
错误，也不得创建“沿用通用规范”等无信息占位文件。当前有十二个规范域，不为每类
规范创建单独目录。只有某一领域需要拆成三个以上独立文件时，才单独设计子目录
迁移。

## 3. 规范职责与优先级

### 3.1 通用规范

`~/.agents/specs/*-spec.md` 必须满足：

- 可跨项目复用。
- 不引用具体仓库路径、模块名、业务名、项目命令或私有依赖。
- 保存长期稳定的语言、测试、集成、安全、文档、Git 和 PR 基线。
- 是本机所有引用项目的共享事实源。

项目中的同名文件是指向共享事实源的软链接。通过项目软链接编辑文件时，实际修改
共享源文件，并立即影响本机其他引用项目。

### 3.2 项目规范

`.spec/*-spec.project.md` 必须满足：

- 由当前仓库 Git 跟踪。
- 只有存在可验证的项目差异、具体路径、命令或显式覆盖时才创建。
- 只包含项目补充、具体路径、命令、依赖、业务边界和显式覆盖。
- 不重复通用规范已经完整表达的内容。
- 覆盖通用规则时明确指出被覆盖的规则和项目依据。
- 不使用空文件、模板占位或“沿用通用规范”维持形式完整。

### 3.3 读取和冲突规则

命中某个领域时固定按以下顺序读取：

```text
通用 <domain>-spec.md
  ↓
项目 <domain>-spec.project.md（仅在存在时）
```

项目规则优先。项目规则不得隐式制造矛盾，必须显式说明覆盖关系。项目规则不得在
没有充分项目依据时削弱通用安全基线。

通用软链接缺失或不可读时，Agent 必须明确警告“本次未应用通用基线”，然后只读取
项目规则继续执行；不得静默忽略、自动生成共享内容或阻塞任务。

### 3.4 上下文预算

规范体系使用独立于 Codex `AGENTS.md` 自动加载上限的 Spec 正文预算：

| 载体 | 软目标 | 硬上限 |
|---|---:|---:|
| 项目 `AGENTS.md` | 6 KiB | 8 KiB |
| 通用 `<domain>-spec.md` | 4 KiB | 8 KiB |
| 项目 `<domain>-spec.project.md` | 2 KiB | 4 KiB |
| 单次普通任务已读取 Spec 总量 | 16 KiB | 24 KiB |

- 软目标用于日常审查和缩减建议；超过软目标必须说明保留内容的决策价值。
- 超过单文件硬上限时必须拆出教程、背景、长示例或机械流程，只保留规范正文。
- 普通任务首次最多选择两个领域；只有当前操作出现新的决策需要时才增量加载。
- 超过单任务软上限前，必须说明新增领域为什么影响当前决策。
- 达到单任务硬上限时，不继续全文件加载，改为读取相关章节或先压缩已加载内容。
- 已读取且内容未变化的规范不重复读取。
- Spec 使用稳定标题和小节，支持只读取与当前阶段直接相关的章节。

## 4. 首批规范域

| 规范 | 职责 |
|---|---|
| `python-spec` | Python 命名、类型、docstring、异常、模块、异步和 API 设计 |
| `testing-spec` | 测试分层、Mock/Fake、fixture、隔离、覆盖范围和真实测试 |
| `external-services-spec` | 外部客户端、超时、重试、适配器、模型节点和 RAGFlow |
| `security-spec` | 凭据、权限、输入、网络、依赖、敏感日志和危险操作 |
| `documentation-spec` | 文档语言、结构、事实核验、链接和更新要求 |
| `git-spec` | commit、branch、worktree、merge、tag、恢复和脏工作区 |
| `pull-request-spec` | PR 描述、审查、CI 门禁、反馈处理和合并条件 |
| `ci-cd-spec` | Workflow、自动检查、制品、部署环境和回滚 |
| `debug-spec` | 复现、证据收集、假设验证、临时日志和根因修复 |
| `observability-spec` | 日志、指标、Trace、数据流、性能测量和按需 Profiling |
| `architecture-spec` | 组件边界、依赖方向、契约、装配、公共 API 和数据流 |
| `harness-spec` | Agent 的仓库知识、环境、工具、开发、测试、观测、评审和交付闭环 |

边界约定：

- 外部系统的生产访问方式属于 `external-services-spec`。
- 外部系统的 Mock/Fake 设计属于 `testing-spec`。
- 凭据、授权和网络安全边界属于 `security-spec`，不复制到其他规范。
- 本地版本控制操作属于 `git-spec`。
- PR 质量、审查和合并条件属于 `pull-request-spec`。
- Workflow、缓存、CI 门禁实现、制品和部署属于 `ci-cd-spec`。
- 问题定位方法、实验过程和临时诊断信息属于 `debug-spec`。
- 持续日志、指标、Trace、数据流和性能证据属于 `observability-spec`。
- 跨语言组件、依赖方向、Composition Root 和接口契约属于
  `architecture-spec`；Python 中的 Protocol、ABC、`__init__.py`、`__all__`
  和下划线命名实现规则属于 `python-spec`。
- 各领域规则规定“应该怎样做”；`harness-spec` 检查 Agent 是否能够发现、调用和
  验证这些能力，不复制其他规范正文。
- Python docstring 规则属于 `python-spec`；Markdown 和项目文档属于
  `documentation-spec`。

## 5. 任务分类与规范映射

任务通过能力标签映射到一个或多个规范域。映射是多对多关系，不根据单个关键词
机械选择文件。

| 能力标签 | 触发条件 | 读取规范 |
|---|---|---|
| `code.python` | 新增、修改、重构或审查 Python 代码 | `python-spec` |
| `test` | 创建、修改、运行或诊断测试和夹具 | `testing-spec` |
| `integration.external` | 模型、RAGFlow、LangSmith、HTTP API 或其他外部系统 | `external-services-spec` |
| `docs` | README、Markdown、架构、设计、计划或运维文档 | `documentation-spec` |
| `git` | commit、branch、worktree、merge、rebase、tag 或 release | `git-spec` |
| `review.pr` | 创建、更新、审查或合并 PR | `pull-request-spec`、`git-spec` |
| `security` | 凭据、权限、输入、网络、依赖、安全边界或敏感数据 | `security-spec` |
| `ci-cd` | 修改 Workflow、检查门禁、缓存、制品、部署或发布自动化 | `ci-cd-spec` |
| `debug` | 排查 Bug、失败测试、异常、竞态或环境问题 | `debug-spec` |
| `observability` | 修改日志、指标、Trace 或 Profiling | `observability-spec` |
| `performance` | 检测或优化延迟、吞吐、并发、数据库或资源使用 | `observability-spec`、`testing-spec` |
| `architecture` | 新增模块、改变依赖方向、拆分组件或系统边界 | `architecture-spec` |
| `interface` | 新增或修改公共接口、Protocol、ABC、工厂或依赖注入 | `architecture-spec`、`python-spec` |
| `public-api` | 修改 `__init__.py`、`__all__` 或稳定导出 | `architecture-spec`、`python-spec` |
| `data-flow` | 修改跨组件数据转换或副作用路径 | `architecture-spec`、`observability-spec` |
| `harness` | 审查或建设 Agent 仓库工作闭环 | `harness-spec` |
| `tooling` | 新增、移除或评估 Skill、Agent、MCP、LSP 或代码智能工具 | `harness-spec` |
| `agent-design` | 新增或调整可复用 Agent 角色 | `harness-spec`、`architecture-spec` |
| `environment` | 修改初始化、worktree、环境变量或本地服务生命周期 | `harness-spec`、对应语言规范 |
| `developer-experience` | 改进仓库命令入口或 Agent 开发体验 | `harness-spec` |
| `agent-observability` | 让 Agent 获取运行时反馈或工具健康状态 | `harness-spec`、`observability-spec` |

Agent 根据当前阶段的实际操作而非用户措辞或完整任务生命周期识别能力标签。准备
编码时不因未来可能提交 PR 而提前读取 Git、PR 或 CI/CD 规范；准备测试、提交、
创建 PR 或部署时才读取对应领域。任务范围扩大时只增量读取新增命中的规范，不在
任务开始时加载所有潜在规范。

多个领域在当前阶段同时影响同一决策时，可以并行读取；不得把“尽可能并行”解释为
预加载未来阶段可能使用的规范。`security-spec` 只在认证、授权、敏感数据、输入
边界、依赖风险、外部权限或安全审查实际出现时加载，不作为所有外部集成、CI/CD、
可观测性和 Harness 任务的固定伴随文件。

AGENTS.md 集中维护映射关系；各规范文件不得自行定义加载触发条件，避免路由规则
分散和漂移。

## 6. AGENTS.md 职责

### 6.1 用户级 AGENTS.md

`~/.codex/AGENTS.md` 只保留用户习惯和与具体编程语言无关的执行偏好：

- 在任何情况下优先使用简体中文交流和撰写说明。
- 只有代码标识符、变量、方法、类、API、协议字段和文件命名默认使用 English。
- 在不存在依赖、冲突、安全或更高优先级限制时，主动最大化并发工具调用；
  任务能够安全拆分且环境允许时，积极使用多个 subagent。
- 修改前读取真实文件，保持精准变更，完成前使用真实证据验证。
- 环境提供 LSP 时优先用于结构定位；不可用时回退到搜索和直接文件读取。

通用编程风格、测试、集成、安全、文档、Git 和 PR 规则不再保存在用户级
AGENTS.md，而是进入 `~/.agents/specs/`。

### 6.2 项目级 AGENTS.md

项目根 `AGENTS.md` 保留：

- 项目边界和权威事实来源。
- 任务能力标签到 `.spec/` 文件的映射。
- `通用 → 项目` 的读取顺序和项目优先规则。
- 通用链接缺失时的警告降级规则。
- 与当前项目直接相关的最小导航。
- 最小安全内核：不泄露凭据；外部写入和破坏性操作需要授权；默认测试不访问
  真实外部服务。
- 首次最多两个领域、按当前阶段增量读取和 Spec 总量预算。

AGENTS.md 不复制规范正文，不保存长流程、测试矩阵、PR 手册或通用编程风格。
代码、测试、配置、README、CI 和真实命令结果仍然是事实来源，规范文本不能自证
仓库行为。

## 7. Git、软链接与迁移

仓库提交：

```text
AGENTS.md
.spec/*-spec.project.md
.gitignore
```

仓库不提交：

```text
.spec/*-spec.md
```

`.gitignore` 使用十二条精确路径忽略通用软链接，避免宽泛模式误伤未来文件。初始化
或维护操作不得忽略 `*.project.md`。

Windows 创建文件软链接可能需要开发者模式或相应权限。软链接创建失败时，初始化
必须报告失败路径和原因，不得用普通文件副本伪装成功。

迁移到新机器后，即使共享规范和软链接暂时缺失，项目规则仍可读取。Agent 按既定
规则警告后降级，不自动从未知来源生成共享基线。

## 8. 共享基线修改

普通项目 `fix` 授权只允许修改仓库内 AGENTS.md、`*.project.md`、软链接和相关
`.gitignore` 条目，不允许修改 `~/.agents/specs/`。

修改共享基线必须单独获得明确授权。修改前必须：

1. 标明目标是共享文件。
2. 搜索本机引用范围并报告可能受影响的项目。
3. 备份共享源文件和当前项目链接状态。
4. 修改后验证当前项目。
5. 明确报告其他受影响项目尚未验证。

项目特殊需求必须写入 `*.project.md`，不得污染共享基线。

## 9. agents-md-spec 功能扩展

Skill 保留 `audit`、`fix`、`validate` 三种模式。

### 9.1 Audit

联合审查：

- 实际生效的 AGENTS.md 加载链。
- AGENTS.md 中的能力标签和规范映射。
- `.spec/*-spec.project.md`。
- `.spec/*-spec.md` 软链接及用户级源文件。
- 通用与项目规范的职责、冲突、重复和仓库事实一致性。

### 9.2 Fix

在授权范围内：

- 修改项目 AGENTS.md。
- 创建或修改 `*.project.md`。
- 初始化 `.spec/`。
- 创建或修复本机通用规范软链接。
- 维护 `.gitignore` 精确条目。
- 修复任务映射、路径、重复和层级问题。

共享 `~/.agents/specs/` 默认只给建议，获得单独授权后才能修改。

### 9.3 Validate

复验：

- AGENTS.md 加载链和字节预算。
- 映射路径和规范配对。
- 软链接目标和内容可读性。
- 已存在 project 文件的 Git 跟踪状态；不要求每个领域都有 project 文件。
- 通用链接的 Git 忽略状态。
- 通用与项目规则的冲突和优先级。
- 仓库验证命令和修改前后评分。

### 9.4 确定性操作

扩展 `audit_agents.py`，保留现有命令兼容性，并增加：

| 操作 | 职责 |
|---|---|
| `scan-specs` | 输出映射、通用、项目、Git 和链接状态 |
| `init-specs` | 创建项目目录，并只为显式指定的领域创建 project 文件 |
| `link-specs` | 创建项目到用户级事实源的软链接 |
| `check-links` | 检查缺失、断开、错误目标和意外跟踪 |
| `repair-links` | 在明确授权的 fix 中修复链接 |
| `impact` | 修改共享基线前列出本机可能受影响项目 |

不新增独立 manifest 作为规范索引。脚本按固定配对规则发现文件：

```text
.spec/<domain>-spec.project.md
  ↔ .spec/<domain>-spec.md
  ↔ ~/.agents/specs/<domain>-spec.md
```

任务到规范域的映射仍由 AGENTS.md 负责。

`init-specs` 不默认创建十二个 project 文件；没有显式 `--domain` 时只初始化目录，
指定领域时也必须先确认存在真实项目差异。`link-specs` 可以为十二个通用领域建立
完整链接。`init-specs` 不隐式创建或修改 `~/.agents/specs/`。缺少共享基线时先
报告清单；只有用户明确授权初始化共享基线后，才能在独立共享事务中创建对应文件。

## 10. 扩展评分

保持六维 100 分模型和历史权重，但把对象扩展为整个项目规范体系：

| 维度 | 权重 | 联合检查内容 |
|---|---:|---|
| 加载层级与任务路由 | 15 | 加载链、能力标签、路径和读取顺序 |
| 内容准确性与仓库证据 | 20 | AGENTS、通用和项目规范与仓库事实的一致性 |
| 治理能力与规范覆盖 | 20 | 当前项目需要的规范能力 |
| 分层复用与上下文成本 | 15 | 索引、通用、项目之间的职责和重复 |
| 指令可执行性与可验证性 | 15 | 触发条件、命令、链接和成功标准 |
| 冲突、重复与安全风险 | 15 | 跨层冲突、断链、共享修改、凭据和危险规则 |

继续使用 `AGT-###`、`Confirmed/Inferred/Unknown`、严重度、N/A 归一化、
单一根因只扣一次和最低封顶规则。

新增报告状态：

```text
governance_profile: legacy | partial | structured
spec_domains: <count>
linked_base: <valid>/<expected>
tracked_project: <tracked>/<present>
mapping_coverage: <mapped>/<expected>
broken_references: <count>
```

治理形态：

- `legacy`：只有 AGENTS.md，按原模型评分并提供迁移建议，不因没有固定 `.spec/`
  目录机械扣分。
- `structured`：AGENTS.md 已索引完整通用领域，所有实际存在的 project 文件有效，
  按联合模型评分；不要求每个领域都有 project 文件。
- `partial`：存在 `.spec/`，但映射、链接或文件不完整，按实际问题扣分。

新增封顶：

| 问题 | 总分上限 |
|---|---:|
| AGENTS 引用的多数必需规范不存在 | 55 |
| 通用与项目规则存在高优先级直接冲突 | 60 |
| 共享基线包含真实凭据 | 30 |
| 共享基线默认要求破坏性操作 | 40 |
| 项目误提交本机通用链接或共享敏感内容 | 60 |
| 多数通用链接断开且没有降级规则 | 65 |

## 11. 事务、错误处理与回滚

项目内修改继续使用 `agents-md-spec` 事务备份。第一次写入前一次性备份 AGENTS.md、
`.spec/` 目标、`.gitignore` 和目标链接原始状态。

共享基线修改使用独立事务，不能与普通项目 fix 混为隐式授权。失败时：

- 项目修改失败：恢复项目文件、链接和 Git 状态。
- 共享修改失败：恢复共享源文件，再校验当前项目链接内容。
- 软链接失败：保留原状态，不创建普通文件替代品。
- 回滚失败：保留备份并报告 `Critical`，不继续修改。

成功后删除临时备份，不保留任务备份。

## 12. 验证与成功标准

实施完成必须验证：

- AGENTS.md 实际加载链和字节预算正常。
- 十二个通用规范域和任务映射存在。
- 十二个通用链接都指向 `~/.agents/specs/` 中的对应文件。
- 从项目链接读取的内容与用户级源文件一致。
- 所有实际存在的项目规范都有项目差异且由 Git 跟踪。
- `.gitignore` 只忽略十二个通用链接，不忽略实际存在的项目规范。
- Git 差异不包含通用规范正文或软链接。
- 通用链接缺失时，AGENTS.md 明确要求警告降级。
- 默认测试使用 Mock/Fake 模型和外部服务节点。
- 真实外部节点只在明确的真实测试中启用。
- pytest、Ruff 和 Pyright 通过。
- `agents-md-spec` 自身验证和测试通过。
- 修改后重新评分不低于修改前，并解决已确认的高严重度问题。
- 项目 AGENTS、单个规范和典型任务加载量均符合上下文预算。

## 13. 十二类规范的内容决策

### 13.1 Python

通用 Python 工具链固定为：

```text
uv → Python、虚拟环境和 Python 依赖
Ruff → Formatter 和 Lint
Pyright → 官方 npm 版本和静态类型检查
```

- Python 环境和依赖统一使用 `uv`，不直接用系统 Python 或 `pip install`
  修改项目环境。
- Python 修改后依次运行 Ruff Formatter、Ruff Format Check、Ruff Lint、
  Pyright 和相关测试。
- 官方 Pyright 通过 `package.json` 和 `package-lock.json` 固定版本，CI 使用
  `npm ci`，验证使用 `npx --no-install pyright`，不临时下载未知版本。
- Pyright 默认类型检查模式为 `standard`。新增生产代码必须进入 `strict`；
  发生行为、接口或类型结构变化的存量模块应在本次修改中升级为 `strict`。
- `[tool.pyright].strict` 作为过渡覆盖清单，只增不减。全部生产代码迁移后，
  全局模式切换为 `strict` 并删除过渡清单。
- 代码标识符和机器接口使用 English；注释、docstring 和说明默认使用简体中文。
- 项目文件只保存版本、路径、检查范围、package data 和项目兼容性事实，不重复
  通用风格。

LangchainAgent 立即从 mypy 迁移到官方 Pyright 1.1.411，不保留两套主要类型
检查门禁。

### 13.2 Testing

- 测试分为单元测试、Mock/Fake 集成测试、真实集成测试和端到端测试。
- 默认验证只运行确定性的单元测试和 Mock/Fake 集成测试。
- 模型、RAGFlow、LangSmith 和其他外部服务默认不得真实访问。
- 真实集成测试统一使用 `@pytest.mark.real_integration`，默认命令使用
  `-m "not real_integration"` 排除，只有明确授权时运行真实测试。
- Bug 修复先建立稳定失败测试；新功能覆盖正常路径、关键边界和失败路径。

### 13.3 External Services

采用“生产工厂组装 + 显式依赖注入 + 最小 Protocol/必要 ABC”的组合：

- Graph、节点和 Tool 不隐式创建外部依赖。
- composition root 创建真实模型和外部客户端。
- 测试通过相同参数注入 Fake。
- 调用方使用最小 Protocol 描述所需能力。
- 只有多个实现需要共享状态、生命周期、公共实现或运行时实例化约束时才使用
  ABC。
- 不建立全局注册表或隐式真实/Fake 模式开关。
- Fake 缺失时立即失败，不允许自动回退真实服务。

LangchainAgent 将核心 `create_graph` 调整为要求显式传入模型和 RAGFlow Provider，
并提供独立 `create_production_graph(settings)` 作为唯一真实装配入口。

### 13.4 Security

- 普通任务只扫描最终 Git diff 和本次目标文件中的凭据与敏感内容。
- 安全审计、泄漏排查或用户明确要求时扫描整个仓库。
- 默认测试不访问真实网络；真实访问必须在授权范围内并设置超时。
- 不记录凭据、Authorization Header、完整 Prompt、私有文档正文或原始第三方
  错误响应。
- 危险文件系统、Git、外部写入和共享规范修改必须符合明确授权及事务边界。

### 13.5 Documentation

- 面向用户的文档、设计、计划和报告默认使用简体中文，代码/API/路径保留
  English。
- README、AGENTS、`.spec/`、架构文档、设计和实施计划各自保持单一职责。
- 设计和计划实施完成后归档保留，以便追溯；历史文档不作为当前实现权威来源。
- 命令、路径、版本和验证结果必须来自实际文件或真实执行。

### 13.6 Git

- Commit 固定使用 `<action>: <中文描述>`。
- 允许的 action 为 `feat`、`fix`、`refactor`、`test`、`docs`、`style`、
  `perf`、`build`、`ci`、`chore` 和 `revert`。
- `main`、`master` 和 `dev` 均禁止直接 push 或本地 merge。
- 日常任务从 `dev` 创建任务分支，通过 PR 合并回 `dev`。
- 稳定版本通过 release PR 从 `dev` 合并到 `main/master`。
- hotfix 也必须通过分支和 PR，并在合并主分支后同步回 `dev`。
- 创建 worktree 时，相同 Python 和锁文件且没有并发依赖写入风险时复用原 uv
  环境；有冲突风险时创建独立 `.venv`。
- 创建 worktree 时复制已被忽略的 `.env`，不回显、覆盖、暂存或提交其中内容。

### 13.7 Pull Request

- PR 标题同样使用 `<action>: <中文描述>`。
- PR 正文必须包含变更摘要、主要变更、真实验证、风险和未验证范围。
- 进入 `dev` 和 `main/master` 的变更都必须通过 PR、required checks 和有效评审。
- 普通任务 PR 合并到 `dev` 时统一使用 Squash merge。
- release PR 可以使用 Merge commit，保留清晰版本边界。
- Draft PR 可以携带未通过项，完成状态 PR 不得隐藏失败验证。
- hotfix 合并主分支后必须通过 PR 同步到 `dev`。

### 13.8 CI/CD

- PR、受保护分支、手动和定时 Workflow 分别定义用途，不能通过修改触发条件绕过
  门禁。
- Python 使用 `uv sync --locked`，Node 工具使用 `npm ci`；可执行工具版本必须
  固定。
- 独立检查可以并行，安装、构建、发布和部署保持明确依赖顺序。
- 默认 CI 不运行真实外部服务测试，`real_integration` 只在受控手动流程中运行。
- Workflow 使用最小权限，不向不可信 PR 暴露 Secret。
- 发布只使用已经通过 CI 的制品，生产部署需要保护环境、健康检查和回滚方案。
- LangchainAgent 当前只有 CI，没有部署目标；CD 在项目规范中标记为 `N/A`，
  不创建虚假部署流程。

### 13.9 Debug

- 调试遵循“稳定复现 → 收集证据 → 提出假设 → 单变量实验 → 根因修复 →
  回归验证”。
- 优先建立失败测试；不能稳定复现时不根据单次现象直接修改生产代码。
- 日志放在外部调用、状态转换、关键分支、重试、异常转换和并发生命周期边界，
  不在每个函数机械添加。
- 调试期间允许临时日志，任务完成前删除只服务本次定位的输出。
- 不提交临时 `print`、日志文件、无界 sleep、宽泛异常捕获或掩盖失败的重试。
- 调试报告包含症状、根因、关键证据、修改、日志变化、回归测试和未确认范围。

### 13.10 Observability

采用分层组合：

```text
运行时自动插桩 → 通用 HTTP、数据库和框架 Trace
Wrapper/装饰器 → 重复的耗时、状态和错误统计
显式业务埋点 → 数据规模、路由、状态、缓存和领域结果
按需 Profiler → CPU、内存、async 和局部性能瓶颈
```

- 自动插桩负责技术调用广度，不能替代业务语义指标。
- 装饰器只承担统一耗时、状态和错误，不能隐藏复杂控制流。
- 领域指标在掌握含义的边界显式记录，不记录完整 Prompt、私有正文和高基数标签。
- 数据流使用安全 trace/request/thread ID，记录节点、父子 Span、耗时、状态和安全
  计数。
- 性能优化使用相同输入规模、环境、并发、冷/热状态和重复次数进行前后对比，
  不能凭一次运行声称提升。
- 数据库项目按需观察查询延迟、慢查询、连接池、事务、锁等待、吞吐和查询计划；
  LangchainAgent 不直接访问数据库，因此该部分在项目规范中为 `N/A`。
- LangchainAgent 只观测 RAGFlow HTTP 延迟、分页、错误和结果规模，不推断其内部
  数据库瓶颈。
- 可观测性上报失败默认不能破坏核心业务，所有观测方式必须支持关闭、测试和脱敏。

### 13.11 Architecture

- 每个组件明确职责、输入、输出、依赖、错误、生命周期和公开契约。
- 依赖方向为入口/装配层 → 应用层 → 稳定领域契约 → 外部适配器，领域逻辑
  不依赖具体外部 SDK 或启动方式。
- Composition Root 是创建和连接真实依赖的唯一位置，不在业务模块导入时隐式
  创建网络客户端。
- 接口从调用方需要的最小能力出发，输入、输出、失败语义和副作用必须明确。
- 默认使用最小 Protocol；多个实现需要共享行为、状态、生命周期或运行时实例化
  约束时使用 ABC；没有替换需求时允许直接使用具体类型。
- 工厂负责配置验证、具体实现创建和依赖组装，不负责业务决策、隐式 Fake 选择或
  失败时回退真实服务。
- 公共 API 必须有真实使用者、稳定命名、类型、文档、错误契约、测试和兼容性
  说明；破坏性调整需要迁移方案。
- Python 包通过 `__init__.py` 和 `__all__` 显式导出稳定公共 API；内部模块、
  函数、类和变量使用 `_` 前缀，不进入 `__all__`。
- `__init__.py` 不执行网络、配置加载、日志初始化或其他副作用。
- Protocol 默认不使用 `@runtime_checkable`，ABC 只有在提供共享价值时使用。
- 重要数据流明确入口验证、转换、副作用、观测边界和返回路径；跨组件数据流与
  性能 Trace 同时遵循 `observability-spec`。
- 新增顶层子系统、主要依赖方向、外部服务、共享状态、公共 API、持久化或并发
  边界时需要设计说明。
- 当前不单独创建 `interface-design-spec`；多语言 SDK、OpenAPI、GraphQL、
  Protobuf、公共事件或跨服务版本治理出现后再拆分。

### 13.12 Harness

Harness 是使 Agent 能够安全、可重复、可验证地完成仓库任务的一组能力系统，
包括仓库知识、执行入口、开发环境、代码智能、测试反馈、运行时观测、任务编排、
安全边界和持续治理。它负责检查 Agent 是否能够发现、调用和验证其他规范定义的
能力，不复制 Python、测试、调试、可观测性、CI/CD 或 PR 规范正文。

完整闭环为：

```text
理解任务 → 定位事实 → 制定方案 → 隔离开发 → 实现修改 → 运行验证
→ 观察真实行为 → 独立审查 → 交付变更 → 复验 Harness
```

Harness 审查采用四阶段门禁：

1. `audit`：只读审查、评分和建议，不修改仓库或用户环境。
2. `approve`：用户选择允许实施的建议和授权范围。
3. `apply`：由主 Agent 或其他执行 Agent 完成修改；审查 Agent 不参与修改。
4. `validate`：创建新的只读审查 Agent 独立复验，不由修改执行者自证完成。

#### 13.12.1 Harness 能力范围

完整审查覆盖：

- 仓库知识与导航：AGENTS、`.spec/`、架构、事实来源和任务路由。
- 环境与隔离：初始化、锁定依赖、环境变量、worktree、端口、进程和清理。
- 代码智能：文本搜索、Git、LSP、Serena、结构图谱、影响面分析和降级路径。
- 开发与测试：格式、Lint、类型、测试分层、Mock/Fake 和真实集成测试。
- 运行与观测：启动、健康检查、日志、指标、Trace、Profiling 和 UI 反馈。
- Review 与交付：自审、独立审查、CI、PR、反馈循环和合并条件。
- Agent 能力治理：Spec、Skill、临时 Subagent、永久 Agent 定义和 MCP 的适配性。
- 安全与维护：凭据、权限、网络、工具来源、版本、健康检查和定期清理。

工具数量不代表成熟度。只有工具补足了已确认的能力缺口，具备明确触发场景、
健康检查、权限边界、降级路径和收益证据时才计入有效能力。缺少 Serena、MCP 或
专用 Agent 不机械扣分；重复、冲突、失效或权限过大的工具需要扣分。

重复能力按以下顺序选择最小载体：

```text
长期原则 → Spec
稳定重复流程 → Skill
独立上下文、判断或权限 → 临时 Subagent
高频且输出契约稳定的独立角色 → 永久 Agent 定义
仓库与 Agent 都缺少的外部能力 → MCP/LSP/其他 Tool
```

当前不建设 `skill-up-agent`，不读取或分析历史 Session，也不建立经验库。以后只有
经过独立设计和授权，才能增加跨 Session 经验提取能力。

#### 13.12.2 harness-auditor

建立用户级可复用的 `harness-auditor` 角色定义，执行实例按需临时创建，任务结束
后退出，不作为常驻进程。它严格只读，负责：

- 扫描当前仓库与生效规范。
- 运行非破坏性诊断、测试和工具健康检查。
- 判断典型任务是否形成完整反馈链。
- 输出证据、评分、成熟度、能力缺口、优先级、成本和建议。
- 为用户批准的建议生成可派发实施任务和验收条件。

它不得安装 MCP、修改用户级 Codex 配置、创建 Skill 或永久 Agent、启动长期后台
服务、修改仓库文件或自动修复问题。用户批准后，修改由主 Agent、Testing Agent、
Security Agent 或其他明确负责的执行 Agent 完成。修改完成后必须创建新的
`harness-auditor` 实例独立复验。

Harness 审查按需触发：

- 仓库第一次接入 Agent 工作流时运行完整审查。
- 用户明确要求时运行。
- 新增语言、服务、数据库、部署目标或重大架构调整后审查相关维度。
- 同类环境或工具问题连续出现时运行定向审查。
- 新增、移除或大幅修改 Skill、Agent、MCP/LSP 后重新审查。
- Harness 修改完成后强制独立复验。
- 日常小型开发任务不自动运行完整审查。
- 可以按月运行轻量健康检查，但不得自动修改。

`harness-spec` 是低频元治理规范。普通编码、测试、调试、CI、PR 或日常 worktree
操作不得因为它们属于完整开发闭环的一部分而顺带加载 Harness；只有正在审查或
改变 Harness、环境生命周期、Skill、Agent、MCP/LSP 或 Agent 可观测能力时才读取。

支持三种审查范围：

| 模式 | 用途 |
|---|---|
| `quick` | 链接、命令、工具连接、环境和关键入口健康检查 |
| `targeted` | 只审查测试、CI、Serena、观测等指定能力 |
| `full` | 完整评分、任务闭环演练和改进路线图 |

#### 13.12.3 Serena 与 worktree

Windows 上 Serena 默认使用预先启动的 Streamable HTTP 服务。Codex MCP 配置只
连接 URL 并验证服务，不通过 stdio 为每个 Codex 窗口或 Subagent 启动独立 Serena
进程。

项目分配固定基础端口，并为每个并行 worktree 从项目端口段分配独立实例，避免
Serena 读取错误工作副本。每个实例记录项目或 worktree 绝对路径、端口、PID、
Serena 版本和启动时间。生命周期入口至少提供 `start`、`stop`、`status` 和
`doctor`：

- 服务只监听 `127.0.0.1`。
- 启动前检查端口、进程身份和目标工作副本。
- 正确实例已运行时复用；端口被其他程序或其他工作副本占用时明确失败。
- `start` 幂等，`stop` 只终止 PID 与工作副本身份同时匹配的实例。
- Codex 连接失败时明确警告，并降级到可用的 LSP、`rg`、Git 和直接文件读取。
- 不提交 PID、临时状态或运行时日志。
- 固定 Serena 版本，不在每次 Codex 启动时下载或解析浮动版本。
- Dashboard 默认关闭；启用时使用独立端口。

#### 13.12.4 Harness 评分与成熟度

Harness 使用独立的八维 100 分模型，不替代 `agents-md-spec` 的六维治理评分：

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

成熟度等级：

| 等级 | 分数 | 状态 |
|---|---:|---|
| L0 不可执行 | 0–39 | 依赖人工口述，无法稳定建立环境或验证 |
| L1 可开发 | 40–59 | 能修改和运行基础检查，但闭环不稳定 |
| L2 可验证 | 60–74 | 环境、静态检查和默认测试可重复 |
| L3 可观测 | 75–84 | 能运行系统并观察关键行为和数据流 |
| L4 可交付 | 85–94 | 能完成独立审查、CI、PR 和反馈迭代 |
| L5 自维护 | 95–100 | 能持续发现 Harness 漂移并机械治理 |

关键链路失败必须限制最高成熟度：

| 问题 | 上限 |
|---|---|
| 无法从干净环境初始化 | L0 |
| 没有可执行测试或确定性反馈 | L1 |
| 默认测试意外访问真实外部服务 | L1 |
| 无法启动或观察目标系统 | L2 |
| Serena 进程无界增长或项目身份不明确 | L2 |
| 多个 worktree 共用错误 Serena 实例 | L2 |
| 没有独立 Review、CI 门禁或可评审 PR | L3 |
| Harness 修改后没有独立复验 | L4 |
| Harness 漂移完全依赖人工发现 | L4 |
| MCP 可访问敏感资源且无权限边界 | 总分最高 50 |

除总分外，`full` 审查必须报告典型任务的 `pass`、`partial`、`fail` 或
`not_applicable` 状态。至少覆盖功能开发、Bug 修复、重构、外部集成、性能诊断和
PR 交付。`quick` 不更新正式总分，`targeted` 只更新相关维度，只有 `full` 更新
正式成熟度。

每个发现使用 `HAR-###`，并包含维度、证据等级、严重度、证据、影响、扣分、建议、
授权要求、验收标准和建议执行者。同一根因只扣一次；不适用项从分母移除后归一化；
文档声明不能代替真实命令、文件和运行证据。
