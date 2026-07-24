import asyncio
import importlib
import sys
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import (
    FakeMessagesListChatModel,
)
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

import agent.agents.rag_assistant as rag_assistant
import agent.agents.rag_assistant.factory as rag_assistant_factory
from agent.agents.rag_assistant import create_graph
from agent.agents.rag_assistant.state import RagAgentState
from agent.configuration import Settings
from agent.integrations.ragflow import (
    DatasetInfo,
    RetrievalResult,
    RetrievedChunk,
)


class ToolCallingChatModel(FakeMessagesListChatModel):
    def bind_tools(self, tools: Any, **kwargs: Any) -> "ToolCallingChatModel":
        return self


class FakeRAGFlowClient:
    def __init__(self) -> None:
        self.list_calls = 0
        self.retrieve_calls: list[dict[str, Any]] = []

    async def list_datasets(self, page_size: int = 100) -> tuple[DatasetInfo, ...]:
        self.list_calls += 1
        return (DatasetInfo(id="manual", name="运维手册", description="部署说明"),)

    async def retrieve(self, **kwargs: Any) -> RetrievalResult:
        self.retrieve_calls.append(kwargs)
        return RetrievalResult(
            total=1,
            chunks=(
                RetrievedChunk(
                    content="先安装依赖，再启动服务。",
                    similarity=0.9,
                    dataset_id="manual",
                    document_id="doc-1",
                    document_name="manual.pdf",
                ),
            ),
        )


class ConcurrentFakeRAGFlowClient(FakeRAGFlowClient):
    def __init__(self) -> None:
        super().__init__()
        self.active_calls = 0
        self.maximum_active_calls = 0

    async def retrieve(self, **kwargs: Any) -> RetrievalResult:
        self.active_calls += 1
        self.maximum_active_calls = max(
            self.maximum_active_calls,
            self.active_calls,
        )
        try:
            await asyncio.sleep(0.05)
            return await super().retrieve(**kwargs)
        finally:
            self.active_calls -= 1


def make_settings() -> Settings:
    return Settings(
        dashscope_api_key="test-key",
        qwen_model="qwen-plus",
        dashscope_base_url="https://dashscope.invalid/v1",
        ragflow_base_url="https://ragflow.invalid",
        ragflow_api_key="test-key",
        ragflow_timeout_seconds=3,
    )


def test_create_graph_requires_only_injected_dependencies() -> None:
    model = ToolCallingChatModel(responses=[])
    client = FakeRAGFlowClient()

    graph = create_graph(model=model, client=client)

    assert graph.name == "RAGFlow ReAct Agent"


def test_create_graph_requires_model_and_client_at_python_boundary() -> None:
    with pytest.raises(TypeError) as error_info:
        create_graph()  # type: ignore[call-arg]

    error_message = str(error_info.value)
    assert "model" in error_message
    assert "client" in error_message


def test_package_exports_factories_without_reading_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_environment_is_read() -> Settings:
        raise AssertionError("包导入不应读取环境配置")

    monkeypatch.setattr(Settings, "from_env", fail_if_environment_is_read)
    sys.modules.pop("agent.agents.rag_assistant.graph", None)
    package = importlib.reload(rag_assistant)

    assert hasattr(package, "create_graph")
    assert hasattr(package, "create_production_graph")
    assert "agent.agents.rag_assistant.graph" not in sys.modules


def test_create_production_graph_wires_settings_dependencies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = make_settings()
    model = object()
    client = object()
    expected_graph = object()
    client_arguments: dict[str, object] = {}
    graph_arguments: dict[str, object] = {}

    def fake_create_chat_model(received_settings: Settings) -> object:
        assert received_settings is settings
        return model

    def fake_ragflow_client(**kwargs: object) -> object:
        client_arguments.update(kwargs)
        return client

    def fake_create_graph(*, model: object, client: object) -> object:
        graph_arguments.update(model=model, client=client)
        return expected_graph

    monkeypatch.setattr(
        rag_assistant_factory,
        "create_chat_model",
        fake_create_chat_model,
    )
    monkeypatch.setattr(rag_assistant_factory, "RAGFlowClient", fake_ragflow_client)
    monkeypatch.setattr(rag_assistant_factory, "create_graph", fake_create_graph)

    graph = rag_assistant_factory.create_production_graph(settings)

    assert graph is expected_graph
    assert client_arguments == {
        "base_url": settings.ragflow_base_url,
        "api_key": settings.ragflow_api_key,
        "timeout_seconds": settings.ragflow_timeout_seconds,
    }
    assert graph_arguments == {"model": model, "client": client}


