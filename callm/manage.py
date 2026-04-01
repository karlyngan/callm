"""
callm 程序化配置管理 API

提供 keys、models、prompty 三个管理命名空间，
用户可以通过代码创建、管理配置，而无需手动编辑 YAML 文件。

使用示例:
    import callm

    # 初始化配置目录
    callm.init()

    # 管理 API 密钥
    callm.keys.set("dashscope", api_key="sk-xxx")
    callm.keys.list()
    callm.keys.test("dashscope")
    callm.keys.remove("openai")

    # 管理模型配置
    callm.models.add("gpt4o", provider="openai", model_name="gpt-4o")
    callm.models.list()
    callm.models.remove("gpt4o")

    # 管理 Prompty 模板
    callm.prompty.create("summarizer", model="qwen_plus",
                         system="You are a summarizer.",
                         user="Summarize: {{ content }}")
    callm.prompty.list()
"""
import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List

from .utils.paths import get_user_config_dir, ensure_config_files, get_package_root

logger = logging.getLogger(__name__)


# ============================================================
# Keys 管理
# ============================================================

class KeysManager:
    """API 密钥管理器"""

    # 已知提供商的默认 base_url
    KNOWN_PROVIDERS = {
        "dashscope": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "openai": "https://api.openai.com/v1",
        "ollama": "http://localhost:11434/v1",
        "deepseek": "https://api.deepseek.com/v1",
        "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    }

    def _get_key_config_path(self) -> Path:
        config_dir = get_user_config_dir()
        return config_dir / "key_config.yaml"

    def _load(self) -> Dict[str, Any]:
        path = self._get_key_config_path()
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        return {}

    def _save(self, data: Dict[str, Any]):
        path = self._get_key_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)

    def set(self, provider: str, api_key: str, base_url: Optional[str] = None):
        """
        设置 API 密钥

        Args:
            provider: 提供商名称 (dashscope, openai, ollama, deepseek, gemini, ...)
            api_key: API 密钥
            base_url: API 基础 URL，已知提供商可省略
        """
        if base_url is None:
            base_url = self.KNOWN_PROVIDERS.get(provider)
            if base_url is None:
                raise ValueError(
                    f"未知的提供商 '{provider}'，请提供 base_url 参数。\n"
                    f"已知提供商: {', '.join(self.KNOWN_PROVIDERS.keys())}"
                )

        data = self._load()
        data[provider] = {
            "api_key": api_key,
            "base_url": base_url,
        }
        self._save(data)
        logger.info(f"已设置 {provider} 的 API 密钥")

    def get(self, provider: str) -> Optional[Dict[str, str]]:
        """
        获取 API 密钥配置（脱敏）

        Args:
            provider: 提供商名称

        Returns:
            Dict 或 None
        """
        data = self._load()
        config = data.get(provider)
        if config:
            key = config.get("api_key", "")
            masked = key[:6] + "..." + key[-4:] if len(key) > 10 else "***"
            return {
                "provider": provider,
                "api_key": masked,
                "base_url": config.get("base_url", ""),
            }
        return None

    def list(self) -> List[Dict[str, str]]:
        """
        列出所有已配置的提供商（脱敏显示）

        Returns:
            List[Dict]: 提供商配置列表
        """
        data = self._load()
        result = []
        for provider, config in data.items():
            if isinstance(config, dict):
                key = config.get("api_key", "")
                masked = key[:6] + "..." + key[-4:] if len(key) > 10 else "***"
                result.append({
                    "provider": provider,
                    "api_key": masked,
                    "base_url": config.get("base_url", ""),
                })
        return result

    def remove(self, provider: str) -> bool:
        """
        移除 API 密钥

        Args:
            provider: 提供商名称

        Returns:
            bool: 是否成功
        """
        data = self._load()
        if provider in data:
            del data[provider]
            self._save(data)
            logger.info(f"已移除 {provider} 的 API 密钥")
            return True
        return False

    def test(self, provider: str) -> Dict[str, Any]:
        """
        测试 API 密钥是否有效

        Args:
            provider: 提供商名称

        Returns:
            Dict: 测试结果 {"success": bool, "message": str}
        """
        data = self._load()
        config = data.get(provider)
        if not config:
            return {"success": False, "message": f"未找到 {provider} 的配置"}

        try:
            from openai import OpenAI
            client = OpenAI(
                api_key=config["api_key"],
                base_url=config["base_url"],
                timeout=10.0,
            )
            # 发送一个最小的请求来验证
            response = client.chat.completions.create(
                model="gpt-3.5-turbo" if provider == "openai" else "qwen-turbo",
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=5,
            )
            return {"success": True, "message": f"{provider} 连接成功"}
        except Exception as e:
            return {"success": False, "message": f"{provider} 连接失败: {e}"}


# ============================================================
# Models 管理
# ============================================================

