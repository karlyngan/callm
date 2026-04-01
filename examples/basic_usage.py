"""
callm 基础使用示例

这个示例展示了如何使用 callm 进行基础的LLM调用
"""

from callm import LLMFactory


def example_basic_chat():
    """基础对话示例"""
    print("=" * 60)
    print("示例1: 基础对话")
    print("=" * 60)

    # 创建调用器
    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

    # 构建对话消息
    messages = [
        {"role": "system", "content": "你是一个有帮助的助手"},
        {"role": "user", "content": "用一句话介绍Python编程语言"}
    ]

    # 调用模型
    response = caller.generate(messages)

    print(f"生成内容: {response['generation']}")
    print(f"结束原因: {response['finish_reason']}")
    print()


def example_multi_turn_chat():
    """多轮对话示例"""
    print("=" * 60)
    print("示例2: 多轮对话")
    print("=" * 60)

    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

    # 构建多轮对话
    messages = [
        {"role": "system", "content": "你是一个编程助手"},
        {"role": "user", "content": "什么是Python?"},
        {"role": "assistant", "content": "Python是一种高级编程语言..."},
        {"role": "user", "content": "它有什么优点?"}
    ]

    response = caller.generate(messages)
    print(f"助手回复: {response['generation']}")
    print()


def example_convenience_method():
    """便捷方法示例"""
    print("=" * 60)
    print("示例3: 使用便捷方法直接获取文本")
    print("=" * 60)

    caller = LLMFactory.create("openai_caller", model_name="qwen_flash")

    messages = [
        {"role": "user", "content": "写一个Python函数计算斐波那契数列的第n项"}
    ]

    # 使用便捷方法直接获取生成文本
    text = caller.get_llm_response(messages)
    print(f"生成的代码:\n{text}")
    print()


def example_parameter_update():
    """动态更新参数示例"""
    print("=" * 60)
    print("示例4: 动态更新模型参数")
    print("=" * 60)

    caller = LLMFactory.create("openai_caller", model_name="qwen_plus")

    # 查看当前参数
    print(f"当前参数: {caller.caller_params}")

    # 更新参数
    caller.update_caller_params({
        "temperature": 0.8,  # 增加创造性
        "max_tokens": 500    # 限制输出长度
    })

    print(f"更新后参数: {caller.caller_params}")

    messages = [
        {"role": "user", "content": "创作一首关于代码的短诗"}
    ]

    response = caller.generate(messages)
    print(f"\n生成的诗歌:\n{response['generation']}")
    print()


def example_different_models():
    """使用不同模型示例"""
    print("=" * 60)
    print("示例5: 使用不同的模型")
    print("=" * 60)

    models = ["qwen_plus", "qwen_flash"]

    for model_name in models:
        print(f"\n使用模型: {model_name}")
        caller = LLMFactory.create("openai_caller", model_name=model_name)

        messages = [
            {"role": "user", "content": "1+1等于几？"}
        ]

        response = caller.generate(messages)
        print(f"回答: {response['generation']}")


if __name__ == "__main__":
    print("\n🚀 callm 基础使用示例\n")

    try:
        # 运行所有示例
        example_basic_chat()
        example_multi_turn_chat()
        example_convenience_method()
        example_parameter_update()
        example_different_models()

        print("=" * 60)
        print("✅ 所有示例运行完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print("\n请检查:")
        print("1. API密钥是否已配置 (configs/key_config.yaml 或环境变量)")
        print("2. 网络连接是否正常")
        print("3. 模型配置文件是否存在")
