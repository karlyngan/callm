"""
PromptyLoader 核心类

负责加载、解析、渲染 .prompty 文件，并与 ConfigLoader 集成
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Union

from .parser import PromptyParser
from .renderer import PromptyRenderer
from .models import PromptyConfig
from ..config.loader import ConfigLoader, ModelConfig

logger = logging.getLogger(__name__)


class PromptyLoader:
    """
    Prompty 文件加载器

    负责加载、解析、渲染 .prompty 文件，并与 ConfigLoader 集成

    Features:
    - 从文件或字符串加载 Prompty
    - 使用 Jinja2 渲染模板
    - 与现有 ConfigLoader 集成，支持配置合并
    - 可直接创建 LLM 调用器

    使用示例:
        # 方式1: 直接加载并渲染
        loader = PromptyLoader.from_file("prompts/content_refine.prompty")
        messages = loader.render(content="待处理内容...")

        # 方式2: 获取合并后的模型配置
        model_config = loader.get_model_config()  # Prompty 参数优先

        # 方式3: 配合 OpenAICaller 使用
        caller = loader.create_caller()
        response = caller.generate(messages)

        # 方式4: 一站式生成
        response = loader.generate({"content": "待处理内容..."})
    """

    # 类级缓存
    _cache: Dict[str, 'PromptyLoader'] = {}

    def __init__(self, config: PromptyConfig, source_path: Optional[Path] = None):
        """
        初始化 PromptyLoader

        Args:
            config: 解析后的 Prompty 配置
            source_path: 源文件路径（用于缓存键和调试）
        """
        self.config = config
        self.source_path = source_path
        self._renderer = PromptyRenderer()
        self._merged_model_config: Optional[ModelConfig] = None

    @classmethod
    def from_file(
        cls,
        file_path: Union[str, Path],
        use_cache: bool = True
    ) -> 'PromptyLoader':
        """
        从文件加载 Prompty

        Args:
            file_path: .prompty 文件路径
            use_cache: 是否使用缓存

        Returns:
            PromptyLoader 实例

        Raises:
            FileNotFoundError: 文件不存在
        """
        file_path = Path(file_path)
        cache_key = str(file_path.resolve())

        if use_cache and cache_key in cls._cache:
            return cls._cache[cache_key]

        config = PromptyParser.parse_file(file_path)
        loader = cls(config, file_path)

        if use_cache:
            cls._cache[cache_key] = loader

        return loader

    @classmethod
    def from_string(cls, content: str) -> 'PromptyLoader':
        """
        从字符串加载 Prompty

        Args:
            content: Prompty 文件内容

        Returns:
            PromptyLoader 实例
        """
        config = PromptyParser.parse_content(content)
        return cls(config)

    @classmethod
    def clear_cache(cls):
        """清空加载器缓存"""
        cls._cache.clear()

    # ========== 渲染接口 ==========

    def render(self, **variables) -> List[Dict[str, str]]:
        """
        渲染模板为消息列表

        Args:
            **variables: 模板变量

        Returns:
            List[Dict]: OpenAI 格式消息列表
            [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]

        Raises:
            ValueError: 缺少必需变量或模板渲染错误
        """
        # 验证必需变量
        missing = self._renderer.validate_variables(self.config, variables)
        if missing:
            raise ValueError(f"缺少必需的变量: {missing}")

        # 填充默认值
        filled_variables = self._renderer.fill_defaults(self.config, variables)

        return self._renderer.render_messages(self.config, filled_variables)

    # ========== 模型配置接口 ==========

    def get_model_config(
        self,
        base_model: Optional[str] = None,
        config_dir: Optional[Path] = None
    ) -> ModelConfig:
        """
        获取合并后的模型配置

        优先级: Prompty parameters > model_configs/*.yaml

        Args:
            base_model: 基础模型名称（用于加载 yaml 配置）
                       如果为 None，尝试从 Prompty 的 model.configuration 推断
            config_dir: 配置目录

        Returns:
            ModelConfig: 合并后的模型配置
        """
        # 1. 确定基础模型名称
        if base_model is None:
            base_model = self._infer_model_name()

        # 2. 加载基础配置（从 yaml）
        if base_model:
            try:
                base_config = ConfigLoader.model(base_model, config_dir)
            except Exception as e:
                logger.warning(f"无法加载基础模型配置 '{base_model}': {e}")
                base_config = self._create_default_model_config()
        else:
            base_config = self._create_default_model_config()

        # 3. 合并 Prompty 参数（优先）
        merged_params = {**base_config.params}  # 复制基础参数
        merged_params.update(self.config.model.parameters)  # Prompty 参数覆盖

        # 4. 返回合并后的配置
        return ModelConfig(
            framework=base_config.framework,
            device=base_config.device,
            mode=self.config.model.api or base_config.mode,
            model_name=self._get_actual_model_name(base_config),
            provider=base_config.provider,
            params=merged_params
        )

    def _infer_model_name(self) -> Optional[str]:
        """从 Prompty 配置推断模型名称"""
        config = self.config.model.configuration

        # 尝试常见字段
        for key in ['azure_deployment', 'model', 'model_name', 'name']:
            if key in config:
                value = config[key]
                # 转换为配置文件名格式（如 qwen-flash -> qwen_flash）
                return str(value).replace('-', '_')

        return None

    def _get_actual_model_name(self, base_config: ModelConfig) -> str:
        """获取实际的模型名称"""
        config = self.config.model.configuration

        # Prompty 中指定的模型名优先
        for key in ['azure_deployment', 'model', 'model_name', 'name']:
            if key in config:
                return str(config[key])

        # 回退到基础配置
        return base_config.model_name

    def _create_default_model_config(self) -> ModelConfig:
        """创建默认模型配置"""
        return ModelConfig(
            framework='openai',
            device='cuda',
            mode='chat',
            model_name='qwen-plus',
            provider='dashcode',
            params={'max_tokens': 8192, 'temperature': 0.7}
        )

    # ========== 便捷方法 ==========

    def create_caller(
        self,
        base_model: Optional[str] = None,
        config_dir: Optional[Path] = None
    ):
        """
        创建配置好的 LLM 调用器

        Args:
            base_model: 基础模型名称
            config_dir: 配置目录

        Returns:
            OpenAICaller 实例
        """
        from ..registry import LLMFactory

        model_config = self.get_model_config(base_model, config_dir)

        # 确定模型名称
        model_name = base_model or self._infer_model_name() or "qwen_plus"

        # 创建调用器
        caller = LLMFactory.create("openai_caller", model_name=model_name)

        # 应用 Prompty 参数
        caller.update_caller_params(model_config.params)

        return caller

    def generate(
        self,
        variables: Dict[str, Any],
        base_model: Optional[str] = None,
        config_dir: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        一站式生成方法

        加载 Prompty → 渲染模板 → 调用 LLM → 返回结果

        Args:
            variables: 模板变量
            base_model: 基础模型名称
            config_dir: 配置目录

        Returns:
            LLM 响应结果
        """
        messages = self.render(**variables)
        caller = self.create_caller(base_model, config_dir)
        return caller.generate(messages)

    # ========== 元数据访问 ==========

    @property
    def name(self) -> str:
        """获取 Prompt 名称"""
        return self.config.name

    @property
    def description(self) -> str:
        """获取描述信息"""
        return self.config.description

    @property
    def inputs(self) -> Dict[str, Any]:
        """获取输入变量定义"""
        return {name: inp.__dict__ for name, inp in self.config.inputs.items()}

    @property
    def metadata(self) -> Dict[str, Any]:
        """获取自定义元数据"""
        return self.config.metadata

    @property
    def variant_levels(self) -> List[str]:
        """获取变体级别列表（自定义元数据）"""
        return self.config.metadata.get('variant_levels', [])

    @property
    def requires_gender(self) -> bool:
        """是否需要 gender 字段（自定义元数据）"""
        return self.config.metadata.get('requires_gender', False)

    def __repr__(self) -> str:
        source = self.source_path or "string"
        return f"PromptyLoader(name='{self.name}', source='{source}')"