class ModelsManager:
    """模型配置管理器"""

    def _get_model_configs_dir(self) -> Path:
        config_dir = get_user_config_dir()
        model_dir = config_dir / "model_configs"
        model_dir.mkdir(parents=True, exist_ok=True)
        return model_dir

    def add(
        self,
        name: str,
        provider: str,
        model_name: str,
        framework: str = "openai",
        mode: str = "chat",
        device: str = "cuda",
        params: Optional[Dict[str, Any]] = None,
    ):
        """
        添加模型配置

        Args:
            name: 配置名称（如 "gpt4o"、"qwen_plus"）
            provider: 提供商名称
            model_name: 实际模型名称（如 "gpt-4o"、"qwen-plus"）
            framework: 框架，默认 "openai"
            mode: 调用模式，默认 "chat"
            device: 设备，默认 "cuda"
            params: 额外参数
        """
        config = {
            "framework": framework,
            "device": device,
            "mode": mode,
            "model": {"name": model_name},
            "provider": provider,
            "params": params or {"max_tokens": 8192, "temperature": 0.7},
        }

        path = self._get_model_configs_dir() / f"{name}.yaml"
        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        logger.info(f"已添加模型配置: {name} -> {model_name} ({provider})")

    def get(self, name: str) -> Optional[Dict[str, Any]]:
        """
        获取模型配置

        Args:
            name: 配置名称

        Returns:
            Dict 或 None
        """
        path = self._get_model_configs_dir() / f"{name}.yaml"
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return None

    def list(self) -> List[Dict[str, str]]:
        """
        列出所有模型配置

        Returns:
            List[Dict]: 模型配置概要列表
        """
        model_dir = self._get_model_configs_dir()
        result = []
        for path in sorted(model_dir.glob("*.yaml")):
            with open(path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}
            result.append({
                "name": path.stem,
                "model": config.get("model", {}).get("name", "unknown"),
                "provider": config.get("provider", "unknown"),
                "mode": config.get("mode", "chat"),
            })
        return result

    def remove(self, name: str) -> bool:
        """
        移除模型配置

        Args:
            name: 配置名称

        Returns:
            bool: 是否成功
        """
        path = self._get_model_configs_dir() / f"{name}.yaml"
        if path.exists():
            path.unlink()
            logger.info(f"已移除模型配置: {name}")
            return True
        return False


# ============================================================
# Prompty 管理
# ============================================================

class PromptyManager:
    """Prompty 模板管理器"""

    def _get_prompty_dir(self) -> Path:
        prompty_dir = get_user_config_dir().parent / "prompts"
        prompty_dir.mkdir(parents=True, exist_ok=True)
        return prompty_dir

    def create(
        self,
        name: str,
        model: str = "qwen_plus",
        system: str = "You are a helpful assistant.",
        user: str = "{{ content }}",
        description: str = "",
        inputs: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        output_dir: Optional[Path] = None,
    ) -> Path:
        """
        创建 Prompty 模板文件

        Args:
            name: 模板名称
            model: 模型配置名称
            system: 系统消息
            user: 用户消息模板
            description: 描述
            inputs: 输入变量定义
            params: 模型参数
            output_dir: 输出目录，默认 ~/.callm/prompts/

        Returns:
            Path: 创建的文件路径
        """
        if output_dir:
            prompty_dir = Path(output_dir)
            prompty_dir.mkdir(parents=True, exist_ok=True)
        else:
            prompty_dir = self._get_prompty_dir()

        # 构建 front matter
        front_matter = {
            "name": name,
            "description": description or f"{name} prompt template",
            "authors": [],
            "version": "1.0",
            "model": {
                "api": "chat",
                "configuration": {
                    "model": model,
                },
                "parameters": params or {"temperature": 0.7, "max_tokens": 4096},
            },
        }

        if inputs:
            front_matter["inputs"] = inputs

        # 构建文件内容
        yaml_str = yaml.dump(front_matter, default_flow_style=False, allow_unicode=True)
        content = f"---\n{yaml_str}---\n\nsystem:\n{system}\n\nuser:\n{user}\n"

        path = prompty_dir / f"{name}.prompty"
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"已创建 Prompty 模板: {path}")
        return path

    def list(self, search_dir: Optional[Path] = None) -> List[Dict[str, str]]:
        """
        列出 Prompty 模板

        Args:
            search_dir: 搜索目录，默认 ~/.callm/prompts/

        Returns:
            List[Dict]: 模板概要列表
        """
        prompty_dir = Path(search_dir) if search_dir else self._get_prompty_dir()
        result = []

        for path in sorted(prompty_dir.glob("**/*.prompty")):
            try:
                from .prompty.parser import PromptyParser
                config = PromptyParser.parse_file(path)
                result.append({
                    "name": config.name or path.stem,
                    "description": config.description,
                    "path": str(path),
                })
            except Exception:
                result.append({
                    "name": path.stem,
                    "description": "(parse error)",
                    "path": str(path),
                })

        return result


# ============================================================
# init 函数
# ============================================================

def init() -> Path:
    """
    初始化 callm 配置目录

    创建 ~/.callm/configs/ 目录结构，复制模板文件。

    Returns:
        Path: 配置目录路径
    """
    return ensure_config_files()


# ============================================================
# 全局单例
# ============================================================

keys = KeysManager()
models = ModelsManager()
prompty = PromptyManager()
