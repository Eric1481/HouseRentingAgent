"""快速测试租房AI Agent"""
from agent import HouseRentingAgent


def test_basic():
    """测试基本功能"""
    print("=" * 60)
    print("[测试] 租房AI Agent")
    print("=" * 60)

    agent = HouseRentingAgent()

    # 测试查询
    query = "我想在朝阳区租一个一室一厅，预算4000元左右，离地铁近一点"

    print(f"\n测试查询: {query}")
    print("-" * 60)

    try:
        result = agent.search(query, verbose=True)

        print(f"\n[通过] 测试通过!")
        print(f"   解析到需求: 预算 {result.parsed_requirements.budget_min}-{result.parsed_requirements.budget_max} 元")
        print(f"   找到房源: {result.total_found} 套")
        print(f"   推荐数量: {len(result.recommendations)} 套")

        if result.recommendations:
            top = result.recommendations[0]
            print(f"\n   Top 1 推荐:")
            print(f"   - {top.title}")
            print(f"   - 匹配度: {top.match_score}/10")
            print(f"   - 月租: {top.effective_monthly_rent} 元")
            print(f"   - 位置: {top.district}")

        return True

    except Exception as e:
        print(f"\n[失败] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_modules():
    """测试各个模块是否正常导入"""
    print("\n" + "=" * 60)
    print("[模块] 模块导入测试")
    print("=" * 60)

    tests = [
        ("config", "Config"),
        ("models", "UserRequirements, HouseListing"),
        ("requirement_analyzer", "RequirementAnalyzer"),
        ("data_source", "MockDataSource"),
        ("decision_engine", "DecisionEngine"),
        ("recommender", "Recommender"),
        ("agent", "HouseRentingAgent"),
    ]

    all_passed = True
    for module_name, items in tests:
        try:
            module = __import__(module_name)
            print(f"  [OK] {module_name:20s} - {items}")
        except Exception as e:
            print(f"  [ERR] {module_name:20s} - 错误: {e}")
            all_passed = False

    return all_passed


if __name__ == "__main__":
    # 先测试模块导入
    modules_ok = test_modules()

    if modules_ok:
        # 再测试基本功能
        basic_ok = test_basic()

        print("\n" + "=" * 60)
        if basic_ok:
            print("[完成] 所有测试通过! Agent已就绪")
        else:
            print("[警告] 功能测试未通过，请检查配置")
        print("=" * 60)
    else:
        print("\n[警告] 模块导入失败，请检查依赖安装")
