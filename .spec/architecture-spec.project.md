# 架构项目覆盖

- 生产代码位于 `src/agent/`：`agents` 负责编排，`integrations` 封装
  RAGFlow，`models` 创建 ChatModel，`tools` 暴露检索工具，`prompts` 构造
  提示，`middleware` 处理运行时横切逻辑。
- `agents/rag_assistant/factory.py` 是装配核心：`create_graph()` 只接收显式
  注入的 ChatModel 与客户端，`create_production_graph()` 才根据 `Settings`
  创建真实模型和 RAGFlow HTTP 客户端。
- `agents/rag_assistant/graph.py` 只服务 LangGraph 发现机制；导入
  `agent.agents.rag_assistant` 不读取环境或创建生产 Graph。
- 节点与 Tool 通过最小 Protocol 接收目录和检索能力，不得反向依赖 Graph 或具体
  HTTP 客户端。
- `agent.agents.rag_assistant` 公开核心与生产工厂。调整稳定接口前必须搜索现有
  调用并补充兼容性测试。
