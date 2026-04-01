"""OpenAI兼容的LLM调用器"""
from ..registry import LLMFactory
from ..base import LLMCaller
from ..config.loader import ConfigLoader
import openai
import httpx
from typing import Dict, List, Union
import sys

from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
)

try:
    from rich.console import Console
    console = Console()
    error_console = Console(stderr=True, style='bold red')
except ImportError:
    # 如果没有rich，使用基础打印
    class SimpleConsole:
        def log(self, msg):
            print(msg)
    console = SimpleConsole()
    error_console = SimpleConsole()


@LLMFactory.register("openai_caller")
class OpenAICaller(LLMCaller):
    """
    OpenAI兼容的调用器

    支持OpenAI API规范的所有模型，包括:
    - OpenAI官方模型 (gpt-4, gpt-3.5-turbo等)
    - 阿里云Qwen系列 (qwen-plus, qwen-max等)
    - 本地Ollama模型

    支持的调用模式:
        - chat: 对话补全模式 (推荐)
        - completion: 文本补全模式
        - edit: 文本编辑模式 (部分模型支持)
        - embedding: 向量嵌入模式 (部分模型支持)
    """

    # 支持的调用模式
    supported_modes = ['chat', 'completion', 'edit', 'embedding']

    def __init__(self, model_name: str, config_dir=None) -> None:
        """
        初始化OpenAI调用器

        Args:
            model_name: 模型名称，需要在configs/model_configs/下有对应的yaml配置
            config_dir: 配置目录，None则使用默认

        Raises:
            AssertionError: 配置的framework不是openai
            SystemExit: 不支持的调用模式

        Examples:
            >>> caller = OpenAICaller("qwen_plus")
            >>> messages = [{"role": "user", "content": "你好"}]
            >>> response = caller.generate(messages)
        """
        super().__init__(model_name)

        # 读取模型配置
        mcfg = ConfigLoader.model(model_name, config_dir)

        assert mcfg.framework == 'openai', \
            f"模型配置的framework必须是'openai'，当前为'{mcfg.framework}'"

        # 从配置中获取基础参数
        self.model = mcfg.model_name
        self.mode = mcfg.mode
        self.caller_params = mcfg.params
        self.provider = mcfg.provider

        # 加载API密钥配置
        kcfg = ConfigLoader.key(self.provider, config_dir)

        if self.mode not in OpenAICaller.supported_modes:
            error_console.log(f'不支持的模式: {self.mode}')
            error_console.log(f'支持的模式: {", ".join(OpenAICaller.supported_modes)}')
            sys.exit(1)

        # 创建OpenAI客户端
        # 对于国内服务(dashscope等)，禁用代理以避免连接问题
        no_proxy_domains = ['dashscope.aliyuncs.com', 'localhost', '127.0.0.1']
        use_no_proxy = any(domain in kcfg.base_url for domain in no_proxy_domains)

        if use_no_proxy:
            # 创建不使用代理的 httpx 客户端
            # 必须显式设置 mounts 来完全禁用代理
            http_client = httpx.Client(
                mounts={"all://": httpx.HTTPTransport()},
                timeout=3600.0
            )
            self.client = openai.OpenAI(
                base_url=kcfg.base_url,
                api_key=kcfg.api_key,
                http_client=http_client
            )
        else:
            self.client = openai.OpenAI(
                base_url=kcfg.base_url,
                api_key=kcfg.api_key,
                timeout=3600.0  # 1小时超时，支持长文件处理
            )

    @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(5))
    def generate(self, inputs: Union[List[str], List[Dict]]) -> Union[List[Dict], Dict]:
        """
        调用LLM生成内容

        Args:
            inputs: 输入内容
                - chat模式: List[Dict] - [{"role": "user", "content": "..."}]
                - completion模式: List[str] - ["prompt1", "prompt2"]

        Returns:
            Union[List[Dict], Dict]: 生成结果
                - chat模式: {'generation': str, 'finish_reason': str}
                - completion模式: [{'generation': str, 'finish_reason': str}, ...]

        Raises:
            AssertionError: 输入格式不正确
            Exception: API调用失败（会自动重试5次）
        """
        if self.mode == 'chat':
            # 验证输入格式
            assert isinstance(inputs, list) and isinstance(inputs[0], dict), \
                "chat模式需要List[Dict]格式的输入"
            assert 'role' in inputs[0] and 'content' in inputs[0], \
                "消息字典必须包含'role'和'content'键"

            # 调用OpenAI chat completion API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=inputs,
                **self.caller_params
            )

            # 提取响应内容
            generation = response.to_dict()['choices'][0]['message']['content']
            finish_reason = response.to_dict()['choices'][0]['finish_reason']
            result = {
                'generation': generation,
                'finish_reason': finish_reason
            }
            return result

        elif self.mode == 'completion':
            # 验证输入格式
            assert isinstance(inputs, list) and isinstance(inputs[0], str), \
                "completion模式需要List[str]格式的输入"

            # 调用OpenAI completion API
            response = self.client.completions.create(
                model=self.model,
                prompt=inputs,
                **self.caller_params
            )

            # 处理多个选择
            all_results = []
            for choice in response.to_dict()['choices']:
                result = {
                    'generation': choice['text'],
                    'finish_reason': choice.get('finish_reason')
                }
                all_results.append(result)
            return all_results

        else:
            raise NotImplementedError(f"模式'{self.mode}'暂未实现")
