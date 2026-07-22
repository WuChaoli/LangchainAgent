import os

import pytest


# 模块级图在导入时校验配置；测试值不会触发任何真实网络请求。
os.environ.setdefault("DASHSCOPE_API_KEY", "test-key")
os.environ.setdefault("RAGFLOW_BASE_URL", "https://ragflow.invalid")
os.environ.setdefault("RAGFLOW_API_KEY", "test-key")
os.environ.setdefault("RAGFLOW_ALLOWED_DATASET_IDS", "manual")


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"
