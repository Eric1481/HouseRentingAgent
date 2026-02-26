"""主Agent模块 - 协调各组件完成租房推荐任务"""
from typing import Optional
from models import RecommendationResult
from requirement_analyzer import RequirementAnalyzer
from data_source import get_data_source, MockDataSource
from decision_engine import DecisionEngine
from recommender import Recommender


class HouseRentingAgent:
    """
    租房AI Agent - 全自动推理决策系统

    工作流程：
    1. 接收用户自然语言查询
    2. 分析需求，提取结构化参数
    3. 调用数据源API获取房源
    4. 决策引擎多维度评分
    5. 生成Top5推荐及解释
    """

    def __init__(self):
        self.analyzer = RequirementAnalyzer()
        self.data_source = get_data_source()
        self.decision_engine = DecisionEngine()
        self.recommender = Recommender()
        self.conversation_history = []

    def search(
        self,
        user_query: str,
        verbose: bool = False
    ) -> RecommendationResult:
        """
        主搜索方法 - 全自动处理用户查询

        Args:
            user_query: 用户的自然语言描述
            verbose: 是否打印详细过程

        Returns:
            RecommendationResult: 完整推荐结果
        """
        if verbose:
            print(f"\n{'='*60}")
            print("[开始] 处理用户查询...")
            print(f"{'='*60}")
            print(f"\n用户输入: {user_query}")

        # Step 1: 需求分析
        if verbose:
            print("\n[Step 1/5] 正在分析需求...")

        requirements = self.analyzer.analyze(user_query)

        if verbose:
            print(f"[OK] 解析完成:")
            print(f"  - 预算: {requirements.budget_min or '不限'} - {requirements.budget_max or '不限'} 元/月")
            print(f"  - 区域: {', '.join(requirements.preferred_districts) or '不限'}")
            print(f"  - 户型: {', '.join([rt.value for rt in requirements.preferred_room_types]) or '不限'}")

        # Step 2: 生成搜索参数
        if verbose:
            print("\n[Step 2/5] 生成搜索参数...")

        search_params = self.analyzer.generate_search_params(requirements)

        if verbose:
            print(f"[OK] 搜索参数: {search_params}")

        # Step 3: 获取数据
        if verbose:
            print("\n[Step 3/5] 调用数据源API获取房源...")

        try:
            listings = self.data_source.search(search_params)
            if verbose:
                print(f"[OK] 获取到 {len(listings)} 套房源")
        except Exception as e:
            print(f"[ERR] 数据源调用失败: {e}")
            # 回退到模拟数据
            if verbose:
                print("  回退到模拟数据源...")
            mock_source = MockDataSource()
            listings = mock_source.search(search_params)
            if verbose:
                print(f"[OK] 从模拟数据源获取到 {len(listings)} 套房源")

        # Step 4: 决策评估
        if verbose:
            print("\n[Step 4/5] 决策引擎评估房源...")

        scored_listings = self.decision_engine.evaluate(listings, requirements)

        if verbose and scored_listings:
            print(f"[OK] 评估完成，最高匹配度: {scored_listings[0].match_score}/10")
            print(f"  评分分布: 优秀(≥8): {sum(1 for l in scored_listings if l.match_score >= 8)}, "
                  f"良好(6-8): {sum(1 for l in scored_listings if 6 <= l.match_score < 8)}, "
                  f"一般(<6): {sum(1 for l in scored_listings if l.match_score < 6)}")

        # Step 5: 生成推荐
        if verbose:
            print("\n[Step 5/5] 生成推荐结果...")

        result = self.recommender.generate_recommendation(
            query=user_query,
            requirements=requirements,
            listings=scored_listings
        )

        if verbose:
            print(f"[OK] 推荐完成！为您精选了 {len(result.recommendations)} 套优质房源")
            print(f"\n{'='*60}")

        # 记录对话历史
        self.conversation_history.append({
            "query": user_query,
            "result": result
        })

        return result

    def chat(self, user_query: str) -> str:
        """
        对话式交互接口 - 返回格式化的推荐文本

        Args:
            user_query: 用户查询

        Returns:
            str: 格式化的推荐报告
        """
        result = self.search(user_query, verbose=True)
        return self.recommender.format_recommendation_text(result)

    def get_history(self) -> list:
        """获取对话历史"""
        return self.conversation_history

    def refine_search(
        self,
        additional_requirements: str
    ) -> RecommendationResult:
        """
        基于上一次搜索进行细化

        Args:
            additional_requirements: 额外的要求或调整

        Returns:
            RecommendationResult: 新的推荐结果
        """
        if not self.conversation_history:
            return self.search(additional_requirements)

        # 结合上一次的查询和新的要求
        last_query = self.conversation_history[-1]["query"]
        combined_query = f"{last_query}，另外：{additional_requirements}"

        return self.search(combined_query, verbose=True)


# 便捷函数
def search_houses(query: str, verbose: bool = True) -> RecommendationResult:
    """
    快速搜索函数

    Args:
        query: 租房需求描述
        verbose: 是否打印详细过程

    Returns:
        RecommendationResult: 推荐结果
    """
    agent = HouseRentingAgent()
    return agent.search(query, verbose=verbose)


def chat_houses(query: str) -> str:
    """
    对话式搜索函数

    Args:
        query: 租房需求描述

    Returns:
        str: 格式化的推荐报告
    """
    agent = HouseRentingAgent()
    return agent.chat(query)