def test_graph_discovery_delegates_once_to_production_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = make_settings()
    expected_graph = object()
    production_calls: list[Settings] = []

    def fake_from_env(cls: type[Settings]) -> Settings:
        assert cls is Settings
        return settings

    def fake_create_production_graph(received_settings: Settings) -> object:
        production_calls.append(received_settings)
        return expected_graph

    monkeypatch.setattr(Settings, "from_env", classmethod(fake_from_env))
    monkeypatch.setattr(
        rag_assistant_factory,
        "create_production_graph",
        fake_create_production_graph,
    )
    sys.modules.pop("agent.agents.rag_assistant.graph", None)

    graph_module = importlib.import_module("agent.agents.rag_assistant.graph")

    assert graph_module.graph is expected_graph
    assert production_calls == [settings]


@pytest.mark.anyio
async def test_graph_loads_catalog_runs_tool_and_answers() -> None:
    model = ToolCallingChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "ragflow_search",
                        "args": {
                            "query": "产品如何部署？",
                            "dataset_ids": ["manual"],
                        },
                        "id": "call-1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content="根据运维手册，部署步骤如下。"),
        ]
    )
    client = FakeRAGFlowClient()
    graph = create_graph(client=client, model=model)

    result = await graph.ainvoke(
        RagAgentState(messages=[HumanMessage(content="产品如何部署？")])
    )

    assert result["dataset_catalog"][0]["id"] == "manual"
    assert result["messages"][-1].content == "根据运维手册，部署步骤如下。"
    assert client.retrieve_calls[0]["dataset_ids"] == ("manual",)
    assert client.list_calls == 1


@pytest.mark.anyio
async def test_graph_returns_recoverable_error_for_unknown_dataset() -> None:
    model = ToolCallingChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "ragflow_search",
                        "args": {
                            "query": "产品如何部署？",
                            "dataset_ids": ["unknown"],
                        },
                        "id": "call-invalid",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content="我会根据可用目录重新选择知识库。"),
        ]
    )
    client = FakeRAGFlowClient()
    graph = create_graph(client=client, model=model)

    result = await graph.ainvoke(
        RagAgentState(messages=[HumanMessage(content="产品如何部署？")])
    )

    tool_messages = [
        message for message in result["messages"] if isinstance(message, ToolMessage)
    ]
    assert "未知的 dataset_id：unknown" in tool_messages[0].content
    assert client.retrieve_calls == []


@pytest.mark.anyio
async def test_graph_executes_same_turn_tool_calls_concurrently() -> None:
    model = ToolCallingChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "ragflow_search",
                        "args": {"query": query, "dataset_ids": ["manual"]},
                        "id": f"call-{index}",
                        "type": "tool_call",
                    }
                    for index, query in enumerate(
                        ["安装", "配置", "启动"],
                        start=1,
                    )
                ],
            ),
            AIMessage(content="已综合三个检索方向。"),
        ]
    )
    client = ConcurrentFakeRAGFlowClient()
    graph = create_graph(client=client, model=model)

    result = await graph.ainvoke(
        RagAgentState(messages=[HumanMessage(content="如何安装、配置和启动？")])
    )

    assert client.maximum_active_calls == 3
    assert [call["question"] for call in client.retrieve_calls] == [
        "安装",
        "配置",
        "启动",
    ]
    assert result["messages"][-1].content == "已综合三个检索方向。"
