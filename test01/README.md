# RAGFlow 知识库 Agent

该应用使用 LangChain `create_agent` 创建 ReAct Agent，以通义千问作为推理模型，并通过 RAGFlow HTTP API 查询允许的知识库。

## 工作流程

1. 新会话首次运行时查询 RAGFlow 知识库目录。
2. 使用 `RAGFLOW_ALLOWED_DATASET_IDS` 过滤允许暴露的知识库。
3. 将目录写入 LangGraph State，并动态插入模型系统提示词。
4. 通义千问根据问题选择一个、多个或全部允许的知识库。
5. `ragflow_search` 校验 dataset ID 后检索 chunks。
6. 通义千问基于检索结果生成最终回答。

同一 LangGraph thread 会复用 State 中的知识库目录；新 thread 会重新加载目录。

## 配置

复制示例配置：

```powershell
Copy-Item .env.example .env
```

填写以下环境变量：

```text
DASHSCOPE_API_KEY=your-dashscope-key
QWEN_MODEL=qwen-plus
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1

RAGFLOW_BASE_URL=http://your-ragflow-host
RAGFLOW_API_KEY=your-ragflow-key
RAGFLOW_ALLOWED_DATASET_IDS=dataset-id-1,dataset-id-2
RAGFLOW_TIMEOUT_SECONDS=30
```

`RAGFLOW_ALLOWED_DATASET_IDS` 必须显式配置。为空时应用会拒绝启动知识库会话，不会自动暴露全部知识库。

## 安装与启动

```powershell
uv sync --group dev
uv run langgraph dev
```

`langgraph.json` 中的 Agent 名称为 `agent`。调用输入采用标准消息格式：

```json
{
  "messages": [
    {
      "role": "user",
      "content": "产品如何部署？"
    }
  ]
}
```

## 测试

默认测试全部使用 HTTP Mock 和伪造 ChatModel，不访问真实的通义千问、RAGFlow 或 LangSmith：

```powershell
uv run pytest -q
uv run ruff check src tests
uv run mypy src
```
