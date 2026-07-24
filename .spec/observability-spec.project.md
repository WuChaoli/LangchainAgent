# 可观测性项目覆盖

- 观测范围包括 LangGraph graph/node、tool 调用、模型调用与 RAGFlow HTTP
  请求；LangSmith 仅为可选 Trace 后端。
- 当前直接日志信号只有 Tool 中间件对执行异常的 `logger.exception`；命名的
  Graph 与节点不等于已经配置 Trace 或指标。
- 当前没有数据库，数据库可观测性为 `N/A`。
- 新增信号时不得记录 prompt 正文、凭据、Authorization header 或 RAGFlow
  返回的敏感内容。
