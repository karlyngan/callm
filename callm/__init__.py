"""
callm - Unified LLM Calling Manager

统一的大语言模型调用管理器，支持多种LLM提供商。

基本用法:
    from callm import LLMFactory

    # 创建模型调用器
    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

    # 调用模型
    messages = [
        {"role": "system", "content": "你是一个有帮助的助手"},
        {"role": "user", "content": "你好"}
    ]
    response = caller.generate(messages)
    print(response['generation'])

Prompty 用法:
    from callm import PromptyLoader

    # 从 .prompty 文件加载
    loader = PromptyLoader.from_file("prompts/my_prompt.prompty")

    # 渲染并生成
    messages = loader.render(content="待处理内容...")
    response = loader.generate({"content": "待处理内容..."})

Batch API 用法 (成本仅 50%):
    from callm import PromptyLoader
    from callm.batch import BatchClient, BatchJobManager

    # 使用 BatchJobManager 与 Prompty 集成
    manager = BatchJobManager()
    loader = PromptyLoader.from_file("prompts/task.prompty")
    result = manager.process_with_prompty(loader, dataset, output_dir)
"""

__version__ = "0.2.0"
__author__ = "TuJian Team"

from .registry import LLMFactory
from .base import LLMCaller
from .prompty import PromptyLoader
from .batch import BatchClient, BatchJobManager, BatchRequest

# 导入所有调用器以触发注册
from .callers import openai_caller

# 程序化配置管理 API
from .manage import init, keys, models
from .manage import prompty as prompty_manager

__all__ = [
    "LLMFactory",
    "LLMCaller",
    "PromptyLoader",
    "BatchClient",
    "BatchJobManager",
    "BatchRequest",
    "init",
    "keys",
    "models",
    "prompty_manager",
    "__version__",
]
