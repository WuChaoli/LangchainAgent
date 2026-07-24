# 架构项目覆盖

- 生产代码位于 `src/agent/`：`agents` 负责编排，`integrations` 封装
  RAGFlow，`models` 创建 ChatModel，`tools` 暴露检索工具，`prompts` 构造
  提示，`middleware` 处理运行时横切逻辑。
- 当前 `graph.py` 是装配入口，向下依赖节点、模型、集成、工具、提示和中间件；
  节点与工具通过最小 Protocol 接收依赖，不得反向依赖 Graph。
- 包级 `__init__.py` 当前未集中公开导出。调整稳定接口前必须搜索现有调用并补充
  兼容性测试。
