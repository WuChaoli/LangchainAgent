# 外部服务项目覆盖

## 当前事实

- 通义千问通过 DashScope 的 OpenAI 兼容接口接入；RAGFlow 通过项目内
  `RAGFlowClient` 访问 HTTP API。
- LangSmith 是可选观测能力，仓库当前没有项目级初始化代码。
- `src/agent/agents/rag_assistant/graph.py` 目前仍在缺少显式依赖时创建真实
  ChatModel 与 RAGFlow client，并在模块导入时从环境装配 `graph`。

## 后续计划

- Phase 4 才会建立唯一的 production composition root，并让核心
  `create_graph` 只接收显式依赖；完成前不得把该装配边界写成当前事实。
