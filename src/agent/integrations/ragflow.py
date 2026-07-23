"""RAGFlow HTTP 检索客户端。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


class RAGFlowError(RuntimeError):
    """RAGFlow 请求或响应协议错误。"""


@dataclass(frozen=True)
class DatasetInfo:
    """提供给 Agent 的知识库目录项。"""

    id: str
    name: str
    description: str


@dataclass(frozen=True)
class RetrievedChunk:
    """归一化后的知识库文本片段。"""

    content: str
    similarity: float
    dataset_id: str
    document_id: str
    document_name: str


@dataclass(frozen=True)
class RetrievalResult:
    """一次 RAGFlow 检索结果。"""

    total: int
    chunks: tuple[RetrievedChunk, ...]


class RAGFlowClient:
    """使用 RAGFlow HTTP API 加载目录并检索 chunks。"""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        timeout_seconds: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """保存连接参数；请求期间不会记录密钥。"""
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    async def list_datasets(self, page_size: int = 100) -> tuple[DatasetInfo, ...]:
        """分页返回全部知识库的精简目录。"""
        datasets: list[DatasetInfo] = []
        page = 1
        async with self._http_client() as client:
            while True:
                payload = await self._request_json(
                    client,
                    "GET",
                    "/api/v1/datasets",
                    params={"page": page, "page_size": page_size},
                )
                raw_data = payload.get("data")
                if not isinstance(raw_data, list):
                    raise RAGFlowError("RAGFlow 返回了无效的知识库目录")
                datasets.extend(self._parse_dataset(item) for item in raw_data)

                total = payload.get("total_datasets")
                if not isinstance(total, int):
                    total = len(datasets)
                if len(datasets) >= total or not raw_data:
                    return tuple(datasets)
                page += 1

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
        """从指定知识库检索相关文本片段。"""
        request_body = {
            "question": question,
            "dataset_ids": list(dataset_ids),
            "page": page,
            "page_size": page_size,
            "similarity_threshold": similarity_threshold,
            "vector_similarity_weight": vector_similarity_weight,
            "top_k": top_k,
            "keyword": keyword,
            "highlight": highlight,
        }
        async with self._http_client() as client:
            payload = await self._request_json(
                client, "POST", "/api/v1/retrieval", json=request_body
            )

        raw_data = payload.get("data")
        if not isinstance(raw_data, dict):
            raise RAGFlowError("RAGFlow 返回了无效的检索结果")
        raw_chunks = raw_data.get("chunks")
        if not isinstance(raw_chunks, list):
            raise RAGFlowError("RAGFlow 返回了无效的检索结果")
        total = raw_data.get("total", len(raw_chunks))
        if not isinstance(total, int):
            raise RAGFlowError("RAGFlow 返回了无效的检索结果")
        return RetrievalResult(
            total=total,
            chunks=tuple(self._parse_chunk(item) for item in raw_chunks),
        )

    def _http_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self._base_url,
            headers={"Authorization": f"Bearer {self._api_key}"},
            timeout=self._timeout_seconds,
            transport=self._transport,
        )

    @staticmethod
    async def _request_json(
        client: httpx.AsyncClient,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        try:
            response = await client.request(method, path, **kwargs)
        except httpx.TimeoutException as error:
            raise RAGFlowError("RAGFlow 请求超时") from error
        except httpx.HTTPError as error:
            raise RAGFlowError("RAGFlow 服务暂不可用") from error

        if response.status_code in {401, 403}:
            raise RAGFlowError("RAGFlow 认证配置无效")
        if response.is_error:
            raise RAGFlowError("RAGFlow 服务暂不可用")
        try:
            payload = response.json()
        except ValueError as error:
            raise RAGFlowError("RAGFlow 返回了无效的 JSON") from error
        if not isinstance(payload, dict) or payload.get("code") != 0:
            raise RAGFlowError("RAGFlow 请求失败")
        return payload

    @staticmethod
    def _parse_dataset(raw_item: object) -> DatasetInfo:
        if not isinstance(raw_item, dict):
            raise RAGFlowError("RAGFlow 返回了无效的知识库目录")
        dataset_id = raw_item.get("id")
        name = raw_item.get("name")
        description = raw_item.get("description")
        if not isinstance(dataset_id, str) or not isinstance(name, str):
            raise RAGFlowError("RAGFlow 返回了无效的知识库目录")
        return DatasetInfo(
            id=dataset_id,
            name=name,
            description=description if isinstance(description, str) else "",
        )

    @staticmethod
    def _parse_chunk(raw_item: object) -> RetrievedChunk:
        if not isinstance(raw_item, dict):
            raise RAGFlowError("RAGFlow 返回了无效的检索结果")
        required_strings = {
            "content": raw_item.get("content"),
            "dataset_id": raw_item.get("dataset_id", raw_item.get("kb_id")),
            "document_id": raw_item.get("document_id"),
            "document_name": raw_item.get("document_keyword", ""),
        }
        if not all(isinstance(value, str) for value in required_strings.values()):
            raise RAGFlowError("RAGFlow 返回了无效的检索结果")
        similarity = raw_item.get("similarity")
        if not isinstance(similarity, int | float):
            raise RAGFlowError("RAGFlow 返回了无效的检索结果")
        return RetrievedChunk(
            content=required_strings["content"],
            similarity=float(similarity),
            dataset_id=required_strings["dataset_id"],
            document_id=required_strings["document_id"],
            document_name=required_strings["document_name"],
        )
