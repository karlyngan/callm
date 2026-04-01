"""LLM调用器的工厂注册器"""


class Registry:
    """
    简单的工厂注册器实现

    支持注册和创建不同类型的LLM调用器
    """

    def __init__(self):
        self._registry = {}

    def register(self, name: str):
        """
        装饰器：注册一个调用器类

        用法:
            @LLMFactory.register("openai_caller")
            class OpenAICaller(LLMCaller):
                ...

        Args:
            name: 调用器名称
        """
        def decorator(cls):
            self._registry[name] = cls
            return cls
        return decorator

    def create(self, name: str, *args, **kwargs):
        """
        创建调用器实例

        Args:
            name: 调用器名称
            *args, **kwargs: 传递给调用器构造函数的参数

        Returns:
            调用器实例

        Raises:
            ValueError: 未知的调用器类型
        """
        if name not in self._registry:
            available = ", ".join(self._registry.keys())
            raise ValueError(
                f"未知的调用器类型: {name}\n"
                f"可用的调用器: {available}"
            )
        return self._registry[name](*args, **kwargs)

    def list_callers(self):
        """
        列出所有已注册的调用器

        Returns:
            List[str]: 调用器名称列表
        """
        return list(self._registry.keys())


# 全局工厂实例
LLMFactory = Registry()
