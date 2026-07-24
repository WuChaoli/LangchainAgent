# 测试项目覆盖

## 当前事实

- 单元测试位于 `tests/unit_tests/`，集成测试位于
  `tests/integration_tests/`。
- 默认测试使用伪造 ChatModel、Fake RAGFlow client 和
  `httpx.MockTransport`，不访问通义千问、RAGFlow 或 LangSmith。
- 当前 pytest 配置尚未注册真实集成测试 marker。

## 后续计划

- Phase 4 才会注册 `real_integration` 并让默认命令显式排除真实外部服务测试；
  迁移完成前不得声称该 marker 已生效。
