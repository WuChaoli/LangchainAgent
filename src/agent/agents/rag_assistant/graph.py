"""为 LangGraph 发现机制暴露生产 RAGFlow Assistant Graph。"""

from agent.agents.rag_assistant.factory import (
    RAGFlowProvider,
    create_graph,
    create_production_graph,
)
from agent.configuration import Settings

__all__ = ["RAGFlowProvider", "create_graph", "create_production_graph", "graph"]


graph = create_production_graph(Settings.from_env())
