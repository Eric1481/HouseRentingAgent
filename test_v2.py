"""测试Agent V2的新功能"""
from memory import MemoryManager, UserProfile
from tools import get_tool_registry
from planner import Planner
from react_agent import ReActAgent
from agent_v2 import HouseRentingAgentV2, search_houses_v2
from models import UserRequirements


def test_memory():
    """测试记忆系统"""
    print("\n" + "=" * 60)
    print("[测试] 记忆系统")
    print("=" * 60)

    memory = MemoryManager(user_id="test_user")

    # 测试短期记忆
    print("\n1. 短期记忆测试")
    memory.short_term.add("test_key", "test_value")
    value = memory.short_term.get("test_key")
    print(f"   存储/读取: {'通过' if value == 'test_value' else '失败'}")

    memory.short_term.add_thought("用户想要一室一厅", step=0)
    memory.short_term.add_action("search_houses", {"location": "朝阳区"}, step=1)
    memory.short_term.add_observation({"count": 10}, step=1)

    context = memory.short_term.get_context()
    print(f"   上下文生成: {'通过' if '思考' in context else '失败'}")

    # 测试长期记忆
    print("\n2. 长期记忆测试")
    req = UserRequirements(
        budget_min=3000,
        budget_max=5000,
        preferred_districts=["朝阳区", "海淀区"],
        preferred_room_types=[],
        raw_query="测试"
    )

    memory.update_from_interaction(req)
    profile = memory.get_user_profile()

    print(f"   用户画像创建: {'通过' if profile else '失败'}")
    print(f"   预算历史: {len(profile.budget_history)} 条记录")
    print(f"   偏好区域: {profile.preferred_districts}")

    summary = memory.get_full_context()
    print(f"   上下文摘要: {'通过' if len(summary) > 0 else '失败'}")

    return True


def test_tools():
    """测试工具系统"""
    print("\n" + "=" * 60)
    print("[测试] 工具系统")
    print("=" * 60)

    registry = get_tool_registry()

    # 测试工具注册
    print("\n1. 工具注册测试")
    tools = registry.get_all_tools()
    print(f"   注册工具数量: {len(tools)}")
    for tool in tools:
        print(f"   - {tool['name']}: {tool['description'][:30]}...")

    # 测试工具执行
    print("\n2. 工具执行测试")

    # 搜索房源
    result = registry.execute("search_houses", {
        "location": "朝阳区",
        "max_price": 5000,
        "limit": 5
    })
    print(f"   search_houses: {'成功' if result['success'] else '失败'}")
    if result['success']:
        print(f"   找到房源: {result['result']['count']} 套")

    # 价格分析
    result = registry.execute("analyze_price", {
        "house_id": "test123",
        "house_price": 4500,
        "area": 60,
        "district": "朝阳区"
    })
    print(f"   analyze_price: {'成功' if result['success'] else '失败'}")
    if result['success']:
        print(f"   价格评估: {result['result']['assessment']}")

    return True


def test_planner():
    """测试规划模块"""
    print("\n" + "=" * 60)
    print("[测试] 规划模块")
    print("=" * 60)

    planner = Planner()

    # 测试任务分解
    print("\n1. 任务分解测试")
    query = "我想在朝阳区租一个一室一厅，预算4000左右"
    plan = planner.decompose(query)

    print(f"   查询: {query}")
    print(f"   子任务数量: {len(plan.subtasks)}")

    for i, task in enumerate(plan.subtasks, 1):
        deps = f" (依赖: {', '.join(task.dependencies)})" if task.dependencies else ""
        tool = f" [工具: {task.tool_name}]" if task.tool_name else ""
        print(f"   {i}. {task.description}{tool}{deps}")

    # 测试计划执行模拟
    print("\n2. 计划执行模拟")

    # 模拟完成前几个任务
    for task in plan.subtasks[:3]:
        task.status = "completed"

    next_task = plan.get_next_pending_task()
    if next_task:
        print(f"   下一任务: {next_task.description}")

    progress = plan.get_progress()
    print(f"   进度: {progress}")

    return True


def test_react():
    """测试ReAct Agent"""
    print("\n" + "=" * 60)
    print("[测试] ReAct Agent")
    print("=" * 60)

    agent = ReActAgent(user_id="test_user")

    query = "朝阳区一室一厅，预算4000"
    print(f"\n查询: {query}")
    print("运行ReAct循环（简化版）...\n")

    try:
        # 运行ReAct（限制步数）
        result = agent.run(query, verbose=True)

        print(f"\n执行步数: {result['steps']}")
        print(f"是否完成: {result['is_complete']}")
        if result['final_answer']:
            print(f"最终答案: {result['final_answer'][:100]}...")

        return True
    except Exception as e:
        print(f"ReAct执行出错: {e}")
        return False


def test_agent_v2():
    """测试Agent V2完整功能"""
    print("\n" + "=" * 60)
    print("[测试] Agent V2 完整功能")
    print("=" * 60)

    agent = HouseRentingAgentV2(user_id="test_user_v2")

    # 测试工具查询
    print("\n1. 工具直接调用")
    result = agent.execute_tool("search_houses", {
        "location": "海淀区",
        "room_type": "2bedroom",
        "limit": 3
    })
    print(f"   结果: {result}")

    # 测试线性搜索
    print("\n2. 线性搜索模式")
    result = agent.search(
        "海淀区两室一厅，预算7000",
        use_react=False,
        verbose=True
    )
    print(f"\n   找到 {result.total_found} 套房源")
    print(f"   推荐 {len(result.recommendations)} 套")

    # 测试记忆
    print("\n3. 记忆功能")
    profile = agent.get_user_profile()
    print(f"   用户ID: {profile.user_id}")
    print(f"   历史查询: {len(profile.budget_history)} 次")

    return True


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("Agent V2 功能测试套件")
    print("=" * 60)

    tests = [
        ("记忆系统", test_memory),
        ("工具系统", test_tools),
        ("规划模块", test_planner),
        # ("ReAct Agent", test_react),  # 可选，需要API调用
        ("Agent V2", test_agent_v2),
    ]

    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n[错误] {name} 测试失败: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    # 汇总
    print("\n" + "=" * 60)
    print("测试汇总")
    print("=" * 60)

    for name, success in results:
        status = "[通过]" if success else "[失败]"
        print(f"{status} {name}")

    passed = sum(1 for _, s in results if s)
    total = len(results)
    print(f"\n总计: {passed}/{total} 通过")


if __name__ == "__main__":
    main()
