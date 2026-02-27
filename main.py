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
from agent_v2 import HouseRentingAgentV2, search_houses_v2, chat_houses_v2


def print_banner():
    """打印欢迎界面"""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║           [房源] 智能租房AI助手 v2.0                       ║
    ║                                                           ║
    ║   新增：ReAct模式 + 长短期记忆 + 工具系统 + 任务规划      ║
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

命令:
    quit/exit   退出程序
    help        查看帮助
    memory      查看用户画像 (仅V2模式)

命令行参数:
    --v2        使用Agent V2模式
    --demo      运行示例演示
    --test      运行V2功能测试
    --help      显示帮助信息
    """
    print(help_text)


def interactive_mode(use_v2=False):
    """交互模式"""
    print_banner()
    print_help()

    if use_v2:
        print("\n[模式] 使用Agent V2 (ReAct + 记忆系统)")
        agent = HouseRentingAgentV2(user_id="interactive_user")
        chat_func = agent.chat
    else:
        print("\n[模式] 使用Agent V1 (线性流程)")
        agent = HouseRentingAgent()
        chat_func = agent.chat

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

        if user_input.lower() in ['memory', '记忆'] and use_v2:
            # 查看记忆
            print("\n[用户画像]")
            print(agent.get_memory_summary())
            continue

        try:
            # 执行搜索并输出结果
            print("\n正在为您分析...")
            result_text = chat_func(user_input)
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
    print("\n[演示] 运行示例演示...\n")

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


def run_tests():
    """运行V2功能测试"""
    import subprocess
    print("\n运行Agent V2功能测试...\n")
    subprocess.run([sys.executable, "test_v2.py"])


if __name__ == "__main__":
    # 检查配置
    if not check_setup():
        sys.exit(1)

    # 处理命令行参数
    if len(sys.argv) == 1:
        # 无参数，进入交互模式(V1)
        interactive_mode(use_v2=False)
    elif sys.argv[1] == '--v2':
        # 使用V2模式
        if len(sys.argv) > 2:
            # 直接查询
            query = " ".join(sys.argv[2:])
            print(f"\n[Agent V2] 查询: {query}\n")
            result = chat_houses_v2(query)
            print(result)
        else:
            # 交互模式
            interactive_mode(use_v2=True)
    elif sys.argv[1] in ['--demo', '-d']:
        # 演示模式
        demo()
    elif sys.argv[1] in ['--test', '-t']:
        # 测试模式
        run_tests()
    elif sys.argv[1] in ['--help', '-h']:
        # 帮助
        print_banner()
        print_help()
        print("\n命令行参数:")
        print("  python main.py          进入交互模式(V1)")
        print("  python main.py '需求'   执行单次查询(V1)")
        print("  python main.py --v2     进入交互模式(V2 - ReAct)")
        print("  python main.py --v2 '需求'  单次查询(V2)")
        print("  python main.py --demo   运行示例演示")
        print("  python main.py --test   运行V2功能测试")
        print("  python main.py --help   显示帮助信息")
    else:
        # 直接查询(V1)
        query = " ".join(sys.argv[1:])
        single_query(query)
