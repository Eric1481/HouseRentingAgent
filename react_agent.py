"""ReAct Agent - 思考(Thought)->行动(Action)->观察(Observation)循环"""
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
from anthropic import Anthropic
from config import Config
from memory import MemoryManager
from tools import ToolRegistry, get_tool_registry
from planner import Planner, ExecutionPlan, SubTask, TaskStatus
from models import UserRequirements
from requirement_analyzer import RequirementAnalyzer


class ReActStep(Enum):
    """ReAct步骤类型"""
    THINK = "think"
    ACTION = "action"
    OBSERVE = "observe"


@dataclass
class ReActState:
    """ReAct状态"""
    step: int = 0
    query: str = ""
    thought: str = ""
    action: Optional[Dict] = None
    observation: Any = None
    plan: Optional[ExecutionPlan] = None
    is_complete: bool = False
    final_answer: Optional[str] = None


class ReActAgent:
    """ReAct Agent - 实现思考-行动-观察循环"""

    def __init__(self, user_id: str = "default_user"):
        self.client = Anthropic(api_key=Config.ANTHROPIC_API_KEY)
        self.model = Config.ANTHROPIC_MODEL

        # 组件
        self.memory = MemoryManager(user_id=user_id)
        self.tools = get_tool_registry()
        self.planner = Planner()
        self.analyzer = RequirementAnalyzer()

        # 状态
        self.state = ReActState()
        self.max_steps = 10  # 最大迭代步数

    def run(self, query: str, verbose: bool = False) -> Dict:
        """
        运行ReAct循环

        Args:
            query: 用户查询
            verbose: 是否打印详细过程

        Returns:
            最终结果
        """
        if verbose:
            print("\n" + "=" * 60)
            print("[ReAct] 开始处理查询")
            print("=" * 60)
            print(f"查询: {query}")

        # 初始化
        self.state = ReActState(query=query)
        self.memory.short_term.clear()

        # 创建执行计划
        self.state.plan = self.planner.decompose(query)

        if verbose:
            print(f"\n[规划] 任务分解:")
            print(self.planner.get_plan_summary(self.state.plan))

        # ReAct主循环
        for step in range(self.max_steps):
            self.state.step = step

            if verbose:
                print(f"\n{'=' * 60}")
                print(f"[步骤 {step + 1}/{self.max_steps}]")
                print("=" * 60)

            # 1. Think: 思考
            thought = self._think()
            self.state.thought = thought
            self.memory.short_term.add_thought(thought, step)

            if verbose:
                print(f"\n[思考] {thought}")

            # 检查是否可以直接回答
            if self._should_answer_directly():
                answer = self._generate_answer()
                self.state.final_answer = answer
                self.state.is_complete = True

                if verbose:
                    print(f"\n[完成] {answer[:200]}...")

                break

            # 2. Action: 行动
            action = self._decide_action()
            self.state.action = action
            self.memory.short_term.add_action(
                action.get("tool", "unknown"),
                action.get("params", {}),
                step
            )

            if verbose:
                print(f"\n[行动] 调用工具: {action.get('tool')}")
                print(f"       参数: {action.get('params')}")

            # 3. Observe: 观察
            observation = self._execute_action(action)
            self.state.observation = observation
            self.memory.short_term.add_observation(observation, step)

            if verbose:
                print(f"\n[观察] {str(observation)[:200]}...")

            # 更新任务状态
            self._update_task_status(action, observation)

            # 检查是否完成
            if self._is_task_complete():
                answer = self._generate_answer()
                self.state.final_answer = answer
                self.state.is_complete = True

                if verbose:
                    print(f"\n[完成] 任务完成!")

                break

        # 更新长期记忆
        self._update_long_term_memory()

        return {
            "query": query,
            "steps": self.state.step + 1,
            "thought_history": self.memory.short_term.thought_history,
            "action_history": self.memory.short_term.action_history,
            "final_answer": self.state.final_answer,
            "is_complete": self.state.is_complete
        }

    def _think(self) -> str:
        """思考阶段 - 决定下一步做什么"""
        # 获取当前计划状态
        plan_summary = self._get_plan_context()

        # 获取历史上下文
        history = self.memory.short_term.get_context(limit=3)

        # 获取用户画像
        profile = self.memory.long_term.get_profile_summary(self.memory.user_id)

        # 获取可用工具
        tools_desc = self._get_tools_description()

        prompt = f"""你是一个智能租房助手，正在使用ReAct（思考-行动-观察）模式帮助用户找房。

用户查询: {self.state.query}

{profile}

当前执行计划:
{plan_summary}

历史记录:
{history}

可用工具:
{tools_desc}

请分析当前状态，决定下一步应该做什么：
1. 回顾已完成的工作
2. 分析当前进展
3. 决定下一步行动（调用哪个工具或直接给出答案）

请以自然语言简要描述你的思考过程（2-3句话）:"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=200,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except Exception as e:
            return f"继续执行计划: {e}"

    def _decide_action(self) -> Dict:
        """决定具体行动 - 选择工具"""
        # 获取下一个待执行的任务
        next_task = self.state.plan.get_next_pending_task()

        if next_task and next_task.tool_name:
            # 使用计划中的工具
            return {
                "tool": next_task.tool_name,
                "params": next_task.tool_params,
                "task_id": next_task.id
            }

        # 如果没有计划任务，让LLM决定
        return self._llm_decide_action()

    def _llm_decide_action(self) -> Dict:
        """使用LLM决定行动"""
        tools_json = json.dumps(self.tools.get_all_tools(), ensure_ascii=False, indent=2)

        prompt = f"""基于当前状态，决定调用哪个工具。

