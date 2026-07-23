"""聊天模型工厂。"""

from langchain_openai import ChatOpenAI
from pydantic.types import SecretStr

from agent.configuration import Settings


def create_chat_model(settings: Settings) -> ChatOpenAI:
    """创建支持 Tool Calling 的 OpenAI 兼容聊天模型。"""
    return ChatOpenAI(
        model=settings.qwen_model,
        api_key=SecretStr(settings.dashscope_api_key),
        base_url=settings.dashscope_base_url,
        timeout=30.0,
        max_retries=2,
        temperature=0,
    )
