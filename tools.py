"""工具模块 - Function Call风格的工具定义和调用"""
import json
from typing import Dict, List, Optional, Callable, Any, get_type_hints
from dataclasses import dataclass
from functools import wraps
from data_source import get_data_source, MockDataSource
from models import HouseListing, UserRequirements


@dataclass
class ToolParameter:
    """工具参数定义"""
    name: str
    type: str
    description: str
    required: bool = True
    enum: Optional[List] = None


@dataclass
class ToolDefinition:
    """工具定义"""
    name: str
    description: str
    parameters: List[ToolParameter]
    func: Callable


def tool(name: str = None, description: str = None):
    """工具装饰器 - 用于注册工具"""
    def decorator(func):
        tool_name = name or func.__name__
        tool_desc = description or func.__doc__ or ""

        # 解析参数类型
        type_hints = get_type_hints(func)
        params = []

        import inspect
        sig = inspect.signature(func)
        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue

            param_type = type_hints.get(param_name, str)
            type_str = "string"
            if param_type == int or param_type == float:
                type_str = "number"
            elif param_type == bool:
                type_str = "boolean"
            elif param_type == list or param_type == List:
                type_str = "array"
            elif param_type == dict or param_type == Dict:
                type_str = "object"

            params.append(ToolParameter(
                name=param_name,
                type=type_str,
                description="",
                required=param.default == inspect.Parameter.empty
            ))

        func._tool_definition = ToolDefinition(
            name=tool_name,
            description=tool_desc,
            parameters=params,
            func=func
        )

        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)

        return wrapper
    return decorator


