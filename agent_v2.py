"""Agent V2 - 集成记忆、工具、规划、ReAct的完整智能体"""
from typing import Dict, List, Optional, Any
from memory import MemoryManager, UserProfile
from tools import ToolRegistry, get_tool_registry
from planner import Planner, ExecutionPlan
from react_agent import ReActAgent
from models import UserRequirements, RecommendationResult, HouseListing
from requirement_analyzer import RequirementAnalyzer
from decision_engine import DecisionEngine
from recommender import Recommender
from data_source import get_data_source


class HouseRentingAgentV2:
    """
    租房AI Agent V2

    新特性:
    1. 长短期记忆 - 记住用户偏好和历史
    2. 工具系统 - Function Call风格的工具调用
    3. 任务规划 - 自动拆解复杂任务
    4. ReAct模式 - 思考-行动-观察循环
    """

    def __init__(self, user_id: str = "default_user"):
        self.user_id = user_id

        # 核心组件
        self.memory = MemoryManager(user_id=user_id)
        self.tools = get_tool_registry()
        self.planner = Planner()
        self.react_agent = ReActAgent(user_id=user_id)

        # V1兼容组件
        self.analyzer = RequirementAnalyzer()
        self.decision_engine = DecisionEngine()
        self.recommender = Recommender()
        self.data_source = get_data_source()

        # 会话状态
        self.current_plan: Optional[ExecutionPlan] = None
        self.conversation_history: List[Dict] = []

    def search(
        self,
        user_query: str,
        use_react: bool = True,
        verbose: bool = False
    ) -> RecommendationResult:
        """
        主搜索方法

        Args:
            user_query: 用户查询
            use_react: 是否使用ReAct模式（否则使用V1线性流程）
            verbose: 是否打印详细过程

        Returns:
            RecommendationResult: 推荐结果
        """
        if verbose:
            print(f"\n{'=' * 60}")
            print("[Agent V2] 开始处理查询")
            print(f"{'=' * 60}")
            print(f"用户: {self.user_id}")
            print(f"查询: {user_query}")

        # 获取用户画像
        profile = self.memory.get_user_profile()
        if verbose and profile.preferred_districts:
            print(f"\n[记忆] 用户偏好区域: {', '.join(profile.preferred_districts[:3])}")
            if profile.preferred_budget_range:
                min_b, max_b = profile.preferred_budget_range
                print(f"[记忆] 历史预算范围: {min_b:.0f}-{max_b:.0f}元")

        if use_react:
            # 使用ReAct模式
            return self._search_with_react(user_query, verbose)
        else:
            # 使用V1线性模式（兼容）
            return self._search_linear(user_query, verbose)

    def _search_with_react(self, query: str, verbose: bool) -> RecommendationResult:
        """使用ReAct模式搜索"""
        # 运行ReAct循环
        result = self.react_agent.run(query, verbose=verbose)

        # 解析ReAct结果为标准RecommendationResult
        # 这里简化处理，实际应该从ReAct的观察结果中提取
        requirements = self.analyzer.analyze(query)
        search_params = self.analyzer.generate_search_params(requirements)
        listings = self.data_source.search(search_params)
        scored_listings = self.decision_engine.evaluate(listings, requirements)

        for listing in scored_listings:
            listing.reason = self.decision_engine.generate_reason(listing, requirements)

        top_listings = scored_listings[:5]

        # 记录到历史
        self.conversation_history.append({
            "query": query,
            "method": "react",
            "result": result
        })

        return RecommendationResult(
            query=query,
            parsed_requirements=requirements,
            total_found=len(listings),
            recommendations=top_listings,
            analysis_summary=result.get("final_answer", "")[:200],
            next_steps=["使用ReAct模式完成分析"]
        )

    def _search_linear(self, query: str, verbose: bool) -> RecommendationResult:
        """使用线性模式搜索（V1兼容）"""
        # Step 1: 解析需求
        if verbose:
            print("\n[Step 1/5] 解析需求...")

        requirements = self.analyzer.analyze(query)

        # 更新记忆
        self.memory.update_from_interaction(requirements)

        if verbose:
            print(f"  预算: {requirements.budget_min or '不限'} - {requirements.budget_max or '不限'} 元/月")
            print(f"  区域: {', '.join(requirements.preferred_districts) or '不限'}")

        # Step 2-5: 使用工具执行
        if verbose:
            print("\n[Step 2/5] 调用工具搜索房源...")

        search_params = self.analyzer.generate_search_params(requirements)
        listings = self.data_source.search(search_params)

        if verbose:
            print(f"  找到 {len(listings)} 套房源")

        # 评估和推荐
        scored_listings = self.decision_engine.evaluate(listings, requirements)

        for listing in scored_listings:
            listing.reason = self.decision_engine.generate_reason(listing, requirements)

        top_listings = scored_listings[:5]

        # 记录到历史
        self.conversation_history.append({
            "query": query,
            "method": "linear",
            "result": {"found": len(listings)}
        })

        return RecommendationResult(
            query=query,
            parsed_requirements=requirements,
            total_found=len(listings),
            recommendations=top_listings,
            analysis_summary=f"找到{len(listings)}套房源，Top{len(top_listings)}已推荐",
            next_steps=["联系房东看房", "比较不同房源"]
        )

    def chat(self, user_query: str, use_react: bool = True) -> str:
        """
        对话式接口

        Args:
            user_query: 用户查询
            use_react: 是否使用ReAct模式

        Returns:
            str: 格式化的推荐报告
        """
        result = self.search(user_query, use_react=use_react, verbose=True)
        return self.recommender.format_recommendation_text(result)

    def execute_tool(self, tool_name: str, params: Dict) -> Any:
        """
        直接执行工具

        Args:
            tool_name: 工具名称
            params: 工具参数

        Returns:
            工具执行结果
        """
        return self.tools.execute(tool_name, params)

    def get_available_tools(self) -> List[Dict]:
        """获取可用工具列表"""
        return self.tools.get_all_tools()

    def get_memory_summary(self) -> str:
        """获取记忆摘要"""
        return self.memory.get_full_context()

    def clear_memory(self):
        """清空当前会话记忆"""
        self.memory.short_term.clear()

    def record_feedback(self, listing_id: str, action: str):
        """
        记录用户反馈

        Args:
            listing_id: 房源ID
            action: "like" 或 "skip"
        """
        self.memory.long_term.record_feedback(self.user_id, listing_id, action)
        if action == "like":
            print(f"[记忆] 已记录您对房源 {listing_id} 的喜好")
        else:
            print(f"[记忆] 已记录您对房源 {listing_id} 不感兴趣")

    def get_user_profile(self) -> UserProfile:
        """获取用户画像"""
        return self.memory.get_user_profile()


# 便捷函数
def search_houses_v2(
    query: str,
    user_id: str = "default_user",
    use_react: bool = True,
    verbose: bool = True
) -> RecommendationResult:
    """
    V2快速搜索函数

    Args:
        query: 租房需求描述
        user_id: 用户ID（用于记忆）
        use_react: 是否使用ReAct模式
        verbose: 是否打印详细过程

    Returns:
        RecommendationResult: 推荐结果
    """
    agent = HouseRentingAgentV2(user_id=user_id)
    return agent.search(query, use_react=use_react, verbose=verbose)


def chat_houses_v2(query: str, user_id: str = "default_user") -> str:
    """
    V2对话式搜索函数

    Args:
        query: 租房需求描述
        user_id: 用户ID

    Returns:
        str: 格式化的推荐报告
    """
    agent = HouseRentingAgentV2(user_id=user_id)
    return agent.chat(query, use_react=True)
