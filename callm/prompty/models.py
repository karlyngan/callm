"""
Prompty 数据模型

定义 Prompty 文件解析后的数据结构
"""
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List


@dataclass
class PromptyModelConfig:
    """
    Prompty 文件中的模型配置

    对应 YAML front matter 中的 model 字段
    """
    api: str = "chat"  # chat, completion
    configuration: Dict[str, Any] = field(default_factory=dict)
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptyInput:
    """
    Prompty 输入变量定义

    对应 YAML front matter 中的 inputs 字段的每个条目
    """
    name: str
    type: str = "string"
    description: str = ""
    default: Any = None
    required: bool = True


@dataclass
class PromptyMessage:
    """
    解析后的消息

    包含角色和模板内容
    """
    role: str  # system, user, assistant
    content: str  # 带 Jinja2 模板的内容


@dataclass
class PromptyConfig:
    """
    完整的 Prompty 配置数据类

    包含从 .prompty 文件解析出的所有信息

    Attributes:
        name: Prompt 名称
        description: 描述信息
        authors: 作者列表
        tags: 标签列表
        version: 版本号
        model: 模型配置
        inputs: 输入变量定义字典
        messages: 解析后的消息模板列表
        raw_template: 原始模板内容
        metadata: 自定义元数据（扩展字段）
    """
    # 元数据
    name: str
    description: str = ""
    authors: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    version: str = "1.0"

    # 模型配置
    model: PromptyModelConfig = field(default_factory=PromptyModelConfig)

    # 输入变量定义
    inputs: Dict[str, PromptyInput] = field(default_factory=dict)

    # 解析后的消息模板列表
    messages: List[PromptyMessage] = field(default_factory=list)

    # 原始模板内容（用于直接渲染）
    raw_template: str = ""

    # 自定义元数据（扩展字段，如 variant_levels, requires_gender）
    metadata: Dict[str, Any] = field(default_factory=dict)
