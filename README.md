# RAGFlow 知识库 Agent

该应用使用 LangChain `create_agent` 创建 ReAct Agent，通过 OpenAI 兼容模型接口与 RAGFlow HTTP API 查询知识库。

## 工作流程

1. 新会话首次运行时查询 RAGFlow 知识库目录。
2. 将 RAGFlow 返回的全部目录写入 LangGraph State，并动态插入模型系统提示词。
3. 通义千问根据问题选择一个、多个或全部可用知识库。
4. `ragflow_search` 根据 State 目录校验 dataset ID 后检索 chunks。
5. 通义千问基于检索结果生成最终回答。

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
RAGFLOW_TIMEOUT_SECONDS=30
```

## 安装与启动

```powershell
uv sync --group dev
npm ci
$env:PYTHONUTF8=1
uv run langgraph dev
```

Windows 下设置 `PYTHONUTF8=1` 可避免 LangGraph CLI 输出 Unicode 图标时触发 GBK 编码错误。

`langgraph.json` 中的 Graph 名称为 `rag_assistant`。调用输入采用标准消息格式：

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
npm ci
uv run pytest -q -m "not real_integration"
uv run ruff check src tests
npx --no-install pyright
```

## 项目结构

```text
src/agent/
├─ agents/rag_assistant/   # State、节点和 Graph 装配
├─ tools/                  # 可复用的 LangChain Tools
├─ prompts/                # YAML Prompt 与安全加载器
├─ integrations/           # RAGFlow 等外部服务客户端
├─ middleware/             # Tool 错误等运行时中间件
├─ models/                 # 模型工厂
└─ configuration.py        # 环境配置
```

Prompt 配置在服务启动时加载，修改 `src/agent/prompts/*.yaml` 后需要重启服务。