用户查询: {self.state.query}

当前思考: {self.state.thought}

可用工具:
{tools_json}

请以JSON格式返回要调用的工具:
{{
    "tool": "工具名称",
    "params": {{
        "参数名": "参数值"
    }}
}}

如果不需要调用工具（可以直接回答），返回:
{{
    "tool": null,
    "answer": "你的回答"
}}"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=300,
                temperature=0.1,
                messages=[{"role": "user", "content": prompt}]
            )

            content = response.content[0].text
            # 提取JSON
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            result = json.loads(content.strip())

            if result.get("tool") is None:
                return {"tool": None, "answer": result.get("answer", "")}

            return {
                "tool": result["tool"],
                "params": result.get("params", {})
            }

        except Exception as e:
            # 默认搜索房源
            return {
                "tool": "search_houses",
                "params": {"location": self.state.query[:20]}
            }

    def _execute_action(self, action: Dict) -> Any:
        """执行行动 - 调用工具"""
        tool_name = action.get("tool")

        if tool_name is None:
            return {"answer": action.get("answer", "")}

        params = action.get("params", {})

        # 特殊处理需求解析
        if tool_name == "parse_requirements":
            requirements = self.analyzer.analyze(self.state.query)
            return {
                "budget": (requirements.budget_min, requirements.budget_max),
                "districts": requirements.preferred_districts,
                "room_types": [rt.value for rt in requirements.preferred_room_types]
            }

        # 执行工具
        return self.tools.execute(tool_name, params)

    def _should_answer_directly(self) -> bool:
        """判断是否可以直接回答"""
        # 检查是否所有任务都已完成
        if self.state.plan and self.state.plan.is_complete():
            return True

        # 如果已经执行了足够多的步骤
        if self.state.step >= 5:
            return True

        return False

    def _is_task_complete(self) -> bool:
        """检查任务是否完成"""
        return self.state.plan.is_complete() if self.state.plan else False

    def _generate_answer(self) -> str:
        """生成最终答案"""
        # 获取所有观察结果
        observations = self.memory.short_term.observation_history

        prompt = f"""基于所有的执行结果，为用户生成最终的租房推荐报告。

用户原始查询: {self.state.query}

历史观察结果:
{json.dumps([o['observation'] for o in observations[-5:]], ensure_ascii=False, indent=2)}

请生成一份结构化的推荐报告，包括：
1. 理解的用户需求
2. 找到的优质房源（Top 5）
3. 每个房源的优缺点
4. 推荐理由
5. 下一步建议"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                temperature=0.5,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except Exception as e:
            return f"生成推荐报告时出错: {e}"

    def _update_task_status(self, action: Dict, observation: Dict):
        """更新任务状态"""
        task_id = action.get("task_id")
        if task_id and self.state.plan:
            task = self.state.plan.get_task_by_id(task_id)
            if task:
                if observation.get("success", True):
                    task.status = TaskStatus.COMPLETED
                    task.result = observation.get("result")
                else:
                    task.status = TaskStatus.FAILED
                    task.error = observation.get("error")

    def _update_long_term_memory(self):
        """更新长期记忆"""
        # 解析需求并更新用户画像
        requirements = self.analyzer.analyze(self.state.query)
        self.memory.update_from_interaction(requirements)

    def _get_plan_context(self) -> str:
        """获取计划上下文"""
        if not self.state.plan:
            return "无计划"

        lines = []
        for task in self.state.plan.subtasks:
            status = "✓" if task.status == TaskStatus.COMPLETED else "○"
            lines.append(f"{status} {task.description}")
        return "\n".join(lines)

    def _get_tools_description(self) -> str:
        """获取工具描述"""
        tools = self.tools.get_all_tools()
        lines = []
        for tool in tools:
            lines.append(f"- {tool['name']}: {tool['description']}")
        return "\n".join(lines)


# 便捷函数
def run_react_agent(query: str, user_id: str = "default_user", verbose: bool = True) -> Dict:
    """
    运行ReAct Agent

    Args:
        query: 用户查询
        user_id: 用户ID
        verbose: 是否打印详细过程

    Returns:
        执行结果
    """
    agent = ReActAgent(user_id=user_id)
    return agent.run(query, verbose=verbose)
