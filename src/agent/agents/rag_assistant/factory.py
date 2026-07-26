"""RAGFlow Assistant 的无副作用 Graph 工厂。"""

from collections.abc import Sequence
from typing import Protocol, TypeAlias, cast

import langchain.agents as langchain_agents
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain.chat_models import BaseChatModel
from langchain_core.runnables import RunnableLambda
from langgraph.graph import (  # pyright: ignore[reportMissingTypeStubs]
    END,
    START,
    StateGraph,
)
from langgraph.graph.state import (  # pyright: ignore[reportMissingTypeStubs]
    CompiledStateGraph,
)

from agent.agents.rag_assistant.nodes import CatalogClient, create_dataset_loader
from agent.agents.rag_assistant.state import RagAgentState
from agent.configuration import Settings
from agent.integrations.ragflow import RAGFlowClient
from agent.middleware.tool_errors import handle_tool_errors
from agent.models.factory import create_chat_model
from agent.prompts.loader import build_agent_prompt
from agent.tools.ragflow_search import RetrievalClient, create_ragflow_search_tool

RagAgentGraph: TypeAlias = CompiledStateGraph[
    RagAgentState,
    None,
    RagAgentState,
    RagAgentState,
]


class RAGFlowProvider(CatalogClient, RetrievalClient, Protocol):
    """Graph 所需的目录加载与文档检索客户端能力。"""


class _AgentFactory(Protocol):
    """项目所使用的 LangChain Agent 工厂最小类型接口。"""

    def __call__(
        self,
        *,
        model: BaseChatModel,
        tools: Sequence[object],
        middleware: Sequence[object],
        state_schema: type[RagAgentState],
        name: str,
    ) -> object:
        """创建可作为 LangGraph 节点使用的 Agent。"""
        ...


class _RagGraphBuilder(Protocol):
    """项目实际使用的 StateGraph 构建能力。"""

    def add_node(self, node: str, action: object) -> object:
        """注册 Graph 节点。"""
        ...

    def add_edge(self, start_key: str, end_key: str) -> object:
        """注册 Graph 边。"""
        ...

    def compile(self, *, name: str) -> RagAgentGraph:
        """编译 Graph。"""
        ...


@dynamic_prompt
def dataset_prompt(request: ModelRequest) -> str:
    """在每次模型调用前注入当前会话知识库目录。"""
    return build_agent_prompt(cast(RagAgentState, request.state))


def create_graph(
    *,
    model: BaseChatModel,
    client: RAGFlowProvider,
) -> RagAgentGraph:
    """使用显式注入的模型和 RAGFlow 客户端创建核心 Graph。

    Args:
        model: 支持工具调用的聊天模型。
        client: 同时提供目录加载和文档检索能力的 RAGFlow 客户端。

    Returns:
        已编译、可直接调用的 RAGFlow ReAct Graph。
    """
    search_tool = create_ragflow_search_tool(client)
    agent_factory = cast(
        _AgentFactory,
        getattr(langchain_agents, "create_agent"),
    )
    react_agent = agent_factory(
        model=model,
        tools=[search_tool],
        middleware=[dataset_prompt, handle_tool_errors],
        state_schema=RagAgentState,
        name="ragflow_react_agent",
    )

    builder = cast(_RagGraphBuilder, StateGraph(RagAgentState))
    builder.add_node(
        "load_dataset_catalog",
        RunnableLambda(create_dataset_loader(client)),
    )
    builder.add_node("react_agent", react_agent)
    builder.add_edge(START, "load_dataset_catalog")
    builder.add_edge("load_dataset_catalog", "react_agent")
    builder.add_edge("react_agent", END)
    return builder.compile(name="RAGFlow ReAct Agent")


def create_production_graph(settings: Settings) -> RagAgentGraph:
    """使用生产 Settings 创建包含真实外部依赖的 Graph。

    Args:
        settings: 已校验的生产环境配置。

    Returns:
        使用 DashScope 模型和 RAGFlow HTTP 客户端的已编译 Graph。
    """
    model = create_chat_model(settings)
    client = RAGFlowClient(
        base_url=settings.ragflow_base_url,
        api_key=settings.ragflow_api_key,
        timeout_seconds=settings.ragflow_timeout_seconds,
    )
    return create_graph(model=model, client=client)
