"""
租房AI Agent - 主程序入口

使用方法:
    方式1: 交互式运行
        python main.py

    方式2: 直接查询
        python main.py "我想在朝阳区租一个3000元左右的一室一厅"

    方式3: Python代码调用
        from agent import search_houses, chat_houses
        result = search_houses("你的需求描述")
        print(chat_houses("你的需求描述"))
"""
import sys
import os
from agent import HouseRentingAgent, search_houses, chat_houses


def print_banner():
    """打印欢迎界面"""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║           [房源] 智能租房AI助手 v1.0                       ║
    ║                                                           ║
    ║   根据您的需求，自动分析并推荐最合适的房源                 ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_help():
    """打印帮助信息"""
    help_text = """
使用示例:
    - 我想在朝阳区租个一室一厅，预算4000左右，离地铁近一点
    - 海淀区两室一厅，精装修，预算6000-8000，近期入住
    - 望京附近开间，预算3000以内，有优惠活动优先
    - 丰台科技园附近，两室，可以接受合租

输入 'quit' 或 'exit' 退出程序
输入 'help' 查看帮助
    """
    print(help_text)


def interactive_mode():
    """交互模式"""
    print_banner()
    print_help()

    agent = HouseRentingAgent()

    while True:
        print("\n" + "=" * 60)
        user_input = input("\n请输入您的租房需求: ").strip()

        if not user_input:
            continue

        if user_input.lower() in ['quit', 'exit', '退出', 'q']:
            print("\n感谢使用，祝您找到满意的房源！[家]")
            break

        if user_input.lower() in ['help', '帮助', 'h']:
            print_help()
            continue

        try:
            # 执行搜索并输出结果
            print("\n正在为您分析...")
            result_text = agent.chat(user_input)
            print(result_text)

        except Exception as e:
            print(f"\n[失败] 发生错误: {e}")
            print("请检查:")
            print("  1. 是否设置了 ANTHROPIC_API_KEY 环境变量")
            print("  2. 网络连接是否正常")


def single_query(query: str):
    """单次查询模式"""
    print(f"\n查询: {query}\n")
    try:
        result_text = chat_houses(query)
        print(result_text)
    except Exception as e:
        print(f"\n[失败] 发生错误: {e}")
        print("\n请确保已设置 ANTHROPIC_API_KEY 环境变量")
        print("例如: export ANTHROPIC_API_KEY='your-api-key'")


def demo():
    """运行示例演示"""
    print_banner()
    print("\n🎬 运行示例演示...\n")

    demo_queries = [
        "我想在朝阳区租一个一室一厅，预算4000元左右，离地铁近",
        "海淀区中关村附近，两室一厅，预算7000以内，精装修",
        "望京开间，预算3000左右，有优惠活动的优先考虑",
    ]

    agent = HouseRentingAgent()

    for i, query in enumerate(demo_queries, 1):
        print(f"\n{'='*60}")
        print(f"示例 {i}/{len(demo_queries)}")
        print(f"{'='*60}")
        print(f"\n用户需求: {query}\n")

        result = agent.search(query, verbose=True)
        print("\n" + agent.recommender.format_recommendation_text(result))

        if i < len(demo_queries):
            input("\n按 Enter 继续下一个示例...")


def check_setup():
    """检查环境配置"""
    api_key = os.getenv("ANTHROPIC_API_KEY")

    if not api_key:
        print("\n[警告] 警告: 未检测到 ANTHROPIC_API_KEY 环境变量")
        print("\n请设置您的API密钥:")
        print("  Windows CMD:    set ANTHROPIC_API_KEY=your-api-key")
        print("  Windows PowerShell: $env:ANTHROPIC_API_KEY='your-api-key'")
        print("  Linux/Mac:      export ANTHROPIC_API_KEY='your-api-key'")
        print("\n或者创建 .env 文件并添加:")
        print("  ANTHROPIC_API_KEY=your-api-key")
        return False

    print(f"[OK] API密钥已配置: {api_key[:8]}...")
    return True


if __name__ == "__main__":
    # 检查配置
    if not check_setup():
        sys.exit(1)

    # 处理命令行参数
    if len(sys.argv) == 1:
        # 无参数，进入交互模式
        interactive_mode()
    elif sys.argv[1] in ['--demo', '-d']:
        # 演示模式
        demo()
    elif sys.argv[1] in ['--help', '-h']:
        # 帮助
        print_banner()
        print_help()
        print("\n命令行参数:")
        print("  python main.py          进入交互模式")
        print("  python main.py '需求'   执行单次查询")
        print("  python main.py --demo   运行示例演示")
        print("  python main.py --help   显示帮助信息")
    else:
        # 直接查询
        query = " ".join(sys.argv[1:])
        single_query(query)
