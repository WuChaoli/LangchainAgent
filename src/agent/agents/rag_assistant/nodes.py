"""RAGFlow Assistant 的确定性 Graph 节点。"""

from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from agent.agents.rag_assistant.state import CatalogItem, RagAgentState
from agent.integrations.ragflow import DatasetInfo


class DatasetCatalogError(RuntimeError):
    """RAGFlow 知识库目录为空或不可用。"""


class CatalogClient(Protocol):
    """目录加载节点依赖的最小客户端协议。"""

    async def list_datasets(self, page_size: int = 100) -> tuple[DatasetInfo, ...]:
        """返回知识库目录。"""
        ...


def create_dataset_loader(
    client: CatalogClient,
) -> Callable[[RagAgentState], Awaitable[dict[str, Any]]]:
    """创建每个会话只加载一次 RAGFlow 知识库目录的节点。"""

    async def load_dataset_catalog(state: RagAgentState) -> dict[str, Any]:
        if state.get("dataset_catalog"):
            return {}

        datasets = await client.list_datasets()
        catalog: list[CatalogItem] = [
            {
                "id": dataset.id,
                "name": dataset.name,
                "description": dataset.description,
            }
            for dataset in datasets
        ]
        if not catalog:
            raise DatasetCatalogError("RAGFlow 中没有可用的知识库")
        return {"dataset_catalog": catalog}

    return load_dataset_catalog
