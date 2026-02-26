"""推荐生成模块 - 生成最终的推荐结果"""
from typing import List
from anthropic import Anthropic
from config import Config
from models import HouseListing, UserRequirements, RecommendationResult
from decision_engine import DecisionEngine


class Recommender:
    """推荐器 - 生成Top N推荐并解释"""

    def __init__(self):
        self.client = Anthropic(api_key=Config.ANTHROPIC_API_KEY)
        self.model = Config.ANTHROPIC_MODEL
        self.decision_engine = DecisionEngine()
        self.top_n = Config.TOP_N_RECOMMENDATIONS

    def generate_recommendation(
        self,
        query: str,
        requirements: UserRequirements,
        listings: List[HouseListing]
    ) -> RecommendationResult:
        """
        生成推荐结果

        Args:
            query: 用户原始查询
            requirements: 解析后的需求
            listings: 候选房源列表

        Returns:
            RecommendationResult: 完整推荐结果
        """
        # 如果没有房源，直接返回
        if not listings:
            return RecommendationResult(
                query=query,
                parsed_requirements=requirements,
                total_found=0,
                recommendations=[],
                analysis_summary="未找到符合条件的房源，建议放宽搜索条件。",
                next_steps=["扩大搜索区域", "调整预算范围", "考虑其他户型"]
            )

        # 使用决策引擎评估并排序
        scored_listings = self.decision_engine.evaluate(listings, requirements)

        # 为每个房源生成推荐理由
        for listing in scored_listings:
            listing.reason = self.decision_engine.generate_reason(listing, requirements)

        # 选取Top N
        top_listings = scored_listings[:self.top_n]

        # 生成分析总结
        analysis_summary = self._generate_summary(
            requirements, scored_listings, top_listings
        )

        # 生成下一步建议
        next_steps = self._generate_next_steps(requirements, scored_listings)

        return RecommendationResult(
            query=query,
            parsed_requirements=requirements,
            total_found=len(listings),
            recommendations=top_listings,
            analysis_summary=analysis_summary,
            next_steps=next_steps
        )

    def _generate_summary(
        self,
        requirements: UserRequirements,
        all_listings: List[HouseListing],
        top_listings: List[HouseListing]
    ) -> str:
        """生成分析总结"""
        if not all_listings:
            return "没有找到符合条件的房源。"

        # 统计信息
        avg_score = sum(l.match_score for l in all_listings) / len(all_listings)
        top_score = top_listings[0].match_score if top_listings else 0

        # 价格统计
        prices = [l.effective_monthly_rent for l in all_listings]
        avg_price = sum(prices) / len(prices)
        min_price = min(prices)
        max_price = max(prices)

        # 使用Claude生成自然语言总结
        summary_prompt = f"""基于以下搜索结果，生成一段简洁的分析总结（100字以内）：

用户需求：{requirements.raw_query}
找到房源数：{len(all_listings)}套
平均匹配度：{avg_score:.1f}/10
Top1匹配度：{top_score:.1f}/10
价格范围：{min_price:.0f}-{max_price:.0f}元/月（平均{avg_price:.0f}元）

Top推荐房源特点：
"""
        for i, listing in enumerate(top_listings[:3], 1):
            summary_prompt += f"{i}. {listing.district} {listing.title}, 匹配度{listing.match_score}, 月租{listing.effective_monthly_rent}元\n"

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=200,
                temperature=0.3,
                system="你是专业的房产分析师，用简洁专业的语言总结房源情况。",
                messages=[{"role": "user", "content": summary_prompt}]
            )
            return response.content[0].text.strip()
        except Exception as e:
            # 备用总结
            return (
                f"共找到{len(all_listings)}套房源，"
                f"其中Top{self.top_n}套匹配度在{top_listings[-1].match_score:.1f}-"
                f"{top_listings[0].match_score:.1f}分之间。"
                f"价格区间{min_price:.0f}-{max_price:.0f}元/月。"
            )

    def _generate_next_steps(
        self,
        requirements: UserRequirements,
        all_listings: List[HouseListing]
    ) -> List[str]:
        """生成下一步建议"""
        steps = []

        if not all_listings:
            steps.extend([
                "扩大搜索区域范围",
                "调整预算区间",
                "考虑不同户型"
            ])
            return steps

        # 分析结果质量
        high_score_count = sum(1 for l in all_listings if l.match_score >= 8)
        budget_match_count = 0
        if requirements.budget_max:
            budget_match_count = sum(
                1 for l in all_listings
                if l.effective_monthly_rent <= requirements.budget_max
            )

        # 根据分析结果给出建议
        if high_score_count < 3:
            steps.append("当前选择有限，建议扩大搜索范围获取更多选项")

        if requirements.budget_max and budget_match_count < len(all_listings) * 0.5:
            steps.append(f"只有{budget_match_count}/{len(all_listings)}套房源在预算内，可适当提高预算")

        if requirements.preferred_districts:
            steps.append(f"在{', '.join(requirements.preferred_districts)}重点关注")

        steps.append("联系房东/中介预约看房")
        steps.append("实地查看时确认房源实际状况与描述一致")

        return steps[:5]  # 最多5条建议

    def format_recommendation_text(self, result: RecommendationResult) -> str:
        """格式化推荐结果为易读的文本"""
        lines = []

        # 标题
        lines.append("=" * 60)
        lines.append("[房源] 智能租房推荐报告")
        lines.append("=" * 60)
        lines.append("")

        # 用户需求
        lines.append("[需求] 您的需求")
        lines.append("-" * 40)
        lines.append(f"查询：{result.query}")
        req = result.parsed_requirements
        if req.budget_min or req.budget_max:
            budget_str = f"{req.budget_min or '不限'} - {req.budget_max or '不限'} 元/月"
            lines.append(f"预算：{budget_str}")
        if req.preferred_districts:
            lines.append(f"区域：{', '.join(req.preferred_districts)}")
        if req.preferred_room_types:
            lines.append(f"户型：{', '.join([rt.value for rt in req.preferred_room_types])}")
        lines.append("")

        # 分析总结
        lines.append("[分析] 分析总结")
        lines.append("-" * 40)
        lines.append(result.analysis_summary)
        lines.append("")

        # 推荐房源
        lines.append(f"[推荐] 为您推荐的 Top {len(result.recommendations)} 套房源")
        lines.append("-" * 40)

        for i, listing in enumerate(result.recommendations, 1):
            lines.append(f"\n【{i}】{listing.title}")
            lines.append(f"    [位置] 位置：{listing.district} {listing.address}")
            lines.append(f"    [户型] 户型：{self._format_room_type(listing.room_type)} | {listing.area}㎡ | {listing.floor}/{listing.total_floors}层")
            price_line = f"    [价格] 月租：{listing.effective_monthly_rent:.0f}元"
            if listing.effective_monthly_rent < listing.monthly_rent:
                price_line += f" (原价{listing.monthly_rent:.0f}元)"
            lines.append(price_line)
            lines.append(f"    [地铁] 交通：距{listing.transport.nearest_metro} {listing.transport.metro_distance:.0f}m" if listing.transport.nearest_metro else "    [地铁] 交通：公交便利")
            lines.append(f"    [评分] 匹配度：{listing.match_score}/10")
            lines.append(f"    [理由] 推荐理由：{listing.reason}")
            if listing.discounts:
                discount_text = " | ".join([d.description for d in listing.discounts])
                lines.append(f"    [礼物] 优惠：{discount_text}")
            lines.append(f"    [联系] 联系：{listing.contact_phone}")
            lines.append("    " + "-" * 50)

        # 下一步建议
        lines.append("\n[建议] 下一步建议")
        lines.append("-" * 40)
        for step in result.next_steps:
            lines.append(f"  - {step}")

        lines.append("\n" + "=" * 60)
        lines.append("祝您找到满意的房源！[家]")
        lines.append("=" * 60)

        return "\n".join(lines)

    @staticmethod
    def _format_room_type(room_type) -> str:
        """格式化户型"""
        mapping = {
            "studio": "开间",
            "1bedroom": "一室一厅",
            "2bedroom": "两室一厅",
            "3bedroom": "三室一厅",
            "4bedroom": "四室及以上"
        }
        return mapping.get(room_type.value if hasattr(room_type, 'value') else str(room_type), str(room_type))
