"""记忆系统 - 长短期记忆管理"""
import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from models import UserRequirements


@dataclass
class UserProfile:
    """用户画像 - 长期记忆"""
    user_id: str
    # 预算偏好（历史查询统计）
    budget_history: List[Dict] = None
    preferred_budget_range: Optional[tuple] = None  # (min, max)

    # 区域偏好
    preferred_districts: List[str] = None
    district_frequency: Dict[str, int] = None  # 区域出现频次

    # 户型偏好
    preferred_room_types: List[str] = None
    room_type_frequency: Dict[str, int] = None

    # 设施偏好
    preferred_facilities: List[str] = None

    # 行为模式
    avg_decision_time: Optional[int] = None  # 平均决策时间（秒）
    favorite_listings: List[str] = None  # 收藏/点赞的房源ID
    skipped_listings: List[str] = None  # 跳过的房源特征

    # 时间戳
    created_at: str = None
    updated_at: str = None

    def __post_init__(self):
        if self.budget_history is None:
            self.budget_history = []
        if self.preferred_districts is None:
            self.preferred_districts = []
        if self.district_frequency is None:
            self.district_frequency = {}
        if self.preferred_room_types is None:
            self.preferred_room_types = []
        if self.room_type_frequency is None:
            self.room_type_frequency = {}
        if self.preferred_facilities is None:
            self.preferred_facilities = []
        if self.favorite_listings is None:
            self.favorite_listings = []
        if self.skipped_listings is None:
            self.skipped_listings = []
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.updated_at is None:
            self.updated_at = datetime.now().isoformat()


class ShortTermMemory:
    """短期记忆 - 当前会话的临时信息"""

    def __init__(self):
        self.memory: Dict[str, Any] = {}
        self.thought_history: List[Dict] = []  # 思考历史
        self.observation_history: List[Dict] = []  # 观察历史
        self.action_history: List[Dict] = []  # 行动历史
        self.session_start = datetime.now()

    def add(self, key: str, value: Any):
        """添加记忆项"""
        self.memory[key] = {
            "value": value,
            "timestamp": datetime.now().isoformat()
        }

    def get(self, key: str) -> Optional[Any]:
        """获取记忆项"""
        item = self.memory.get(key)
        return item["value"] if item else None

    def add_thought(self, thought: str, step: int):
        """记录思考过程"""
        self.thought_history.append({
            "step": step,
            "thought": thought,
            "timestamp": datetime.now().isoformat()
        })

    def add_action(self, action: str, params: dict, step: int):
        """记录行动"""
        self.action_history.append({
            "step": step,
            "action": action,
            "params": params,
            "timestamp": datetime.now().isoformat()
        })

    def add_observation(self, observation: Any, step: int):
        """记录观察结果"""
        self.observation_history.append({
            "step": step,
            "observation": observation,
            "timestamp": datetime.now().isoformat()
        })

    def get_context(self, limit: int = 5) -> str:
        """获取最近的历史上下文（用于LLM）"""
        context = []

        # 按步骤组合思考-行动-观察
        max_step = max(
            len(self.thought_history),
            len(self.action_history),
            len(self.observation_history)
        )

        start_step = max(0, max_step - limit)

        for i in range(start_step, max_step):
            if i < len(self.thought_history):
                context.append(f"思考 {i+1}: {self.thought_history[i]['thought']}")
            if i < len(self.action_history):
                action = self.action_history[i]
                context.append(f"行动 {i+1}: {action['action']}({action['params']})")
            if i < len(self.observation_history):
                obs = self.observation_history[i]['observation']
                # 简化观察结果
                if isinstance(obs, dict) and 'count' in obs:
                    context.append(f"观察 {i+1}: 找到{obs['count']}条结果")
                else:
                    context.append(f"观察 {i+1}: {str(obs)[:100]}...")

        return "\n".join(context)

    def clear(self):
        """清空短期记忆"""
        self.memory.clear()
        self.thought_history.clear()
        self.observation_history.clear()
        self.action_history.clear()


