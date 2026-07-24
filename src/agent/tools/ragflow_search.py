"""RAGFlow 知识库检索 Tool。"""

from typing import Annotated, Protocol, cast

from langchain.tools import ToolRuntime, tool
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field, field_validator

from agent.integrations.ragflow import RetrievalResult


class RetrievalClient(Protocol):
    """检索 Tool 依赖的最小客户端协议。"""

    async def retrieve(
        self,
        *,
        question: str,
        dataset_ids: tuple[str, ...],
        page: int,
        page_size: int,
        similarity_threshold: float,
        vector_similarity_weight: float,
        top_k: int,
        keyword: bool,
        highlight: bool,
    ) -> RetrievalResult:
        """执行一次知识库检索。"""
        ...


class RAGFlowSearchInput(BaseModel):
    """模型可控制的 RAGFlow 检索参数。"""

    query: str = Field(min_length=1, description="需要检索的问题或关键词")
    dataset_ids: list[str] | None = Field(
        default=None,
        description="要查询的知识库 ID；省略时查询当前会话的全部可用库",
    )
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=8, ge=1, le=20)
    similarity_threshold: float = Field(default=0.2, ge=0, le=1)
    vector_similarity_weight: float = Field(default=0.3, ge=0, le=1)
    top_k: int = Field(default=1024, ge=1, le=4096)
    keyword: bool = False
    highlight: bool = False

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        """拒绝只包含空白的查询。"""
        stripped = value.strip()
        if not stripped:
            raise ValueError("query 不能为空")
        return stripped


def create_ragflow_search_tool(client: RetrievalClient) -> StructuredTool:
    """创建从会话 State 校验知识库范围的异步检索 Tool。"""

    @tool("ragflow_search")
    async def ragflow_search(
        query: Annotated[str, Field(min_length=1)],
        runtime: ToolRuntime,
        dataset_ids: list[str] | None = None,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=20)] = 8,
        similarity_threshold: Annotated[float, Field(ge=0, le=1)] = 0.2,
        vector_similarity_weight: Annotated[float, Field(ge=0, le=1)] = 0.3,
        top_k: Annotated[int, Field(ge=1, le=4096)] = 1024,
        keyword: bool = False,
        highlight: bool = False,
    ) -> dict[str, object]:
        """在一个或多个当前会话可用的 RAGFlow 知识库中检索。"""
        query = query.strip()
        if not query:
            raise ValueError("query 不能为空")
        catalog = runtime.state.get("dataset_catalog", [])
        allowed_ids = tuple(item["id"] for item in catalog)
        if not allowed_ids:
            raise ValueError("当前会话没有可用的知识库")

        selected_ids = (
            tuple(dict.fromkeys(dataset_ids))
            if dataset_ids is not None
            else allowed_ids
        )
        unknown_ids = [
            dataset_id for dataset_id in selected_ids if dataset_id not in allowed_ids
        ]
        if unknown_ids:
            raise ValueError(f"未知的 dataset_id：{', '.join(unknown_ids)}")
        if not selected_ids:
            raise ValueError("dataset_ids 不能为空列表")

        result = await client.retrieve(
            question=query,
            dataset_ids=selected_ids,
            page=page,
            page_size=page_size,
            similarity_threshold=similarity_threshold,
            vector_similarity_weight=vector_similarity_weight,
            top_k=top_k,
            keyword=keyword,
            highlight=highlight,
        )
        return {
            "query": query,
            "searched_dataset_ids": list(selected_ids),
            "total": result.total,
            "chunks": [
                {
                    "content": chunk.content,
                    "similarity": chunk.similarity,
                    "dataset_id": chunk.dataset_id,
                    "document_id": chunk.document_id,
                    "document_name": chunk.document_name,
                }
                for chunk in result.chunks
            ],
        }

    return cast(StructuredTool, ragflow_search)
