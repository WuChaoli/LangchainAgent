"""应用环境配置。"""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigurationError(ValueError):
    """配置缺失或格式不正确。"""


def _required_environment(name: str) -> str:
    """读取必填环境变量，错误消息不包含敏感值。"""
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigurationError(f"缺少必要配置：{name}")
    return value


@dataclass(frozen=True)
class Settings:
    """运行 Agent 所需的不可变配置。"""

    dashscope_api_key: str
    qwen_model: str
    dashscope_base_url: str
    ragflow_base_url: str
    ragflow_api_key: str
    ragflow_timeout_seconds: float

    @classmethod
    def from_env(cls) -> Settings:
        """从环境变量创建并校验配置。"""
        try:
            timeout_seconds = float(os.getenv("RAGFLOW_TIMEOUT_SECONDS", "30"))
        except ValueError as error:
            raise ConfigurationError("RAGFLOW_TIMEOUT_SECONDS 必须是数字") from error
        if timeout_seconds <= 0:
            raise ConfigurationError("RAGFLOW_TIMEOUT_SECONDS 必须大于 0")

        return cls(
            dashscope_api_key=_required_environment("DASHSCOPE_API_KEY"),
            qwen_model=os.getenv("QWEN_MODEL", "qwen-plus").strip() or "qwen-plus",
            dashscope_base_url=os.getenv(
                "DASHSCOPE_BASE_URL",
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
            ).rstrip("/"),
            ragflow_base_url=_required_environment("RAGFLOW_BASE_URL").rstrip("/"),
            ragflow_api_key=_required_environment("RAGFLOW_API_KEY"),
            ragflow_timeout_seconds=timeout_seconds,
        )
