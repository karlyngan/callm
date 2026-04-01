"""路径管理工具 - 独立版本，无外部依赖"""
import os
from pathlib import Path
from typing import Optional


# callm 配置目录名
CONFIG_DIR_NAME = ".callm"


def get_package_root() -> Path:
    """
    获取包的根目录

    Returns:
        Path: 包根目录路径
    """
    # 当前文件在 callm/utils/paths.py
    # 包根目录是向上两级
    return Path(__file__).parent.parent.parent


def get_config_dir(custom_path: Optional[str] = None) -> Path:
    """
    获取配置目录路径

    优先级:
    1. custom_path 参数
    2. 环境变量 CALLM_CONFIG_DIR
    3. ~/.callm/configs (用户目录)
    4. 包自带的configs目录（仅用于模板，不含敏感信息）

    Args:
        custom_path: 自定义配置目录路径

    Returns:
        Path: 配置目录路径
    """
    if custom_path:
        return Path(custom_path)

    if "CALLM_CONFIG_DIR" in os.environ:
        return Path(os.environ["CALLM_CONFIG_DIR"])

    # 检查用户目录是否有配置
    user_config = Path.home() / CONFIG_DIR_NAME / "configs"
    if user_config.exists():
        return user_config

    # 使用包自带的配置（仅含模板，不含 key）
    return get_package_root() / "configs"


def get_user_config_dir() -> Path:
    """
    获取用户配置目录（始终指向 ~/.callm/configs）

    Returns:
        Path: 用户配置目录路径
    """
    return Path.home() / CONFIG_DIR_NAME / "configs"


def get_model_config_path(model_name: str, config_dir: Optional[Path] = None) -> Path:
    """
    获取模型配置文件路径

    Args:
        model_name: 模型名称
        config_dir: 配置目录，None则使用默认

    Returns:
        Path: 模型配置文件路径
    """
    if config_dir is None:
        config_dir = get_config_dir()

    return config_dir / "model_configs" / f"{model_name}.yaml"


def get_key_config_path(config_dir: Optional[Path] = None) -> Path:
    """
    获取API密钥配置文件路径

    Args:
        config_dir: 配置目录，None则使用默认

    Returns:
        Path: API密钥配置文件路径
    """
    if config_dir is None:
        config_dir = get_config_dir()

    return config_dir / "key_config.yaml"


def ensure_config_files() -> Path:
    """
    确保用户配置目录存在，不存在则创建并从模板初始化

    Returns:
        Path: 配置目录路径
    """
    config_dir = get_user_config_dir()

    if not config_dir.exists():
        package_configs = get_package_root() / "configs"

        # 创建用户配置目录
        config_dir.mkdir(parents=True, exist_ok=True)
        (config_dir / "model_configs").mkdir(exist_ok=True)

        # 只复制模板文件和 model_configs，不复制 key_config.yaml
        if package_configs.exists():
            import shutil

            # 复制 example 文件
            example_file = package_configs / "key_config.yaml.example"
            if example_file.exists():
                shutil.copy2(example_file, config_dir / "key_config.yaml.example")

            # 复制 model_configs
            model_configs_src = package_configs / "model_configs"
            if model_configs_src.exists():
                for yaml_file in model_configs_src.glob("*.yaml"):
                    shutil.copy2(yaml_file, config_dir / "model_configs" / yaml_file.name)

            print(f"配置目录已创建: {config_dir}")
            print(f"请复制并编辑密钥配置: cp {config_dir}/key_config.yaml.example {config_dir}/key_config.yaml")

    return config_dir
