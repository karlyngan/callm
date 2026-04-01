# callm

**Unified LLM Calling Manager** — Call any LLM with structured prompt management.

[English](#features) | [中文](#中文说明)

```bash
pip install callm
```

```python
from callm import LLMFactory

caller = LLMFactory.create("openai_caller", model_name="qwen_plus")
response = caller.generate([
    {"role": "user", "content": "Hello!"}
])
print(response['generation'])
```

## Why callm?

|  | OpenAI SDK | LiteLLM | **callm** |
|---|---|---|---|
| Multi-provider | OpenAI only | 100+ models | Qwen, OpenAI, DeepSeek, Ollama, Gemini |
| **Prompt management** | None | None | **Prompty templates** (versioned, reusable) |
| **Batch processing** | Manual | None | **Built-in BatchJobManager** (50% cost) |
| Local models | No | Yes | Ollama support |
| Config management | Manual | Manual | **CLI + Python API** |

## Features

- **Unified interface** — One API for OpenAI, Qwen, DeepSeek, Ollama, Gemini, and more
- **Prompty templates** — Version-controlled prompt management with Jinja2 rendering
- **Batch API** — Process large datasets at 50% of real-time cost
- **Auto-retry** — Built-in exponential backoff with tenacity
- **CLI tool** — `callm init`, `callm keys set`, `callm models add`
- **Extensible** — Register custom callers with `@LLMFactory.register()`

## Quick Start

### 1. Install & Initialize

```bash
pip install callm
callm init
```

### 2. Configure API Keys

```bash
# Via CLI
callm keys set dashscope --api-key sk-your-key-here
callm keys set openai --api-key sk-your-key-here

# Or via environment variables
export DASHSCOPE_API_KEY="sk-your-key-here"
export OPENAI_API_KEY="sk-your-key-here"
```

### 3. Add Model Configs

```bash
callm models add qwen_plus --provider dashscope --model qwen-plus
callm models add gpt4o --provider openai --model gpt-4o
```

Or programmatically:

```python
import callm

callm.init()
callm.keys.set("dashscope", api_key="sk-xxx")
callm.models.add("qwen_plus", provider="dashscope", model_name="qwen-plus")
```

### 4. Use It

```python
from callm import LLMFactory

caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

messages = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Explain Python in one sentence."}
]

response = caller.generate(messages)
print(response['generation'])
```

## Prompty Templates

callm's killer feature — structured, reusable prompt templates:

```yaml
# prompts/summarizer.prompty
---
name: summarizer
description: Text summarization prompt
model:
  api: chat
  configuration:
    model: qwen-plus
  parameters:
    temperature: 0.3
    max_tokens: 2000
inputs:
  content:
    type: string
    required: true
---

system:
You are an expert summarizer. Be concise and precise.

user:
Summarize the following text:

{{ content }}
```

```python
from callm import PromptyLoader

loader = PromptyLoader.from_file("prompts/summarizer.prompty")

# Render + call in one step
response = loader.generate({"content": "Your long text here..."})
print(response['generation'])
```

## Batch Processing

Process thousands of requests at 50% cost:

```python
from callm import PromptyLoader
from callm.batch import BatchJobManager

manager = BatchJobManager()
loader = PromptyLoader.from_file("prompts/task.prompty")

dataset = [
    {"content": "Text 1"},
    {"content": "Text 2"},
    # ... thousands more
]

result = manager.process_with_prompty(
    prompty_loader=loader,
    dataset=dataset,
    output_dir="output/"
)
```

## Supported Providers

| Provider | Models | Config Key |
|----------|--------|-----------|
| Alibaba DashScope | Qwen Plus, Flash, Max | `dashscope` |
| OpenAI | GPT-4o, GPT-4, GPT-3.5 | `openai` |
| DeepSeek | DeepSeek-V3 | `deepseek` |
| Google | Gemini Flash | `gemini` |
| Ollama (local) | LLaMA, Mistral, etc. | `ollama` |

## Extending

Register your own caller:

```python
from callm.base import LLMCaller
from callm.registry import LLMFactory

@LLMFactory.register("my_caller")
class MyCaller(LLMCaller):
    def __init__(self, model_name):
        super().__init__(model_name)
        # your setup

    def generate(self, inputs):
        # your logic
        return {"generation": "...", "finish_reason": "stop"}
```

## CLI Reference

```bash
callm init                                          # Initialize config directory
callm keys set <provider> --api-key <key>           # Set API key
callm keys list                                     # List configured keys
callm keys test <provider>                          # Test connectivity
callm keys remove <provider>                        # Remove key
callm models add <name> --provider <p> --model <m>  # Add model config
callm models list                                   # List models
callm models remove <name>                          # Remove model
callm prompty create <name> --model <m>             # Create prompty template
callm prompty list                                  # List templates
```

---

## 中文说明

callm 是一个统一的大语言模型调用管理器，核心优势：

1. **Prompty 模板系统** — 结构化的 prompt 管理，支持版本控制和 Jinja2 渲染
2. **多模型统一调用** — 一套代码调用 Qwen、OpenAI、DeepSeek、Ollama、Gemini
3. **批量处理** — 内置 Batch API 支持，成本仅为实时调用的 50%
4. **命令行 + 代码双操作** — CLI 和 Python API 均可管理配置

### 快速上手

```bash
pip install callm
callm init
callm keys set dashscope --api-key sk-你的密钥
```

```python
from callm import LLMFactory

caller = LLMFactory.create("openai_caller", model_name="qwen_plus")
response = caller.generate([{"role": "user", "content": "你好"}])
print(response['generation'])
```

## License

MIT
