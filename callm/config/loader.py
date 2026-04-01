"""配置加载器 - 独立版本"""
import yaml
import os
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, Any, Optional
import logging

from ..utils.paths import get_model_config_path, get_key_config_path

logger = logging.getLogger(__name__)


@dataclass
class ModelConfig:
    """
    模型配置数据类

    Attributes:
        framework: 框架名称，如 "openai"
        device: 设备类型，如 "cuda" 或 "cpu"
        mode: 调用模式，如 "chat" 或 "completion"
        model_name: 实际的模型名称
        provider: 提供商名称，如 "dashcode", "openai", "ollama"
        params: 模型参数字典
    """
    framework: str
    device: str
    mode: str
    model_name: str
    provider: str
    params: Dict[str, Any]


@dataclass
class KeyConfig:
    """
    API密钥配置数据类

    Attributes:
        api_key: API密钥
        base_url: API基础URL
    """
    api_key: str
    base_url: str


class ConfigLoader:
    """
    配置加载器

    负责加载和管理模型配置和API密钥配置
    支持配置缓存以提高性能
    """

    _model_configs = {}
    _key_configs = {}

    @classmethod
    def _load_config_file(cls, file_path: Path) -> Dict[str, Any]:
        """
        加载YAML配置文件

        Args:
            file_path: 配置文件路径

        Returns:
            Dict[str, Any]: 配置数据字典
        """
        try:
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            else:
                logger.warning(f"配置文件不存在: {file_path}")
                return {}
        except Exception as e:
            logger.error(f"加载配置文件失败 {file_path}: {e}")
            return {}

    @classmethod
    def model(cls, model_name: str, config_dir: Optional[Path] = None) -> ModelConfig:
        """
        加载模型配置

        Args:
            model_name: 模型名称
            config_dir: 配置目录，None则使用默认

        Returns:
            ModelConfig: 模型配置对象

        Examples:
            >>> config = ConfigLoader.model("qwen_plus")
            >>> print(config.model_name)
            'qwen-plus'
        """
        # 使用缓存
        cache_key = f"{model_name}:{config_dir}"
        if cache_key not in cls._model_configs:
            # 从配置文件加载
            config_path = get_model_config_path(model_name, config_dir)
            config_data = cls._load_config_file(config_path)

            if not config_data:
                # 使用默认配置
                logger.warning(f"使用默认配置: {model_name}")
                config_data = {
                    "framework": "openai",
                    "device": "cuda",
                    "mode": "chat",
                    "model": {"name": model_name},
                    "provider": "dashcode",
                    "params": {
                        "max_tokens": 8192,
                        "temperature": 0.2
                    }
                }

            cls._model_configs[cache_key] = ModelConfig(
                framework=config_data.get("framework", "openai"),
                device=config_data.get("device", "cuda"),
                mode=config_data.get("mode", "chat"),
                model_name=config_data.get("model", {}).get("name", model_name),
                provider=config_data.get("provider", "dashcode"),
                params=config_data.get("params", {})
            )

        return cls._model_configs[cache_key]

    @classmethod
    def key(cls, provider: str, config_dir: Optional[Path] = None) -> KeyConfig:
        """
        加载API密钥配置

        Args:
            provider: 提供商名称，如 "dashcode", "openai"
            config_dir: 配置目录，None则使用默认

        Returns:
            KeyConfig: API密钥配置对象

        Examples:
            >>> config = ConfigLoader.key("dashcode")
            >>> print(config.base_url)
            'https://dashscope.aliyuncs.com/compatible-mode/v1'
        """
        # 使用缓存
        cache_key = f"{provider}:{config_dir}"
        if cache_key not in cls._key_configs:
            # 从配置文件加载
            config_path = get_key_config_path(config_dir)
            config_data = cls._load_config_file(config_path)

            provider_config = config_data.get(provider, {})

            if not provider_config:
                # 尝试从环境变量加载
                logger.warning(f"配置文件中未找到{provider}配置，尝试使用环境变量")

                if provider == "dashcode":
                    provider_config = {
                        "api_key": os.getenv("DASHSCOPE_API_KEY", os.getenv("QWEN_API_KEY", "")),
                        "base_url": os.getenv(
                            "DASHSCOPE_BASE_URL",
                            "https://dashscope.aliyuncs.com/compatible-mode/v1"
                        )
                    }
                elif provider == "openai":
                    provider_config = {
                        "api_key": os.getenv("OPENAI_API_KEY", ""),
                        "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
                    }
                elif provider == "ollama":
                    provider_config = {
                        "api_key": "not-required",
                        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
                    }
                else:
                    raise ValueError(
                        f"未知的提供商: {provider}\n"
                        f"请在配置文件中添加相应配置或设置环境变量"
                    )

            # 验证必需字段
            if not provider_config.get("api_key"):
                logger.warning(f"{provider}的API密钥未设置")

            cls._key_configs[cache_key] = KeyConfig(
                api_key=provider_config.get("api_key", ""),
                base_url=provider_config.get("base_url", "")
            )

        return cls._key_configs[cache_key]

    @classmethod
    def clear_cache(cls):
        """清空配置缓存"""
        cls._model_configs.clear()
        cls._key_configs.clear()
