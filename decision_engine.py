"""决策引擎 - 多维度综合评分和排序"""
import math
from typing import List, Tuple
from config import Config
from models import HouseListing, UserRequirements, RoomType


class DecisionEngine:
    """决策引擎 - 综合分析房源与用户需求的匹配度"""

    def __init__(self):
        # 权重配置
        self.weights = {
            "price": Config.WEIGHT_PRICE,
            "location": Config.WEIGHT_LOCATION,
            "discount": Config.WEIGHT_DISCOUNT,
            "facility": Config.WEIGHT_FACILITY,
            "transport": Config.WEIGHT_TRANSPORT,
        }

    def evaluate(
        self,
        listings: List[HouseListing],
        requirements: UserRequirements
    ) -> List[HouseListing]:
        """
        评估房源并返回排序后的列表

        Args:
            listings: 候选房源列表
            requirements: 用户需求

        Returns:
            List[HouseListing]: 按匹配度排序的房源列表
        """
        scored_listings = []

        for listing in listings:
            # 计算各维度得分
            price_score = self._score_price(listing, requirements)
            location_score = self._score_location(listing, requirements)
            discount_score = self._score_discount(listing)
            facility_score = self._score_facility(listing)
            transport_score = self._score_transport(listing, requirements)

            # 计算综合得分
            total_score = (
                price_score * self.weights["price"] +
                location_score * self.weights["location"] +
                discount_score * self.weights["discount"] +
                facility_score * self.weights["facility"] +
                transport_score * self.weights["transport"]
            )

            # 应用硬性条件惩罚
            penalty = self._calculate_penalty(listing, requirements)
            final_score = total_score * (1 - penalty)

            listing.match_score = round(final_score, 2)
            scored_listings.append(listing)

        # 按得分降序排序
        scored_listings.sort(key=lambda x: x.match_score, reverse=True)
        return scored_listings

    def _score_price(self, listing: HouseListing, req: UserRequirements) -> float:
        """价格匹配度评分 (0-10)"""
        if not req.budget_max:
            return 7.0  # 无预算限制，给中等分

        effective_rent = listing.effective_monthly_rent

        if effective_rent <= req.budget_max:
            # 预算内，越便宜得分越高
            ratio = effective_rent / req.budget_max
            # 低于预算60%得10分，等于预算得7分
            score = 10 - (ratio - 0.6) * (3 / 0.4) if ratio >= 0.6 else 10
        else:
            # 超出预算，大幅扣分
            over_ratio = (effective_rent - req.budget_max) / req.budget_max
            score = max(0, 7 - over_ratio * 10)

        # 考虑最低预算
        if req.budget_min and effective_rent < req.budget_min:
            under_ratio = (req.budget_min - effective_rent) / req.budget_min
            score -= under_ratio * 2  # 太便宜也稍微扣分（可能条件不好）

        return max(0, min(10, score))

    def _score_location(self, listing: HouseListing, req: UserRequirements) -> float:
        """位置匹配度评分 (0-10)"""
        score = 5.0  # 基础分

        # 区域匹配
        if req.preferred_districts:
            if listing.district in req.preferred_districts:
                score += 3.0
            else:
                score -= 2.0

        # 地标匹配
        if req.preferred_locations:
            for loc in req.preferred_locations:
                if loc in listing.title or loc in listing.address:
                    score += 2.0
                    break
            else:
                score -= 1.0

        # 户型匹配
        if req.preferred_room_types:
            if listing.room_type in req.preferred_room_types:
                score += 2.0
            else:
                score -= 1.5

        # 面积匹配
        if req.min_area and listing.area >= req.min_area:
            score += 1.0
        if req.max_area and listing.area <= req.max_area:
            score += 1.0

        return max(0, min(10, score))

    def _score_discount(self, listing: HouseListing) -> float:
        """优惠力度评分 (0-10)"""
        if not listing.discounts:
            return 5.0

        score = 5.0
        base_rent = listing.monthly_rent
        savings = base_rent - listing.effective_monthly_rent

        # 根据节省金额评分
        savings_ratio = savings / base_rent if base_rent > 0 else 0

        if savings_ratio >= 0.15:
            score = 10.0
        elif savings_ratio >= 0.10:
            score = 8.5
        elif savings_ratio >= 0.05:
            score = 7.0
        else:
            score = 6.0

        # 额外考虑优惠类型多样性
        discount_types = [d.type for d in listing.discounts]
        if "免押金" in discount_types:
            score += 0.5
        if "无中介费" in discount_types:
            score += 0.5

        return min(10, score)

    def _score_facility(self, listing: HouseListing) -> float:
        """生活便利度评分 (0-10)"""
        # 基于数据源提供的设施评分
        base_score = listing.facilities.facility_score

        # 设施数量加成
        facility_count = (
            len(listing.facilities.supermarkets) +
            len(listing.facilities.hospitals) +
            len(listing.facilities.schools) +
            len(listing.facilities.malls)
        )

        bonus = min(1.5, facility_count * 0.15)

        return min(10, base_score + bonus)

    def _score_transport(self, listing: HouseListing, req: UserRequirements) -> float:
        """交通便利度评分 (0-10)"""
        # 基础交通评分
        base_score = listing.transport.transport_score

        # 地铁站距离
        if req.max_distance_to_metro and listing.transport.metro_distance:
            if listing.transport.metro_distance <= req.max_distance_to_metro:
                base_score += 1.5
            elif listing.transport.metro_distance <= req.max_distance_to_metro * 1.5:
                base_score += 0.5
            else:
                base_score -= 1.0

        # 地铁线路数量
        line_count = len(listing.transport.metro_lines)
        if line_count >= 2:
            base_score += 1.0
        elif line_count >= 1:
            base_score += 0.5
        else:
            base_score -= 1.0

        return max(0, min(10, base_score))

    def _calculate_penalty(
        self,
        listing: HouseListing,
        req: UserRequirements
    ) -> float:
        """
        计算硬性条件不满足的惩罚

        Returns:
            惩罚系数 (0-1)，1表示完全不符合
        """
        penalties = []

        # 严重超出预算 (>150%)
        if req.budget_max and listing.effective_monthly_rent > req.budget_max * 1.5:
            penalties.append(0.5)

        # 完全没有地铁但用户要求
        if req.max_distance_to_metro and not listing.transport.metro_distance:
            penalties.append(0.4)

        # 户型完全不匹配
        if req.preferred_room_types and listing.room_type not in req.preferred_room_types:
            penalties.append(0.2)

        # 面积太小
        if req.min_area and listing.area < req.min_area * 0.8:
            penalties.append(0.3)

        # 综合惩罚
        return min(0.9, sum(penalties))

    def generate_reason(
        self,
        listing: HouseListing,
        requirements: UserRequirements
    ) -> str:
        """生成推荐理由"""
        reasons = []

        # 价格相关
        if requirements.budget_max:
            if listing.effective_monthly_rent <= requirements.budget_max * 0.85:
                savings = requirements.budget_max - listing.effective_monthly_rent
                reasons.append(f"比预算低{savings:.0f}元，性价比极高")
            elif listing.effective_monthly_rent <= requirements.budget_max:
                reasons.append("在预算范围内")

        # 优惠信息
        if listing.discounts:
            discount_desc = "、".join([d.description for d in listing.discounts])
            reasons.append(f"有优惠：{discount_desc}")

        # 位置相关
        if requirements.preferred_districts and listing.district in requirements.preferred_districts:
            reasons.append(f"位于期望的{listing.district}")

        # 交通相关
        if listing.transport.metro_distance and listing.transport.metro_distance < 500:
            reasons.append(f"距地铁仅{listing.transport.metro_distance:.0f}米，交通便利")
        elif listing.transport.transport_score >= 8:
            reasons.append("周边交通便利")

        # 户型匹配
        if requirements.preferred_room_types and listing.room_type in requirements.preferred_room_types:
            reasons.append(f"符合期望的{self._room_type_name(listing.room_type)}户型")

        # 设施相关
        if listing.facilities.facility_score >= 8:
            reasons.append("周边生活设施齐全")

        # 如果没有特别突出的优点
        if not reasons:
            reasons.append("综合条件均衡，值得考虑")

        return "；".join(reasons[:3])  # 最多3个理由

    @staticmethod
    def _room_type_name(room_type: RoomType) -> str:
        """户型名称映射"""
        mapping = {
            RoomType.STUDIO: "开间",
            RoomType.ONE_BEDROOM: "一室一厅",
            RoomType.TWO_BEDROOM: "两室一厅",
            RoomType.THREE_BEDROOM: "三室一厅",
            RoomType.FOUR_BEDROOM: "四室及以上"
        }
        return mapping.get(room_type, "未知")
