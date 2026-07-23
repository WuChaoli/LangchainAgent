"""RAGFlow Assistant 的 LangGraph State。"""

from typing import NotRequired, TypedDict

from langchain.agents import AgentState


class CatalogItem(TypedDict):
    """保存在会话 State 中的知识库目录项。"""

    id: str
    name: str
    description: str


class RagAgentState(AgentState):
    """包含消息历史和会话级知识库目录的 Agent State。"""

    dataset_catalog: NotRequired[list[CatalogItem]]
