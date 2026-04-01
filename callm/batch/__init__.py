"""
Batch API 模块

提供阿里云百炼 Batch API 支持，成本仅为实时调用的 50%

使用示例:
    from callm.batch import BatchClient, BatchJobManager, BatchRequest

    # 方式 1: 使用 BatchClient 直接操作
    client = BatchClient()
    requests = [
        BatchRequest(
            custom_id="1",
            messages=[{"role": "user", "content": "Hello"}],
            model="qwen-plus"
        )
    ]
    responses = client.submit_and_wait(requests)

    # 方式 2: 使用 BatchJobManager 与 Prompty 集成
    from callm import PromptyLoader

    manager = BatchJobManager()
    loader = PromptyLoader.from_file("prompts/task.prompty")
    dataset = [{"question": "Q1"}, {"question": "Q2"}]

    result = manager.process_with_prompty(
        prompty_loader=loader,
        dataset=dataset,
        output_dir=Path("output")
    )
"""

from .client import BatchClient
from .manager import BatchJobManager
from .models import (
    BatchStatus,
    BatchRequest,
    BatchResponse,
    BatchJob
)

__all__ = [
    'BatchClient',
    'BatchJobManager',
    'BatchStatus',
    'BatchRequest',
    'BatchResponse',
    'BatchJob',
]
