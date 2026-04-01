"""
callm CLI 命令行工具

用法:
    callm init                              # 初始化配置目录
    callm keys set dashscope --api-key sk-xxx   # 设置 API 密钥
    callm keys list                         # 列出已配置的密钥
    callm keys test dashscope               # 测试密钥连通性
    callm keys remove openai                # 移除密钥
    callm models add gpt4o --provider openai --model gpt-4o
    callm models list
    callm models remove gpt4o
    callm prompty create summarizer --model qwen_plus --system "You are a summarizer."
    callm prompty list
"""
import argparse
import sys
import json


def cmd_init(args):
    """初始化配置目录"""
    from .manage import init
    config_dir = init()
    print(f"✅ 配置目录已就绪: {config_dir}")
    print(f"\n下一步:")
    print(f"  callm keys set dashscope --api-key YOUR_API_KEY")


def cmd_keys_set(args):
    """设置 API 密钥"""
    from .manage import keys
    try:
        keys.set(args.provider, args.api_key, args.base_url)
        print(f"✅ 已设置 {args.provider} 的 API 密钥")
    except ValueError as e:
        print(f"❌ {e}")
        sys.exit(1)


def cmd_keys_list(args):
    """列出 API 密钥"""
    from .manage import keys
    items = keys.list()
    if not items:
        print("暂无配置。使用 'callm keys set <provider> --api-key <key>' 添加。")
        return
    for item in items:
        print(f"  {item['provider']:12s}  key={item['api_key']:20s}  url={item['base_url']}")


def cmd_keys_test(args):
    """测试 API 密钥"""
    from .manage import keys
    print(f"正在测试 {args.provider} ...")
    result = keys.test(args.provider)
    if result["success"]:
        print(f"✅ {result['message']}")
    else:
        print(f"❌ {result['message']}")
        sys.exit(1)


def cmd_keys_remove(args):
    """移除 API 密钥"""
    from .manage import keys
    if keys.remove(args.provider):
        print(f"✅ 已移除 {args.provider}")
    else:
        print(f"❌ 未找到 {args.provider} 的配置")
        sys.exit(1)


def cmd_models_add(args):
    """添加模型配置"""
    from .manage import models

    params = None
    if args.temperature is not None or args.max_tokens is not None:
        params = {}
        if args.temperature is not None:
            params["temperature"] = args.temperature
        if args.max_tokens is not None:
            params["max_tokens"] = args.max_tokens

    models.add(
        name=args.name,
        provider=args.provider,
        model_name=args.model,
        mode=args.mode,
        params=params,
    )
    print(f"✅ 已添加模型配置: {args.name} -> {args.model} ({args.provider})")


def cmd_models_list(args):
    """列出模型配置"""
    from .manage import models
    items = models.list()
    if not items:
        print("暂无模型配置。使用 'callm models add <name> --provider <p> --model <m>' 添加。")
        return
    for item in items:
        print(f"  {item['name']:20s}  model={item['model']:20s}  provider={item['provider']:12s}  mode={item['mode']}")


def cmd_models_remove(args):
    """移除模型配置"""
    from .manage import models
    if models.remove(args.name):
        print(f"✅ 已移除模型配置: {args.name}")
    else:
        print(f"❌ 未找到模型配置: {args.name}")
        sys.exit(1)


def cmd_prompty_create(args):
    """创建 Prompty 模板"""
    from .manage import prompty
    from pathlib import Path

    output_dir = Path(args.output_dir) if args.output_dir else None
    path = prompty.create(
        name=args.name,
        model=args.model,
        system=args.system,
        user=args.user,
        description=args.description or "",
        output_dir=output_dir,
    )
    print(f"✅ 已创建 Prompty 模板: {path}")


def cmd_prompty_list(args):
    """列出 Prompty 模板"""
    from .manage import prompty
    from pathlib import Path

    search_dir = Path(args.dir) if args.dir else None
    items = prompty.list(search_dir)
    if not items:
        print("暂无 Prompty 模板。使用 'callm prompty create <name>' 创建。")
        return
    for item in items:
        print(f"  {item['name']:20s}  {item['description']}")
        print(f"    {item['path']}")


