"""
Jinja2 模板渲染器

负责将 Prompty 模板渲染为可发送给 LLM 的消息列表
"""
from typing import Dict, Any, List

from jinja2 import Environment, BaseLoader, TemplateSyntaxError, UndefinedError

from .models import PromptyConfig


class PromptyRenderer:
    """
    Jinja2 模板渲染器

    负责将 Prompty 模板渲染为 OpenAI 格式的消息列表

    Features:
    - 使用 {{ }} 作为变量标记
    - 支持 Jinja2 完整语法（条件、循环等）
    - 变量验证
    - 默认值填充

    Example:
        >>> renderer = PromptyRenderer()
        >>> messages = renderer.render_messages(config, {"name": "Alice"})
        >>> print(messages)
        [{"role": "user", "content": "Hello, Alice!"}]
    """

    def __init__(self):
        """初始化 Jinja2 环境"""
        self.env = Environment(
            loader=BaseLoader(),
            autoescape=False,
            # 使用 {{ }} 作为变量标记
            variable_start_string='{{',
            variable_end_string='}}',
            # 使用 {% %} 作为语句标记
            block_start_string='{%',
            block_end_string='%}',
            # 使用 {# #} 作为注释标记
            comment_start_string='{#',
            comment_end_string='#}'
        )

    def render_messages(
        self,
        config: PromptyConfig,
        variables: Dict[str, Any]
    ) -> List[Dict[str, str]]:
        """
        渲染消息列表

        Args:
            config: Prompty 配置
            variables: 模板变量字典

        Returns:
            List[Dict]: OpenAI 格式的消息列表
            [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]

        Raises:
            ValueError: 模板渲染错误
        """
        rendered_messages = []

        for message in config.messages:
            rendered_content = self._render_template(message.content, variables)
            rendered_messages.append({
                "role": message.role,
                "content": rendered_content
            })

        return rendered_messages

    def _render_template(self, template_str: str, variables: Dict[str, Any]) -> str:
        """
        渲染单个模板字符串

        Args:
            template_str: 模板字符串
            variables: 变量字典

        Returns:
            str: 渲染后的字符串

        Raises:
            ValueError: 模板语法错误或变量未定义
        """
        try:
            template = self.env.from_string(template_str)
            return template.render(**variables)
        except TemplateSyntaxError as e:
            raise ValueError(f"模板语法错误: {e}")
        except UndefinedError as e:
            raise ValueError(f"模板变量未定义: {e}")
        except Exception as e:
            raise ValueError(f"模板渲染错误: {e}")

    def validate_variables(
        self,
        config: PromptyConfig,
        variables: Dict[str, Any]
    ) -> List[str]:
        """
        验证变量是否满足输入定义

        Args:
            config: Prompty 配置
            variables: 提供的变量

        Returns:
            List[str]: 缺失的必需变量列表
        """
        missing = []

        for name, input_def in config.inputs.items():
            if input_def.required and name not in variables:
                if input_def.default is None:
                    missing.append(name)

        return missing

    def fill_defaults(
        self,
        config: PromptyConfig,
        variables: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        填充默认值

        对于 inputs 中定义了 default 但未提供的变量，使用默认值填充

        Args:
            config: Prompty 配置
            variables: 提供的变量

        Returns:
            Dict[str, Any]: 填充默认值后的变量字典
        """
        result = {}

        # 先填充 inputs 中定义的变量
        for name, input_def in config.inputs.items():
            if name in variables:
                result[name] = variables[name]
            elif input_def.default is not None:
                result[name] = input_def.default

        # 保留未在 inputs 中定义但传入的变量
        for k, v in variables.items():
            if k not in result:
                result[k] = v

        return result
