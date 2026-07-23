"""Tool 调用错误处理中间件。"""

import logging
from typing import Any

from langchain.agents.middleware import wrap_tool_call
from langchain.messages import ToolMessage

logger = logging.getLogger(__name__)


@wrap_tool_call
async def handle_tool_errors(request: Any, handler: Any) -> ToolMessage:
    """把 Tool 执行错误转换为不泄露内部信息的消息。"""
    try:
        return await handler(request)
    except ValueError as error:
        return ToolMessage(
            content=f"知识库查询参数无效：{str(error)[:300]}",
            tool_call_id=request.tool_call["id"],
        )
    except Exception:
        logger.exception("RAGFlow tool execution failed")
        return ToolMessage(
            content="知识库查询失败，请检查参数或稍后重试。",
            tool_call_id=request.tool_call["id"],
        )
