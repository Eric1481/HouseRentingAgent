"""规划模块 - 任务拆解和执行计划"""
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import json


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"      # 待执行
    RUNNING = "running"      # 执行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"        # 失败
    SKIPPED = "skipped"      # 跳过


@dataclass
class SubTask:
    """子任务"""
    id: str
    description: str
    tool_name: Optional[str] = None  # 需要调用的工具
    tool_params: Dict = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)  # 依赖的其他子任务ID
    status: TaskStatus = TaskStatus.PENDING
    result: Any = None
    error: Optional[str] = None


@dataclass
class ExecutionPlan:
    """执行计划"""
    original_query: str
    subtasks: List[SubTask]
    current_step: int = 0

    def get_next_pending_task(self) -> Optional[SubTask]:
        """获取下一个待执行的子任务"""
        for task in self.subtasks:
            if task.status == TaskStatus.PENDING:
                # 检查依赖是否完成
                deps_satisfied = all(
                    self.get_task_by_id(dep_id).status == TaskStatus.COMPLETED
                    for dep_id in task.dependencies
                )
                if deps_satisfied:
                    return task
        return None

    def get_task_by_id(self, task_id: str) -> Optional[SubTask]:
        """根据ID获取子任务"""
        for task in self.subtasks:
            if task.id == task_id:
                return task
        return None

    def is_complete(self) -> bool:
        """检查是否所有任务都已完成"""
        return all(
            task.status in [TaskStatus.COMPLETED, TaskStatus.SKIPPED]
            for task in self.subtasks
        )

    def get_progress(self) -> str:
        """获取进度描述"""
        total = len(self.subtasks)
        completed = sum(1 for t in self.subtasks if t.status == TaskStatus.COMPLETED)
        return f"{completed}/{total}"


class Planner:
    """规划器 - 将用户查询拆解为可执行的任务序列"""

    def __init__(self, llm_client=None):
        self.llm = llm_client

    def decompose(self, query: str, context: str = "") -> ExecutionPlan:
        """
        将用户查询拆解为子任务

        典型任务序列：
        1. 解析需求 -> 2. 搜索房源 -> 3. 分析筛选 -> 4. 对比推荐
        """
        # 分析查询复杂度，决定拆解策略
        subtasks = []

        # Task 1: 需求解析
        subtasks.append(SubTask(
            id="t1",
            description="解析用户租房需求，提取预算、区域、户型等关键信息",
            tool_name=None,  # 由ReAct的Think处理
            dependencies=[]
        ))

        # Task 2: 搜索房源
        subtasks.append(SubTask(
            id="t2",
            description="根据解析的需求搜索符合条件的房源",
            tool_name="search_houses",
            dependencies=["t1"]
        ))

        # Task 3: 初步筛选（如果结果太多）
        subtasks.append(SubTask(
            id="t3",
            description="根据硬性条件（如地铁距离）初步筛选房源",
            tool_name="filter_houses",
            dependencies=["t2"]
        ))

        # Task 4: 价格分析
        subtasks.append(SubTask(
            id="t4",
            description="分析候选房源的价格合理性",
            tool_name="analyze_price",
            dependencies=["t3"]
        ))

        # Task 5: 位置分析
        subtasks.append(SubTask(
            id="t5",
            description="分析房源地理位置和交通便利度",
            tool_name="analyze_location",
            dependencies=["t3"]
        ))

        # Task 6: 对比分析
        subtasks.append(SubTask(
            id="t6",
            description="对比多个房源，找出性价比最高的选择",
            tool_name="compare_houses",
            dependencies=["t4", "t5"]
        ))

        # Task 7: 生成推荐
        subtasks.append(SubTask(
            id="t7",
            description="综合分析结果，生成最终的推荐列表和理由",
            tool_name=None,
            dependencies=["t6"]
        ))

        return ExecutionPlan(
            original_query=query,
            subtasks=subtasks
        )

    def create_simple_plan(self, query: str) -> ExecutionPlan:
        """创建简化版执行计划"""
        return ExecutionPlan(
            original_query=query,
            subtasks=[
                SubTask(
                    id="parse",
                    description="解析用户需求",
                    tool_name=None,
                    dependencies=[]
                ),
                SubTask(
                    id="search",
                    description="搜索房源",
                    tool_name="search_houses",
                    dependencies=["parse"]
                ),
                SubTask(
                    id="recommend",
                    description="生成推荐",
                    tool_name=None,
                    dependencies=["search"]
                )
            ]
        )

    def get_plan_summary(self, plan: ExecutionPlan) -> str:
        """获取计划摘要"""
        lines = [f"执行计划（用户查询: {plan.original_query}）:", ""]

        for i, task in enumerate(plan.subtasks, 1):
            status_icon = {
                TaskStatus.PENDING: "[ ]",
                TaskStatus.RUNNING: "[~]",
                TaskStatus.COMPLETED: "[✓]",
                TaskStatus.FAILED: "[✗]",
                TaskStatus.SKIPPED: "[-]"
            }.get(task.status, "[?]")

            deps = f" (依赖: {', '.join(task.dependencies)})" if task.dependencies else ""
            lines.append(f"{status_icon} {i}. {task.description}{deps}")

        return "\n".join(lines)


class AdaptivePlanner(Planner):
    """自适应规划器 - 根据执行结果动态调整计划"""

    def __init__(self, llm_client=None):
        super().__init__(llm_client)
        self.feedback_history = []

    def replan(self, plan: ExecutionPlan, feedback: str) -> ExecutionPlan:
        """根据反馈重新规划"""
        # 如果搜索结果太少，扩大搜索范围
        if "搜索结果太少" in feedback:
            search_task = plan.get_task_by_id("t2")
            if search_task:
                search_task.tool_params["expand_search"] = True

        # 如果价格不合适，添加价格调整任务
        if "价格偏高" in feedback:
            adjust_task = SubTask(
                id="t3.5",
                description="调整价格筛选条件，寻找更经济的选项",
                tool_name="search_houses",
                dependencies=["t1"],
                tool_params={"price_adjustment": -0.2}  # 降低20%预算搜索
            )
            # 插入到合适位置
            plan.subtasks.insert(2, adjust_task)

        return plan

    def should_continue(self, plan: ExecutionPlan) -> bool:
        """判断是否继续执行"""
        # 检查是否有失败的必要任务
        critical_tasks = ["t1", "t2", "t7"]
        for task_id in critical_tasks:
            task = plan.get_task_by_id(task_id)
            if task and task.status == TaskStatus.FAILED:
                return False

        # 检查是否有足够的结果
        search_task = plan.get_task_by_id("t2")
        if search_task and search_task.result:
            if isinstance(search_task.result, dict):
                count = search_task.result.get("count", 0)
                if count < 3:
                    # 结果太少，可能需要调整
                    pass

        return True
