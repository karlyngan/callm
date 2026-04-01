"""LLM调用器的抽象基类"""
from abc import ABC, abstractmethod
from typing import Dict, List, Union


class LLMCaller(ABC):
    """
    LLM调用器抽象基类

    所有LLM调用器都应该继承这个类并实现generate方法
    """

    @abstractmethod
    def __init__(self, model_name: str) -> None:
        """
        初始化调用器

        Args:
            model_name: 模型名称，用于加载配置
        """
        self.model_name = model_name

    @abstractmethod
    def generate(self, inputs: Union[List[str], List[Dict]]) -> Union[List[Dict], Dict]:
        """
        调用LLM生成内容

        Args:
            inputs: 输入内容，可以是:
                - List[str]: 字符串提示词列表 (用于completion模式)
                - List[Dict]: 对话消息列表 (用于chat模式)
                    每个dict应包含 'role' 和 'content' 键

        Returns:
            Union[List[Dict], Dict]: 生成结果
                - chat模式返回单个dict: {'generation': str, 'finish_reason': str}
                - completion模式返回dict列表: [{'generation': str, 'finish_reason': str}, ...]

        Raises:
            ValueError: 输入格式不正确
            RuntimeError: API调用失败
        """
        pass

    def update_caller_params(self, new_caller_params: Dict) -> None:
        """
        更新调用器参数

        Args:
            new_caller_params: 新的参数字典，会更新到现有参数中
        """
        for param_key, param_value in new_caller_params.items():
            if param_key in self.caller_params:
                self.caller_params[param_key] = param_value

    def get_llm_response(self, inputs, field: str = "generation"):
        """
        便捷方法：直接获取生成的内容

        Args:
            inputs: 输入内容
            field: 要提取的字段名，默认为"generation"

        Returns:
            生成的内容文本
        """
        res = self.generate(inputs)
        return res[field]