class ToolRegistry:
    """工具注册中心"""

    def __init__(self):
        self.tools: Dict[str, ToolDefinition] = {}
        self._register_default_tools()

    def register(self, func):
        """注册工具"""
        if hasattr(func, '_tool_definition'):
            tool_def = func._tool_definition
            self.tools[tool_def.name] = tool_def
        return func

    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        """获取工具定义"""
        return self.tools.get(name)

    def get_all_tools(self) -> List[Dict]:
        """获取所有工具的JSON Schema（供LLM使用）"""
        schemas = []
        for tool_def in self.tools.values():
            schema = {
                "name": tool_def.name,
                "description": tool_def.description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
            for param in tool_def.parameters:
                prop = {
                    "type": param.type,
                    "description": param.description
                }
                if param.enum:
                    prop["enum"] = param.enum
                schema["parameters"]["properties"][param.name] = prop
                if param.required:
                    schema["parameters"]["required"].append(param.name)
            schemas.append(schema)
        return schemas

    def execute(self, name: str, params: Dict) -> Any:
        """执行工具"""
        tool_def = self.tools.get(name)
        if not tool_def:
            raise ValueError(f"未知工具: {name}")

        try:
            result = tool_def.func(**params)
            return {
                "success": True,
                "tool": name,
                "result": result
            }
        except Exception as e:
            return {
                "success": False,
                "tool": name,
                "error": str(e)
            }

    def _register_default_tools(self):
        """注册默认工具"""
        self.house_tools = HouseTools()
        self.analysis_tools = AnalysisTools()

        # 注册房源查询工具
        self.register(self.house_tools.search_houses)
        self.register(self.house_tools.get_house_detail)
        self.register(self.house_tools.filter_houses)

        # 注册分析工具
        self.register(self.analysis_tools.analyze_price)
        self.register(self.analysis_tools.analyze_location)
        self.register(self.analysis_tools.compare_houses)


class HouseTools:
    """房源相关工具"""

    def __init__(self):
        self.data_source = get_data_source()

    @tool(
        name="search_houses",
        description="搜索房源，根据位置、价格、户型等条件查询"
    )
    def search_houses(
        location: str = "",
        min_price: float = None,
        max_price: float = None,
        room_type: str = "",
        limit: int = 20
    ) -> Dict:
        """搜索房源"""
        params = {
            "query": location,
            "locations": [location] if location else [],
            "limit": limit
        }
        if min_price:
            params["price_min"] = min_price
        if max_price:
            params["price_max"] = max_price
        if room_type:
            params["room_types"] = [room_type]

        listings = self.data_source.search(params)

        # 简化返回结果
        results = []
        for h in listings[:limit]:
            results.append({
                "id": h.id,
                "title": h.title,
                "district": h.district,
                "address": h.address,
                "room_type": h.room_type.value,
                "area": h.area,
                "monthly_rent": h.effective_monthly_rent,
                "metro_distance": h.transport.metro_distance if h.transport else None,
                "transport_score": h.transport.transport_score if h.transport else 0
            })

        return {
            "count": len(results),
            "listings": results
        }

    @tool(
        name="get_house_detail",
        description="获取单个房源的详细信息"
    )
    def get_house_detail(self, house_id: str) -> Dict:
        """获取房源详情"""
        # 从数据源查找
        if isinstance(self.data_source, MockDataSource):
            listing = self.data_source.get_by_id(house_id)
            if listing:
                return {
                    "id": listing.id,
                    "title": listing.title,
                    "description": listing.description,
                    "address": listing.address,
                    "district": listing.district,
                    "area": listing.area,
                    "room_type": listing.room_type.value,
                    "monthly_rent": listing.monthly_rent,
                    "effective_rent": listing.effective_monthly_rent,
                    "discounts": [{"type": d.type, "desc": d.description} for d in listing.discounts],
                    "transport": {
                        "metro": listing.transport.nearest_metro,
                        "distance": listing.transport.metro_distance,
                        "score": listing.transport.transport_score
                    } if listing.transport else None,
                    "facilities": {
                        "score": listing.facilities.facility_score,
                        "supermarkets": listing.facilities.supermarkets,
                        "hospitals": listing.facilities.hospitals
                    } if listing.facilities else None
                }
        return {"error": "房源不存在"}

    @tool(
        name="filter_houses",
        description="根据多维度条件筛选房源"
    )
    def filter_houses(
        self,
        house_ids: List[str],
        min_transport_score: float = None,
        must_have_metro: bool = False,
        max_metro_distance: float = None
    ) -> Dict:
        """筛选房源"""
        results = []

        for house_id in house_ids:
            detail = self.get_house_detail(house_id)
            if "error" in detail:
                continue

            # 交通条件筛选
            if must_have_metro and (not detail.get("transport") or not detail["transport"]["metro"]):
                continue

            if min_transport_score and detail.get("transport", {}).get("score", 0) < min_transport_score:
                continue

            if max_metro_distance and detail.get("transport", {}).get("distance", 9999) > max_metro_distance:
                continue

            results.append(detail)

        return {
            "count": len(results),
            "filtered": results
        }


class AnalysisTools:
    """分析工具"""

    @tool(
        name="analyze_price",
        description="分析房源价格合理性，与市场价格对比"
    )
    def analyze_price(self, house_id: str, house_price: float, area: float, district: str) -> Dict:
        """分析价格"""
        # 模拟价格分析
        price_per_sqm = house_price / area if area > 0 else 0

        # 基于区域的价格基准（模拟）
        district_baseline = {
            "朝阳区": 100,
            "海淀区": 110,
            "东城区": 130,
            "西城区": 135,
            "丰台区": 75,
            "昌平区": 50,
            "大兴区": 55
        }

        baseline = district_baseline.get(district, 80)

        if price_per_sqm < baseline * 0.85:
            assessment = "偏低"
            level = "excellent"
        elif price_per_sqm <= baseline * 1.15:
            assessment = "合理"
            level = "good"
        else:
            assessment = "偏高"
            level = "fair"

        return {
            "house_id": house_id,
            "price_per_sqm": round(price_per_sqm, 2),
            "district_baseline": baseline,
            "assessment": assessment,
            "level": level,
            "suggestion": f"该房源单价{price_per_sqm:.0f}元/㎡，相比{district}区域均价{baseline}元/㎡{assessment}"
        }

    @tool(
        name="analyze_location",
        description="分析房源地理位置的便利程度"
    )
    def analyze_location(self, house_id: str, metro_distance: float = None, transport_score: float = None) -> Dict:
        """分析位置"""
        advantages = []
        disadvantages = []

        if metro_distance is not None:
            if metro_distance < 500:
                advantages.append(f"距地铁仅{metro_distance:.0f}米，步行5分钟内")
            elif metro_distance < 1000:
                advantages.append(f"距地铁{metro_distance:.0f}米，步行10分钟内")
            else:
                disadvantages.append(f"距地铁{metro_distance:.0f}米，步行需15分钟以上")

        if transport_score:
            if transport_score >= 8:
                advantages.append("交通便利度评分高")
            elif transport_score < 6:
                disadvantages.append("交通相对不便")

        return {
            "house_id": house_id,
            "advantages": advantages,
            "disadvantages": disadvantages,
            "overall": "优秀" if len(advantages) > len(disadvantages) else "一般"
        }

    @tool(
        name="compare_houses",
        description="对比多个房源，给出优劣势分析"
    )
    def compare_houses(self, house_ids: List[str], prices: List[float], areas: List[float]) -> Dict:
        """对比房源"""
        if len(house_ids) < 2:
            return {"error": "至少需要2个房源进行对比"}

        # 计算性价比
        value_scores = []
        for i, house_id in enumerate(house_ids):
            price_per_sqm = prices[i] / areas[i] if areas[i] > 0 else float('inf')
            value_scores.append({
                "house_id": house_id,
                "price": prices[i],
                "area": areas[i],
                "price_per_sqm": round(price_per_sqm, 2)
            })

        # 按单价排序
        value_scores.sort(key=lambda x: x["price_per_sqm"])

        return {
            "comparison": value_scores,
            "best_value": value_scores[0]["house_id"],
            "summary": f"性价比最高的是{value_scores[0]['house_id']}，单价{value_scores[0]['price_per_sqm']}元/㎡"
        }


# 便捷函数
def get_tool_registry() -> ToolRegistry:
    """获取工具注册中心实例"""
    return ToolRegistry()
