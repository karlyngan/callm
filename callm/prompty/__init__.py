"""
Prompty 格式支持模块

提供 .prompty 文件的加载、解析、渲染功能

使用示例:
    from callm.prompty import PromptyLoader

    # 从文件加载
    loader = PromptyLoader.from_file("prompts/my_prompt.prompty")

    # 渲染消息
    messages = loader.render(content="待处理内容...")

    # 创建调用器并生成
    caller = loader.create_caller()
    response = caller.generate(messages)

    # 或使用一站式方法
    response = loader.generate({"content": "待处理内容..."})
"""

from .loader import PromptyLoader
from .parser import PromptyParser
from .renderer import PromptyRenderer
from .models import (
    PromptyConfig,
    PromptyModelConfig,
    PromptyInput,
    PromptyMessage
)

__all__ = [
    'PromptyLoader',
    'PromptyParser',
    'PromptyRenderer',
    'PromptyConfig',
    'PromptyModelConfig',
    'PromptyInput',
    'PromptyMessage',
]
