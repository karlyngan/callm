"""
Prompty 文件解析器

负责将 .prompty 文件解析为 PromptyConfig 对象
"""
import re
import yaml
from pathlib import Path
from typing import Dict, List, Tuple, Any

from .models import (
    PromptyConfig,
    PromptyModelConfig,
    PromptyInput,
    PromptyMessage
)


class PromptyParser:
    """
    Prompty 文件解析器

    将 .prompty 文件解析为结构化的 PromptyConfig 对象

    支持的格式:
    - YAML front matter (--- 分隔)
    - system: / user: / assistant: 消息标记
    - Jinja2 模板语法 ({{变量}})

    Example:
        >>> config = PromptyParser.parse_file("prompt.prompty")
        >>> print(config.name)
        'my_prompt'
    """

    # 消息角色标记正则 - 匹配 "system:", "user:", "assistant:" 行
    ROLE_PATTERN = re.compile(r'^(system|user|assistant):\s*$', re.MULTILINE)

    # 已知的元数据字段（不放入 metadata）
    KNOWN_META_FIELDS = {
        'name', 'description', 'authors', 'tags', 'version', 'model', 'inputs'
    }

    @classmethod
    def parse_file(cls, file_path: Path) -> PromptyConfig:
        """
        解析 .prompty 文件

        Args:
            file_path: Prompty 文件路径

        Returns:
            PromptyConfig: 解析后的配置对象

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 解析错误
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Prompty 文件不存在: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        return cls.parse_content(content)

    @classmethod
    def parse_content(cls, content: str) -> PromptyConfig:
        """
        解析 Prompty 内容字符串

        Args:
            content: Prompty 文件内容

        Returns:
            PromptyConfig: 解析后的配置对象
        """
        # 1. 分离 front matter 和模板内容
        front_matter, template = cls._split_front_matter(content)

        # 2. 解析 YAML front matter
        meta = yaml.safe_load(front_matter) if front_matter else {}
        if meta is None:
            meta = {}

        # 3. 解析模型配置
        model_config = cls._parse_model_config(meta.get('model', {}))

        # 4. 解析输入定义
        inputs = cls._parse_inputs(meta.get('inputs', {}))

        # 5. 解析消息模板
        messages = cls._parse_messages(template)

        # 6. 提取自定义元数据
        metadata = {
            k: v for k, v in meta.items()
            if k not in cls.KNOWN_META_FIELDS
        }

        # 7. 构建配置对象
        return PromptyConfig(
            name=meta.get('name', ''),
            description=meta.get('description', ''),
            authors=meta.get('authors', []),
            tags=meta.get('tags', []),
            version=str(meta.get('version', '1.0')),
            model=model_config,
            inputs=inputs,
            messages=messages,
            raw_template=template,
            metadata=metadata
        )

    @classmethod
    def _split_front_matter(cls, content: str) -> Tuple[str, str]:
        """
        分离 YAML front matter 和模板内容

        Args:
            content: 完整的 .prompty 文件内容

        Returns:
            Tuple[str, str]: (front_matter, template)
        """
        content = content.strip()

        if content.startswith('---'):
            # 查找第二个 ---
            parts = content.split('---', 2)
            if len(parts) >= 3:
                return parts[1].strip(), parts[2].strip()
            elif len(parts) == 2:
                # 只有一个 ---，后面全是模板
                return '', parts[1].strip()

        # 没有 front matter
        return '', content

    @classmethod
    def _parse_model_config(cls, model_dict: Dict[str, Any]) -> PromptyModelConfig:
        """
        解析模型配置

        Args:
            model_dict: model 字段的字典

        Returns:
            PromptyModelConfig: 模型配置对象
        """
        if not model_dict:
            return PromptyModelConfig()

        return PromptyModelConfig(
            api=model_dict.get('api', 'chat'),
            configuration=model_dict.get('configuration', {}),
            parameters=model_dict.get('parameters', {})
        )

    @classmethod
    def _parse_inputs(cls, inputs_dict: Dict[str, Any]) -> Dict[str, PromptyInput]:
        """
        解析输入变量定义

        Args:
            inputs_dict: inputs 字段的字典

        Returns:
            Dict[str, PromptyInput]: 输入变量定义字典

        支持两种格式:
        1. 详细格式:
           inputs:
             content:
               type: string
               description: 内容描述

        2. 简写格式:
           inputs:
             content: string
        """
        if not inputs_dict:
            return {}

        inputs = {}
        for name, spec in inputs_dict.items():
            if isinstance(spec, dict):
                inputs[name] = PromptyInput(
                    name=name,
                    type=spec.get('type', 'string'),
                    description=spec.get('description', ''),
                    default=spec.get('default'),
                    required=spec.get('required', True)
                )
            else:
                # 简写形式: input_name: type
                inputs[name] = PromptyInput(
                    name=name,
                    type=str(spec) if spec else 'string'
                )

        return inputs

    @classmethod
    def _parse_messages(cls, template: str) -> List[PromptyMessage]:
        """
        解析消息模板

        支持格式:
        ```
        system:
        系统消息内容...

        user:
        用户消息内容...

        assistant:
        助手消息内容...
        ```

        如果没有角色标记，整体作为 user 消息

        Args:
            template: 模板内容

        Returns:
            List[PromptyMessage]: 消息列表
        """
        if not template:
            return []

        messages = []

        # 按角色标记分割
        parts = cls.ROLE_PATTERN.split(template)

        # parts 结构: ['可能的前缀内容', 'system', '内容1', 'user', '内容2', ...]
        # 如果第一个部分是空或只有空白，跳过
        # 如果第一个部分有内容但没有角色，作为 user 消息

        if len(parts) > 1:
            # 检查第一个部分（角色标记之前的内容）
            prefix = parts[0].strip()
            if prefix:
                # 有前缀内容，作为 user 消息
                messages.append(PromptyMessage(
                    role='user',
                    content=prefix
                ))

            # 处理角色-内容对
            roles = parts[1::2]  # 角色列表
            contents = parts[2::2]  # 内容列表

            for role, content in zip(roles, contents):
                content = content.strip()
                if content:
                    messages.append(PromptyMessage(
                        role=role.strip(),
                        content=content
                    ))
        else:
            # 没有角色标记，整体作为 user 消息
            template = template.strip()
            if template:
                messages.append(PromptyMessage(
                    role='user',
                    content=template
                ))

        return messages
