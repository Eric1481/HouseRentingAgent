"""需求分析模块 - 使用Claude解析用户自然语言需求"""
import json
from typing import Dict, Any
from anthropic import Anthropic
from config import Config
from models import UserRequirements, RoomType


class RequirementAnalyzer:
    """需求分析器 - 将自然语言转换为结构化需求"""

    def __init__(self):
        self.client = Anthropic(api_key=Config.ANTHROPIC_API_KEY)
        self.model = Config.ANTHROPIC_MODEL

    def analyze(self, user_query: str) -> UserRequirements:
        """
        分析用户查询，提取结构化需求

        Args:
            user_query: 用户的自然语言查询

        Returns:
            UserRequirements: 结构化需求对象
        """
        system_prompt = """你是一个专业的租房需求分析助手。你的任务是从用户的自然语言描述中提取结构化的租房需求。

请仔细分析用户的描述，提取以下信息（如果用户没有明确提及，可以推断或留空）：
1. 预算范围（最低和最高预算）
2. 偏好区域/地点
3. 户型要求
4. 面积要求
5. 入住时间
6. 特殊要求

请以JSON格式返回，确保所有字段都有值（没有则返回null或空列表）：
{
    "budget_min": 数字或null,
    "budget_max": 数字或null,
    "preferred_districts": ["区域1", "区域2"],
    "preferred_locations": ["地标1", "地标2"],
    "max_distance_to_metro": 数字或null,
    "preferred_room_types": ["studio", "1bedroom", "2bedroom", "3bedroom", "4bedroom"],
    "min_area": 数字或null,
    "max_area": 数字或null,
    "move_in_date": "YYYY-MM-DD或描述",
    "must_have_facilities": ["设施1", "设施2"],
    "special_requirements": ["要求1", "要求2"]
}

注意：
- 如果用户说"3000左右"，budget_min设为2700，budget_max设为3300
- 如果用户说"不超过5000"，budget_max设为5000，budget_min设为null
- 户型映射：单间/开间→studio，一室一厅→1bedroom，两室一厅→2bedroom，三室一厅→3bedroom
- 区域名称保持中文
"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                temperature=0.1,
                system=system_prompt,
                messages=[{
                    "role": "user",
                    "content": user_query
                }]
            )

            # 解析JSON响应
            content = response.content[0].text
            # 提取JSON部分（如果有其他文本）
            json_str = self._extract_json(content)
            parsed = json.loads(json_str)

            # 转换为UserRequirements对象
            requirements = UserRequirements(
                budget_min=parsed.get("budget_min"),
                budget_max=parsed.get("budget_max"),
                preferred_districts=parsed.get("preferred_districts", []),
                preferred_locations=parsed.get("preferred_locations", []),
                max_distance_to_metro=parsed.get("max_distance_to_metro"),
                preferred_room_types=[
                    RoomType(rt) for rt in parsed.get("preferred_room_types", [])
                    if rt in [e.value for e in RoomType]
                ],
                min_area=parsed.get("min_area"),
                max_area=parsed.get("max_area"),
                move_in_date=parsed.get("move_in_date"),
                must_have_facilities=parsed.get("must_have_facilities", []),
                special_requirements=parsed.get("special_requirements", []),
                raw_query=user_query
            )

            return requirements

        except Exception as e:
            print(f"需求分析出错: {e}")
            # 返回基本需求
            return UserRequirements(raw_query=user_query)

    def _extract_json(self, text: str) -> str:
        """从文本中提取JSON部分"""
        text = text.strip()
        # 查找JSON代码块
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            return text[start:end].strip()
        if "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            return text[start:end].strip()
        # 查找大括号包裹的内容
        if text.startswith("{") and text.endswith("}"):
            return text
        # 尝试查找第一个{到最后一个}
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            return text[start:end+1]
        return text

    def generate_search_params(self, requirements: UserRequirements) -> Dict[str, Any]:
        """
        根据需求生成数据源搜索参数

        Args:
            requirements: 结构化需求

        Returns:
            Dict: 搜索参数字典
        """
        params = {
            "query": requirements.raw_query,
            "districts": requirements.preferred_districts,
            "locations": requirements.preferred_locations,
        }

        # 价格范围（扩展10%以获取更多候选）
        if requirements.budget_min:
            params["price_min"] = requirements.budget_min * 0.9
        if requirements.budget_max:
            params["price_max"] = requirements.budget_max * 1.1

        # 户型
        if requirements.preferred_room_types:
            params["room_types"] = [rt.value for rt in requirements.preferred_room_types]

        # 面积
        if requirements.min_area:
            params["area_min"] = requirements.min_area
        if requirements.max_area:
            params["area_max"] = requirements.max_area

        return params
