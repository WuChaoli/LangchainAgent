# CI/CD 项目覆盖

## 当前事实

- `.github/workflows/unit-tests.yml` 在 Python 3.11/3.12 上运行 Ruff format、
  Ruff lint、Pyright 1.1.411、codespell 和完整离线测试。
- `.github/workflows/integration-tests.yml` 由定时或手动触发，在 Python
  3.11/3.12 上运行现有 Fake/Mock 集成测试。
- 两条 workflow 均使用 Node.js 24、`uv sync --locked` 与 `npm ci`，并以
  `pytest -m "not real_integration"` 排除真实外部服务测试。
- workflow 权限仅为 `contents: read`，不注入通义千问、RAGFlow 或 LangSmith
  凭据。

## 不适用项

- 当前没有部署目标、发布制品或 CD workflow，CD 为 `N/A`；不得创建虚假部署
  门禁。