class LongTermMemory:
    """长期记忆 - 持久化存储用户画像"""

    def __init__(self, storage_path: str = "./memory"):
        self.storage_path = storage_path
        os.makedirs(storage_path, exist_ok=True)
        self.profiles: Dict[str, UserProfile] = {}
        self._load_all()

    def _get_profile_path(self, user_id: str) -> str:
        """获取用户画像文件路径"""
        return os.path.join(self.storage_path, f"{user_id}_profile.json")

    def _load_all(self):
        """加载所有用户画像"""
        for filename in os.listdir(self.storage_path):
            if filename.endswith("_profile.json"):
                user_id = filename.replace("_profile.json", "")
                self._load_profile(user_id)

    def _load_profile(self, user_id: str) -> Optional[UserProfile]:
        """加载单个用户画像"""
        path = self._get_profile_path(user_id)
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                profile = UserProfile(**data)
                self.profiles[user_id] = profile
                return profile
            except Exception as e:
                print(f"加载用户画像失败: {e}")
        return None

    def _save_profile(self, user_id: str):
        """保存用户画像"""
        profile = self.profiles.get(user_id)
        if profile:
            path = self._get_profile_path(user_id)
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(asdict(profile), f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"保存用户画像失败: {e}")

    def get_profile(self, user_id: str) -> UserProfile:
        """获取用户画像（不存在则创建）"""
        if user_id not in self.profiles:
            profile = self._load_profile(user_id)
            if not profile:
                profile = UserProfile(user_id=user_id)
                self.profiles[user_id] = profile
        return self.profiles[user_id]

    def update_profile_from_requirements(self, user_id: str, requirements: UserRequirements):
        """从需求更新用户画像"""
        profile = self.get_profile(user_id)

        # 更新预算历史
        if requirements.budget_min or requirements.budget_max:
            profile.budget_history.append({
                "min": requirements.budget_min,
                "max": requirements.budget_max,
                "timestamp": datetime.now().isoformat()
            })
            # 计算平均预算范围
            mins = [b["min"] for b in profile.budget_history if b["min"]]
            maxs = [b["max"] for b in profile.budget_history if b["max"]]
            if mins and maxs:
                profile.preferred_budget_range = (
                    sum(mins) / len(mins),
                    sum(maxs) / len(maxs)
                )

        # 更新区域偏好
        for district in requirements.preferred_districts:
            profile.district_frequency[district] = profile.district_frequency.get(district, 0) + 1
        profile.preferred_districts = sorted(
            profile.district_frequency.keys(),
            key=lambda x: profile.district_frequency[x],
            reverse=True
        )[:5]  # 保留Top 5

        # 更新户型偏好
        for room_type in requirements.preferred_room_types:
            rt_str = room_type.value
            profile.room_type_frequency[rt_str] = profile.room_type_frequency.get(rt_str, 0) + 1
        profile.preferred_room_types = sorted(
            profile.room_type_frequency.keys(),
            key=lambda x: profile.room_type_frequency[x],
            reverse=True
        )[:3]

        # 更新设施偏好
        for facility in requirements.must_have_facilities:
            if facility not in profile.preferred_facilities:
                profile.preferred_facilities.append(facility)

        profile.updated_at = datetime.now().isoformat()
        self._save_profile(user_id)

    def record_feedback(self, user_id: str, listing_id: str, action: str):
        """记录用户反馈（like/skip）"""
        profile = self.get_profile(user_id)

        if action == "like":
            if listing_id not in profile.favorite_listings:
                profile.favorite_listings.append(listing_id)
        elif action == "skip":
            if listing_id not in profile.skipped_listings:
                profile.skipped_listings.append(listing_id)

        profile.updated_at = datetime.now().isoformat()
        self._save_profile(user_id)

    def get_profile_summary(self, user_id: str) -> str:
        """获取用户画像摘要（用于LLM）"""
        profile = self.get_profile(user_id)

        summary = ["用户画像:"]

        if profile.preferred_budget_range:
            min_b, max_b = profile.preferred_budget_range
            summary.append(f"- 预算偏好: {min_b:.0f}-{max_b:.0f}元/月")

        if profile.preferred_districts:
            summary.append(f"- 偏好区域: {', '.join(profile.preferred_districts[:3])}")

        if profile.preferred_room_types:
            type_names = {
                "studio": "开间",
                "1bedroom": "一室一厅",
                "2bedroom": "两室一厅",
                "3bedroom": "三室一厅",
                "4bedroom": "四室及以上"
            }
            type_strs = [type_names.get(t, t) for t in profile.preferred_room_types[:2]]
            summary.append(f"- 偏好户型: {', '.join(type_strs)}")

        if profile.preferred_facilities:
            summary.append(f"- 设施要求: {', '.join(profile.preferred_facilities[:3])}")

        return "\n".join(summary) if len(summary) > 1 else ""


class MemoryManager:
    """记忆管理器 - 统一管理长短期记忆"""

    def __init__(self, user_id: str = "default_user", storage_path: str = "./memory"):
        self.user_id = user_id
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory(storage_path)

    def get_user_profile(self) -> UserProfile:
        """获取当前用户画像"""
        return self.long_term.get_profile(self.user_id)

    def update_from_interaction(self, requirements: UserRequirements):
        """从交互中更新长期记忆"""
        self.long_term.update_profile_from_requirements(self.user_id, requirements)

    def get_full_context(self) -> str:
        """获取完整上下文（短期记忆 + 用户画像）"""
        contexts = []

        # 添加用户画像
        profile_summary = self.long_term.get_profile_summary(self.user_id)
        if profile_summary:
            contexts.append(profile_summary)

        # 添加短期记忆
        short_term_context = self.short_term.get_context(limit=3)
        if short_term_context:
            contexts.append("\n本次会话历史:")
            contexts.append(short_term_context)

        return "\n\n".join(contexts)

    def clear_session(self):
        """结束会话，清空短期记忆"""
        self.short_term.clear()