def main():
    parser = argparse.ArgumentParser(
        prog="callm",
        description="callm - Unified LLM Calling Manager",
    )
    subparsers = parser.add_subparsers(dest="command")

    # ---- init ----
    subparsers.add_parser("init", help="初始化配置目录")

    # ---- keys ----
    keys_parser = subparsers.add_parser("keys", help="管理 API 密钥")
    keys_sub = keys_parser.add_subparsers(dest="keys_command")

    # keys set
    ks = keys_sub.add_parser("set", help="设置 API 密钥")
    ks.add_argument("provider", help="提供商名称 (dashscope, openai, deepseek, ...)")
    ks.add_argument("--api-key", required=True, help="API 密钥")
    ks.add_argument("--base-url", default=None, help="API 基础 URL（已知提供商可省略）")

    # keys list
    keys_sub.add_parser("list", help="列出已配置的密钥")

    # keys test
    kt = keys_sub.add_parser("test", help="测试 API 密钥")
    kt.add_argument("provider", help="提供商名称")

    # keys remove
    kr = keys_sub.add_parser("remove", help="移除 API 密钥")
    kr.add_argument("provider", help="提供商名称")

    # ---- models ----
    models_parser = subparsers.add_parser("models", help="管理模型配置")
    models_sub = models_parser.add_subparsers(dest="models_command")

    # models add
    ma = models_sub.add_parser("add", help="添加模型配置")
    ma.add_argument("name", help="配置名称（如 gpt4o, qwen_plus）")
    ma.add_argument("--provider", required=True, help="提供商名称")
    ma.add_argument("--model", required=True, help="实际模型名称（如 gpt-4o）")
    ma.add_argument("--mode", default="chat", help="调用模式 (chat/completion)")
    ma.add_argument("--temperature", type=float, default=None, help="温度参数")
    ma.add_argument("--max-tokens", type=int, default=None, help="最大 token 数")

    # models list
    models_sub.add_parser("list", help="列出模型配置")

    # models remove
    mr = models_sub.add_parser("remove", help="移除模型配置")
    mr.add_argument("name", help="配置名称")

    # ---- prompty ----
    prompty_parser = subparsers.add_parser("prompty", help="管理 Prompty 模板")
    prompty_sub = prompty_parser.add_subparsers(dest="prompty_command")

    # prompty create
    pc = prompty_sub.add_parser("create", help="创建 Prompty 模板")
    pc.add_argument("name", help="模板名称")
    pc.add_argument("--model", default="qwen_plus", help="模型配置名称")
    pc.add_argument("--system", default="You are a helpful assistant.", help="系统消息")
    pc.add_argument("--user", default="{{ content }}", help="用户消息模板")
    pc.add_argument("--description", default="", help="模板描述")
    pc.add_argument("--output-dir", default=None, help="输出目录")

    # prompty list
    pl = prompty_sub.add_parser("list", help="列出 Prompty 模板")
    pl.add_argument("--dir", default=None, help="搜索目录")

    # ---- 解析和路由 ----
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    if args.command == "init":
        cmd_init(args)
    elif args.command == "keys":
        if args.keys_command == "set":
            cmd_keys_set(args)
        elif args.keys_command == "list":
            cmd_keys_list(args)
        elif args.keys_command == "test":
            cmd_keys_test(args)
        elif args.keys_command == "remove":
            cmd_keys_remove(args)
        else:
            keys_parser.print_help()
    elif args.command == "models":
        if args.models_command == "add":
            cmd_models_add(args)
        elif args.models_command == "list":
            cmd_models_list(args)
        elif args.models_command == "remove":
            cmd_models_remove(args)
        else:
            models_parser.print_help()
    elif args.command == "prompty":
        if args.prompty_command == "create":
            cmd_prompty_create(args)
        elif args.prompty_command == "list":
            cmd_prompty_list(args)
        else:
            prompty_parser.print_help()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
