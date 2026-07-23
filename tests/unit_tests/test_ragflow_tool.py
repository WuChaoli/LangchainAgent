from typing import Any

import pytest
from langchain.tools import ToolRuntime
from pydantic import ValidationError

from agent.integrations.ragflow import RetrievalResult, RetrievedChunk
from agent.tools.ragflow_search import (
    RAGFlowSearchInput,
    create_ragflow_search_tool,
)


class FakeRetrievalClient:
    def __init__(self) -> None:
        self.retrieve_calls: list[dict[str, Any]] = []

    async def retrieve(self, **kwargs: Any) -> RetrievalResult:
        self.retrieve_calls.append(kwargs)
        return RetrievalResult(
            total=1,
            chunks=(
                RetrievedChunk(
                    content="部署说明",
                    similarity=0.9,
                    dataset_id="manual",
                    document_id="doc-1",
                    document_name="manual.pdf",
                ),
            ),
        )


def make_runtime() -> ToolRuntime:
    return ToolRuntime(
        state={
            "messages": [],
            "dataset_catalog": [
                {"id": "manual", "name": "手册", "description": "部署说明"},
                {"id": "faq", "name": "FAQ", "description": "常见问题"},
            ],
        },
        context=None,
        config={},
        stream_writer=lambda value: None,
        tool_call_id="call-1",
        store=None,
        tools=[],
    )


async def call_tool(
    client: FakeRetrievalClient, dataset_ids: list[str] | None
) -> dict[str, Any]:
    search_tool = create_ragflow_search_tool(client)
    assert search_tool.coroutine is not None
    return await search_tool.coroutine(
        query="如何部署？",
        dataset_ids=dataset_ids,
        page=1,
        page_size=8,
        similarity_threshold=0.2,
        vector_similarity_weight=0.3,
        top_k=1024,
        keyword=False,
        highlight=False,
        runtime=make_runtime(),
    )


@pytest.mark.anyio
async def test_search_uses_all_catalog_ids_when_omitted() -> None:
    client = FakeRetrievalClient()

    await call_tool(client, dataset_ids=None)

    assert client.retrieve_calls[0]["dataset_ids"] == ("manual", "faq")


@pytest.mark.anyio
async def test_search_accepts_selected_catalog_ids() -> None:
    client = FakeRetrievalClient()

    result = await call_tool(client, dataset_ids=["manual"])

    assert client.retrieve_calls[0]["dataset_ids"] == ("manual",)
    assert result["chunks"][0] == {
        "content": "部署说明",
        "similarity": 0.9,
        "dataset_id": "manual",
        "document_id": "doc-1",
        "document_name": "manual.pdf",
    }


@pytest.mark.anyio
async def test_search_rejects_unknown_id_before_http_call() -> None:
    client = FakeRetrievalClient()

    with pytest.raises(ValueError, match="unknown"):
        await call_tool(client, dataset_ids=["unknown"])

    assert client.retrieve_calls == []


def test_search_input_rejects_invalid_values() -> None:
    with pytest.raises(ValidationError):
        RAGFlowSearchInput(query="", page_size=21, top_k=0)
