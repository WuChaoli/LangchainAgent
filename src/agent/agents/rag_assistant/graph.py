"""RAGFlow Assistant 的 LangGraph 装配入口。"""

from typing import cast

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain.chat_models import BaseChatModel
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agent.agents.rag_assistant.nodes import create_dataset_loader
from agent.agents.rag_assistant.state import RagAgentState
from agent.configuration import Settings
from agent.integrations.ragflow import RAGFlowClient
from agent.middleware.tool_errors import handle_tool_errors
from agent.models.factory import create_chat_model
from agent.prompts.loader import build_agent_prompt
from agent.tools.ragflow_search import create_ragflow_search_tool


@dynamic_prompt
def dataset_prompt(request: ModelRequest) -> str:
    """在每次模型调用前注入当前会话知识库目录。"""
    return build_agent_prompt(cast(RagAgentState, request.state))


def create_graph(
    settings: Settings,
    *,
    client: RAGFlowClient | None = None,
    model: BaseChatModel | None = None,
) -> CompiledStateGraph:
    """装配目录加载节点和 ReAct Agent 子图。"""
    ragflow_client = client or RAGFlowClient(
        base_url=settings.ragflow_base_url,
        api_key=settings.ragflow_api_key,
        timeout_seconds=settings.ragflow_timeout_seconds,
    )
    chat_model = model or create_chat_model(settings)
    search_tool = create_ragflow_search_tool(ragflow_client)
    react_agent = create_agent(
        model=chat_model,
        tools=[search_tool],
        middleware=[dataset_prompt, handle_tool_errors],
        state_schema=RagAgentState,
        name="ragflow_react_agent",
    )

    builder = StateGraph(RagAgentState)
    builder.add_node(
        "load_dataset_catalog",
        RunnableLambda(create_dataset_loader(ragflow_client)),
    )
    builder.add_node("react_agent", react_agent)
    builder.add_edge(START, "load_dataset_catalog")
    builder.add_edge("load_dataset_catalog", "react_agent")
    builder.add_edge("react_agent", END)
    return builder.compile(name="RAGFlow ReAct Agent")


graph = create_graph(Settings.from_env())
