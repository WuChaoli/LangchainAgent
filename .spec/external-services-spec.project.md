# 外部服务项目覆盖

## 当前事实

- 通义千问通过 DashScope 的 OpenAI 兼容接口接入；RAGFlow 通过项目内
  `RAGFlowClient` 访问 HTTP API。
- LangSmith 是可选观测能力，仓库当前没有项目级初始化代码。
- `src/agent/agents/rag_assistant/factory.py` 中的
  `create_production_graph()` 是唯一 production composition root；核心
  `create_graph()` 只接收显式注入的 ChatModel 与客户端。
- `src/agent/agents/rag_assistant/graph.py` 仅为 LangGraph 发现机制从环境装配
  模块级 `graph`；普通包导入不读取环境。
