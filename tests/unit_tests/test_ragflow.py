import json

import httpx
import pytest

from agent.integrations.ragflow import RAGFlowClient, RAGFlowError


def make_client(transport: httpx.AsyncBaseTransport) -> RAGFlowClient:
    return RAGFlowClient(
        base_url="https://ragflow.example",
        api_key="ragflow-key",
        timeout_seconds=3,
        transport=transport,
    )


@pytest.mark.anyio
async def test_list_datasets_paginates_and_normalizes() -> None:
    responses = [
        {
            "code": 0,
            "data": [{"id": "a", "name": "A", "description": None}],
            "total_datasets": 2,
        },
        {
            "code": 0,
            "data": [{"id": "b", "name": "B", "description": "B docs"}],
            "total_datasets": 2,
        },
    ]
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=responses.pop(0))

    result = await make_client(httpx.MockTransport(handler)).list_datasets(page_size=1)

    assert [item.id for item in result] == ["a", "b"]
    assert result[0].description == ""
    assert [request.url.params["page"] for request in requests] == ["1", "2"]
    assert requests[0].headers["Authorization"] == "Bearer ragflow-key"


@pytest.mark.anyio
async def test_retrieve_posts_supported_parameters() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "code": 0,
                "data": {
                    "total": 1,
                    "chunks": [
                        {
                            "content": "text",
                            "similarity": 0.8,
                            "dataset_id": "kb",
                            "document_id": "doc",
                            "document_keyword": "manual.pdf",
                        }
                    ],
                },
            },
        )

    result = await make_client(httpx.MockTransport(handler)).retrieve(
        question="deploy",
        dataset_ids=("kb",),
        page=1,
        page_size=8,
        similarity_threshold=0.2,
        vector_similarity_weight=0.3,
        top_k=1024,
        keyword=False,
        highlight=False,
    )

    assert captured == {
        "question": "deploy",
        "dataset_ids": ["kb"],
        "page": 1,
        "page_size": 8,
        "similarity_threshold": 0.2,
        "vector_similarity_weight": 0.3,
        "top_k": 1024,
        "keyword": False,
        "highlight": False,
    }
    assert result.total == 1
    assert result.chunks[0].dataset_id == "kb"
    assert result.chunks[0].document_name == "manual.pdf"


@pytest.mark.anyio
async def test_nonzero_ragflow_code_hides_upstream_message() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200, json={"code": 102, "message": "secret body"}
        )
    )

    with pytest.raises(RAGFlowError, match="RAGFlow 请求失败") as exc_info:
        await make_client(transport).list_datasets()

    assert "secret body" not in str(exc_info.value)


@pytest.mark.anyio
async def test_http_error_hides_internal_url() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(500, text="internal stack")
    )

    with pytest.raises(RAGFlowError, match="RAGFlow 服务暂不可用") as exc_info:
        await make_client(transport).list_datasets()

    assert "ragflow.example" not in str(exc_info.value)
    assert "internal stack" not in str(exc_info.value)
