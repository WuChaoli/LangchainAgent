# 测试项目覆盖

## 当前事实

- 单元测试位于 `tests/unit_tests/`，集成测试位于
  `tests/integration_tests/`。
- 默认测试使用伪造 ChatModel、Fake RAGFlow client 和
  `httpx.MockTransport`，不访问通义千问、RAGFlow 或 LangSmith。
- pytest 已注册 `real_integration` marker；本地默认验证与 CI 使用
  `pytest -m "not real_integration"` 显式排除真实外部服务测试。
- 当前仓库没有 `real_integration` 测试，真实服务层为 `N/A`；不得用 Fake/Mock
  测试冒充真实凭据验证，也不得为满足数量而添加占位测试。
