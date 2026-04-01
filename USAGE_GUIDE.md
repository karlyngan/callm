# LLM Router 使用指南

## 📦 在macOS本地安装和测试

### 1. 下载项目到本地

将整个 `llm-router` 目录从服务器下载到您的macOS电脑。

### 2. 安装依赖

```bash
cd llm-router

# 方式1: 使用pip直接安装（推荐开发使用）
pip install -e .

# 方式2: 只安装依赖
pip install -r requirements.txt

# 可选: 安装rich美化输出
pip install rich
```

### 3. 配置API密钥

#### 方式1: 配置文件（推荐）

编辑 `configs/key_config.yaml`：

```yaml
dashcode:
  api_key: "你的阿里云DashScope API密钥"
  base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"
```

#### 方式2: 环境变量

```bash
# 在 ~/.zshrc 或 ~/.bash_profile 中添加
export DASHSCOPE_API_KEY="你的API密钥"

# 使配置生效
source ~/.zshrc  # 或 source ~/.bash_profile
```

### 4. 快速测试

```bash
# 运行快速测试脚本
python quick_test.py

# 如果一切正常，您会看到：
# ✓ 测试1: 导入模块
# ✓ 测试2: 列出可用调用器
# ✓ 测试3: 配置加载
# ✓ 测试4: 创建调用器实例
# ✓ 测试5: API调用测试（可选）
```

### 5. 运行示例

```bash
# 基础使用示例
python examples/basic_usage.py

# 高级功能示例
python examples/advanced_usage.py
```

## 🚀 基础使用

### 最简单的例子

创建文件 `test_llm.py`：

```python
from llm_router import LLMFactory

# 创建调用器
caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

# 调用模型
messages = [
    {"role": "user", "content": "你好，介绍一下你自己"}
]

response = caller.generate(messages)
print(response['generation'])
```

运行：

```bash
python test_llm.py
```

## 📖 常用操作

### 1. 使用不同的模型

```python
# Qwen Plus (平衡)
caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

# Qwen Flash (快速)
caller = LLMFactory.create("openai_caller", model_name="qwen_flash")

# Qwen3 Max (最强)
caller = LLMFactory.create("openai_caller", model_name="qwen3_max")
```

### 2. 多轮对话

```python
messages = [
    {"role": "system", "content": "你是一个Python编程助手"},
    {"role": "user", "content": "什么是列表推导式？"},
    {"role": "assistant", "content": "列表推导式是Python中创建列表的简洁方式..."},
    {"role": "user", "content": "给我一个例子"}
]

response = caller.generate(messages)
```

### 3. 调整模型参数

```python
caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

# 调整temperature（创造性）和max_tokens（最大长度）
caller.update_caller_params({
    "temperature": 0.8,  # 0-2之间，越高越有创造性
    "max_tokens": 2000   # 最大生成token数
})
```

### 4. 便捷方法

```python
# 直接获取生成文本，无需手动提取
text = caller.get_llm_response(messages)
print(text)
```

## 🛠️ 自定义配置

### 添加新的模型配置

在 `configs/model_configs/` 目录创建新的YAML文件，例如 `my_model.yaml`：

```yaml
framework: "openai"
device: "cuda"
mode: "chat"
model:
  name: "gpt-4"
provider: "openai"
params:
  max_tokens: 4096
  temperature: 0.7
```

使用：

```python
caller = LLMFactory.create("openai_caller", model_name="my_model")
```

### 使用自定义配置目录

```python
caller = LLMFactory.create(
    "openai_caller",
    model_name="qwen_plus",
    config_dir="/path/to/your/configs"
)
```

或设置环境变量：

```bash
export LLM_ROUTER_CONFIG_DIR="/path/to/your/configs"
```

## 🔍 故障排查

### 问题1: 导入失败

```
ModuleNotFoundError: No module named 'llm_router'
```

**解决方案**：
```bash
# 确保在项目目录中
cd llm-router

# 安装包
pip install -e .
```

### 问题2: API调用失败

```
Error: Invalid API key
```

**解决方案**：
1. 检查 `configs/key_config.yaml` 中的API密钥是否正确
2. 或设置环境变量 `export DASHSCOPE_API_KEY="your-key"`

### 问题3: 配置文件未找到

```
FileNotFoundError: 配置文件不存在
```

**解决方案**：
```bash
# 检查配置文件是否存在
ls configs/model_configs/qwen_plus.yaml

# 如果不存在，从模板复制
cp configs/model_configs/qwen_plus.yaml.template configs/model_configs/qwen_plus.yaml
```

### 问题4: 超时错误

```
TimeoutError: Request timed out
```

**解决方案**：
- 检查网络连接
- 增加超时时间（默认3600秒）
- 检查API服务状态

## 📝 最佳实践

### 1. 错误处理

```python
try:
    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")
    response = caller.generate(messages)
    print(response['generation'])
except FileNotFoundError as e:
    print(f"配置文件错误: {e}")
except Exception as e:
    print(f"API调用失败: {e}")
```

### 2. 批量处理

```python
questions = ["问题1", "问题2", "问题3"]

for question in questions:
    messages = [{"role": "user", "content": question}]
    response = caller.generate(messages)
    print(f"Q: {question}")
    print(f"A: {response['generation']}\n")
```

### 3. 日志记录

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    response = caller.generate(messages)
    logger.info(f"API调用成功，生成长度: {len(response['generation'])}")
except Exception as e:
    logger.error(f"API调用失败: {e}")
```

## 📚 更多资源

- **完整文档**: 查看 `README.md`
- **基础示例**: `examples/basic_usage.py`
- **高级示例**: `examples/advanced_usage.py`
- **测试文件**: `tests/test_basic.py`

## 💡 提示

1. **首次使用**: 从 `quick_test.py` 开始，验证安装正确
2. **学习示例**: 运行 `examples/basic_usage.py` 了解基本用法
3. **API密钥**: 确保配置正确的API密钥
4. **网络连接**: 使用阿里云API需要稳定的网络连接
5. **模型选择**: 根据需求选择合适的模型（速度 vs 质量）

## 🆘 获取帮助

如果遇到问题：

1. 查看错误信息和本文档的故障排查部分
2. 运行 `python quick_test.py` 诊断问题
3. 检查 `configs/` 目录下的配置文件
4. 查看示例代码了解正确用法

祝使用愉快！ 🎉
