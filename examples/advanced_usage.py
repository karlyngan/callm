"""
callm 高级使用示例

展示更复杂的使用场景和技巧
"""

from callm import LLMFactory
import json


def example_structured_output():
    """结构化输出示例"""
    print("=" * 60)
    print("示例1: 生成结构化JSON输出")
    print("=" * 60)

    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

    messages = [
        {
            "role": "system",
            "content": "你是一个数据分析助手。请以JSON格式返回结果。"
        },
        {
            "role": "user",
            "content": """
分析以下文本并提取关键信息，返回JSON格式：
"Python是一种解释型、面向对象、动态类型的编程语言，创建于1991年。"

返回格式：
{
    "language": "语言名称",
    "type": "类型",
    "year": "创建年份"
}
"""
        }
    ]

    response = caller.generate(messages)
    print(f"生成的JSON:\n{response['generation']}")

    # 尝试解析JSON
    try:
        data = json.loads(response['generation'])
        print(f"\n解析成功: {data}")
    except:
        print("\n注意: 响应可能包含额外文本，需要提取JSON部分")
    print()


def example_retry_mechanism():
    """重试机制示例"""
    print("=" * 60)
    print("示例2: 自动重试机制")
    print("=" * 60)

    caller = LLMFactory.create("openai_caller", model_name="qwen_flash")

    print("内置tenacity重试机制，API调用失败会自动重试最多5次")
    print("使用指数退避策略，等待时间逐渐增加\n")

    messages = [
        {"role": "user", "content": "解释什么是重试机制"}
    ]

    response = caller.generate(messages)
    print(f"回答: {response['generation']}")
    print()


def example_long_context():
    """长上下文处理示例"""
    print("=" * 60)
    print("示例3: 处理长上下文")
    print("=" * 60)

    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

    # 构建包含长上下文的对话
    long_context = """
    这是一段很长的上下文信息...
    包含了大量的背景知识和细节...
    """ * 10  # 重复10次模拟长文本

    messages = [
        {"role": "system", "content": "你是一个文本分析助手"},
        {"role": "user", "content": f"总结以下内容的主要观点:\n{long_context}"}
    ]

    response = caller.generate(messages)
    print(f"总结: {response['generation'][:200]}...")  # 只显示前200字符
    print()


def example_batch_processing():
    """批量处理示例"""
    print("=" * 60)
    print("示例4: 批量处理多个请求")
    print("=" * 60)

    caller = LLMFactory.create("openai_caller", model_name="qwen_flash")

    # 批量问题
    questions = [
        "什么是机器学习?",
        "什么是深度学习?",
        "什么是自然语言处理?"
    ]

    print("处理批量问题...")
    results = []

    for i, question in enumerate(questions, 1):
        print(f"\n问题 {i}: {question}")

        messages = [{"role": "user", "content": question}]
        response = caller.generate(messages)

        answer = response['generation']
        results.append({"question": question, "answer": answer})

        print(f"回答: {answer[:100]}...")  # 显示前100字符

    print(f"\n✅ 批量处理完成，共处理 {len(results)} 个问题")
    print()


def example_custom_config():
    """自定义配置示例"""
    print("=" * 60)
    print("示例5: 使用自定义配置目录")
    print("=" * 60)

    # 可以指定自定义配置目录
    # caller = LLMFactory.create(
    #     "openai_caller",
    #     model_name="qwen_plus",
    #     config_dir="/path/to/custom/configs"
    # )

    print("支持通过config_dir参数指定自定义配置目录")
    print("这在多环境部署时非常有用\n")

    # 使用环境变量
    import os
    print("也可以通过环境变量设置:")
    print("export CALLM_CONFIG_DIR=/path/to/configs")
    print()


def example_error_handling():
    """错误处理示例"""
    print("=" * 60)
    print("示例6: 错误处理最佳实践")
    print("=" * 60)

    try:
        # 尝试使用不存在的模型
        caller = LLMFactory.create("openai_caller", model_name="nonexistent_model")

    except FileNotFoundError as e:
        print(f"配置文件不存在: {e}")
        print("解决方案: 确保模型配置文件存在")

    except Exception as e:
        print(f"其他错误: {e}")

    print("\n推荐的错误处理模式:")
    print("""
try:
    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")
    response = caller.generate(messages)
except FileNotFoundError:
    # 处理配置文件缺失
    pass
except Exception as e:
    # 处理API调用失败等其他错误
    logger.error(f"LLM调用失败: {e}")
""")
    print()


if __name__ == "__main__":
    print("\n🔥 callm 高级使用示例\n")

    try:
        example_structured_output()
        example_retry_mechanism()
        example_long_context()
        example_batch_processing()
        example_custom_config()
        example_error_handling()

        print("=" * 60)
        print("✅ 所有高级示例运行完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print("\n提示: 某些示例需要正确配置API密钥才能运行")
