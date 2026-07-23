"""安全加载并渲染 YAML Prompt。"""

import html
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import BaseModel, ConfigDict


class PromptConfig(BaseModel):
    """RAG Assistant Prompt 的静态配置。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    version: int
    introduction: str
    catalog_instruction: str
    parallel_search_policy: str
    empty_result_instruction: str


@cache
def load_prompt(name: str) -> PromptConfig:
    """从包内 YAML 文件加载并校验 Prompt。"""
    prompt_path = Path(__file__).with_name(f"{name}.yaml")
    with prompt_path.open(encoding="utf-8") as prompt_file:
        raw_config = yaml.safe_load(prompt_file)
    return PromptConfig.model_validate(raw_config)


def _sanitize_catalog_text(value: str, maximum_length: int) -> str:
    """压平外部目录文本并限制注入提示词的长度。"""
    normalized = " ".join(value.split())[:maximum_length]
    return html.escape(normalized, quote=True)


def build_agent_prompt(state: Mapping[str, Any]) -> str:
    """使用 State 目录和 YAML 配置生成系统提示词。"""
    prompt = load_prompt("rag_assistant")
    catalog = cast(list[dict[str, str]], state.get("dataset_catalog", []))
    entries = "\n".join(
        (
            f"- id: {_sanitize_catalog_text(item['id'], 128)}\n"
            f"  name: {_sanitize_catalog_text(item['name'], 200)}\n"
            f"  description: {_sanitize_catalog_text(item['description'], 300)}"
        )
        for item in catalog
    )
    return (
        f"{prompt.introduction.strip()}\n\n"
        "<knowledge_base_catalog>\n"
        f"{entries}\n"
        "</knowledge_base_catalog>\n\n"
        f"{prompt.catalog_instruction.strip()}\n\n"
        f"{prompt.parallel_search_policy.strip()}\n\n"
        f"{prompt.empty_result_instruction.strip()}"
    )
