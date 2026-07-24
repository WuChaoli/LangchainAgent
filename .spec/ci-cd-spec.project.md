# CI/CD 项目覆盖

## 当前事实

- `.github/workflows/unit-tests.yml` 在 Python 3.11/3.12 上运行 Ruff、mypy、
  codespell 和单元测试。
- `.github/workflows/integration-tests.yml` 由定时或手动触发，在 Python
  3.11/3.12 上运行现有 Fake/Mock 集成测试。
- 两条 workflow 均以 `uv sync --group dev --locked` 安装依赖。

## 不适用项

- 当前没有部署目标、发布制品或 CD workflow，CD 为 `N/A`；不得创建虚假部署
  门禁。
